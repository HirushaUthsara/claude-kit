"""dev-flow: the test lock and the finish check. Stdlib only, Python 3.10+. Run with: python -I -S flow.py <command>

Commands Claude runs (from inside the repo):
  propose <spec.md>   run every test the spec names; each must fail for now. Records exactly what the user is shown
  start               lock what the user approved. Works only straight after the user types /dev-flow:build
  check               compare with the lock and run the repo's check, as the finish check will
  status              which build is open here and how it stands
  pause "<reason>"    let the turn end without a passing check, because the user has to decide or write something
  restore             put approved files back as they were when the user approved them
  diff                write the change to .dev-flow/review.diff for the reviewer
  tree                print a hash of every file, to prove that a review changed nothing
Hooks (hooks/hooks.json):  hook     reads the event from stdin
Test:                      selftest

State lives in ~/.claude/claude-kit/dev-flow-state, outside the repo. If something breaks here, a hook says so and
lets Claude carry on: CI checks the lock again (lockfile.py).
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lockfile  # noqa: E402

STATE_NAME = "dev-flow-state"
STATE = os.path.join(os.environ.get("CLAUDE_KIT_DIR") or os.path.join(os.path.expanduser("~"), ".claude", "claude-kit"),
                     STATE_NAME)
CANARY = ".dev-flow/lock-test"
TYPED_WITHIN = 180  # seconds between the user typing /dev-flow:build and `start`
MAX_FAILS = 3
EDIT_TOOLS = ("Edit", "Write", "NotebookEdit", "MultiEdit")


def fail(message):
    print(f"dev-flow: {message}")
    raise SystemExit(1)


# --- where things are ---

def find_root(path):
    """The git checkout that holds path, or None. Doesn't start git: this runs on every edit."""
    path = os.path.realpath(path)
    while True:
        if os.path.exists(os.path.join(path, ".git")):
            return path
        parent = os.path.dirname(path)
        if parent == path:
            return None
        path = parent


def repo():
    root = find_root(os.getcwd())
    if not root:
        fail("this folder is not in a git repository")
    return root


def state_dir(root):
    return os.path.join(STATE, hashlib.sha256(os.path.normcase(root).encode()).hexdigest()[:16])


def load(root, name="build.json"):
    data = lockfile.read(os.path.join(state_dir(root), name))
    return json.loads(data) if data else None


def save(root, value, name="build.json"):
    folder = state_dir(root)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(value, f, indent=1)
    os.replace(path + ".tmp", path)


def forget(root, name):
    try:
        os.remove(os.path.join(state_dir(root), name))
    except OSError:
        pass


def branch(root):
    return lockfile.git(root, "branch", "--show-current") or "(no branch)"


def relative(root, path):
    return os.path.relpath(os.path.realpath(path), root).replace(os.sep, "/")


# --- the spec ---

RULE = re.compile(r"^#{2,4}\s*(R\d+)\b[.:]?\s*(.*)$")
LINE = re.compile(r"^\s*(?:[-*]\s*)?\**(Tests|Guards|Support|By hand)\**\s*:\**\s*(.*)$", re.I)


def parse_spec(text):
    """[{id, title, tests, guards, support, by_hand}] from '### R1. ...' headings and the lines under them."""
    rules, rule = [], None
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for line in text.splitlines():
        heading = RULE.match(line)
        if heading:
            rule = {"id": heading[1], "title": heading[2].strip(), "tests": [], "guards": [], "support": [],
                    "by_hand": ""}
            rules.append(rule)
            continue
        if re.match(r"^#{1,3}\s", line):
            rule = None
        found = rule is not None and LINE.match(line)
        if found:
            key = found[1].lower().replace(" ", "_")
            if key == "by_hand":
                rule[key] = found[2].strip()
            else:
                rule[key] += re.findall(r"`([^`]+)`", found[2])
    return rules


def spec_files(rules):
    return sorted({item.split("::")[0].replace("\\", "/") for r in rules for k in ("tests", "guards", "support")
                   for item in r[k]})


# --- running things ---

def run(root, command, timeout):
    """(exit code, output). None as the exit code means it ran out of time."""
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    posix = os.name != "nt"
    p = subprocess.Popen(command, shell=True, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, env=env, start_new_session=posix)
    try:
        out, code = p.communicate(timeout=timeout)[0], p.returncode
    except subprocess.TimeoutExpired:
        if posix:
            os.killpg(p.pid, 9)
        else:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        out, code = p.communicate()[0], None
    return code, out.decode("utf-8", "replace").strip()


def tail(text, lines=40, chars=5000):
    return "\n".join(text.splitlines()[-lines:])[-chars:]


def reason_line(output):
    """The line that says why a test failed."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    for pattern in (r"^E\s+\S", r"^FAILED .* - ", r"(Error|Exception)\b.*:", r"\b(assert|expected)\b"):
        for line in lines:
            if re.search(pattern, line):
                return re.sub(r"^E\s+", "", line)[:160]
    return lines[-1][:160] if lines else "no output"


def tree(root):
    """Hash of every tracked and unignored file, committed or not. The user's own git index is left alone."""
    with tempfile.TemporaryDirectory() as folder:
        env = {**os.environ, "GIT_INDEX_FILE": os.path.join(folder, "index")}
        for args in (["read-tree", "HEAD"], ["add", "-A"], ["write-tree"]):
            r = subprocess.run(["git", "-C", root, *args], env=env, capture_output=True, text=True)
            if r.returncode and args[0] != "read-tree":  # read-tree fails in a repo with no commit yet
                raise RuntimeError(f"git {args[0]}: {r.stderr.strip()[:200]}")
        return r.stdout.strip()


# --- commands ---

def propose(root, spec):
    config = lockfile.settings(root)
    if not config["check"]:
        fail(f"{lockfile.SETTINGS} has no check command. Ask the user to run /dev-flow:setup first")
    build = load(root)
    if build and build["branch"] == branch(root) and build["status"] != "designing":
        fail("a build is open on this branch, so its tests are settled. To change them the user types "
             "/dev-flow:design <what should change>")
    spec = relative(root, spec)
    text = lockfile.read(os.path.join(root, spec))
    if text is None:
        fail(f"no spec at {spec}")
    rules = parse_spec(text.decode("utf-8"))
    if not rules:
        fail("the spec has no rules. Each needs a heading such as '### R1. Every reading is kept'")
    bad, rows = 0, []
    for rule in rules:
        if not (rule["tests"] or rule["guards"] or rule["by_hand"]):
            rows.append((rule, "", "NO TEST: add a Tests:, Guards: or By hand: line"))
            bad += 1
        for kind in ("tests", "guards"):
            for test in rule[kind]:
                if lockfile.read(os.path.join(root, test.split("::")[0])) is None:
                    rows.append((rule, test, "NO SUCH FILE"))
                    bad += 1
                    continue
                code, out = run(root, config["test_one"].replace("{test}", f'"{test}"'), config["check_timeout"])
                verdict = None
                if code is None:
                    verdict = "RAN OUT OF TIME"
                elif kind == "guards" and code:
                    verdict = "FAILS, but Guards: is for tests that pass today. " + reason_line(out)
                elif kind == "tests" and code == 0:
                    verdict = "ALREADY PASSES, so it proves nothing new. Fix it, or list it under Guards:"
                elif "pytest" in config["test_one"] and code not in (0, 1):
                    verdict = f"DIDN'T RUN (pytest exit {code}). " + reason_line(out)
                bad += verdict is not None
                rows.append((rule, test, verdict or ("passes today, must keep passing" if kind == "guards"
                                                     else "fails now: " + reason_line(out))))
        if rule["by_hand"]:
            rows.append((rule, "", "the user checks this by hand: " + rule["by_hand"]))
    shown = None
    for rule, test, verdict in rows:
        if rule["id"] != shown:
            print(f"{rule['id']}  {rule['title']}")
            shown = rule["id"]
        print(f"    {test + '  ' if test else ''}{verdict}")
    support = [f for r in rules for f in r["support"]]
    files = [spec, *spec_files(rules)]
    missing = [f for f in files if lockfile.read(os.path.join(root, f)) is None]
    if missing:
        fail(f"these files are named in the spec but don't exist: {', '.join(missing)}")
    changed = (lockfile.git(root, "status", "--porcelain", "-uall") or "").splitlines()
    folders = {os.path.dirname(f) for f in files[1:]}
    loose = [p for p in (line[3:].strip('"') for line in changed)
             if os.path.dirname(p) in folders and p not in files and not lockfile.is_runner_file(os.path.basename(p))]
    if loose:
        print(f"\nChanged beside the tests but not locked: {', '.join(loose)}. If a test uses one, add it to a "
              "Support: line.")
    if bad:
        fail(f"{bad} thing(s) to fix before the user can approve this")
    save(root, {"spec": spec, "files": {f: lockfile.digest(lockfile.read(os.path.join(root, f))) for f in files},
                "config": lockfile.config_hashes(root, config["protect"])}, "proposal.json")
    print(f"\nRecorded {len(files) - 1} test file(s)" + (f", {len(support)} of them support files" if support else "")
          + ". Show the user this list. They approve it by typing /clear, then /dev-flow:build")


def write_lock(root, spec, files, typed):
    config = lockfile.settings(root)
    base = config["base"]
    files = [f for f in files if lockfile.read(os.path.join(root, f)) is not None]
    lock = {"spec": spec, "approved": time.strftime("%Y-%m-%d %H:%M"), "approved_by_typing": typed,
            "base": lockfile.git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}"),
            "protect": config["protect"],
            "files": {f: lockfile.digest(lockfile.read(os.path.join(root, f))) for f in files},
            "config": lockfile.config_hashes(root, config["protect"])}
    path = re.sub(r"\.md$", "", spec) + ".lock.json"
    with open(os.path.join(root, path), "w", encoding="utf-8", newline="\n") as f:
        json.dump(lock, f, indent=2)
        f.write("\n")
    copies = os.path.join(state_dir(root), "approved")
    shutil.rmtree(copies, ignore_errors=True)
    for rel in [*lock["files"], *lock["config"], path]:
        target = os.path.join(copies, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(os.path.join(root, rel), target)
    return path, lock


def start(root):
    typed = load(root, "typed.json")
    forget(root, "typed.json")
    if not typed or time.time() - typed["at"] > TYPED_WITHIN:
        fail("NOT STARTED. The hooks that lock the tests did not see the user type /dev-flow:build, so nothing would "
             "protect the tests.\nTell the user: check that the dev-flow plugin is enabled (/plugin) and that its "
             "hooks are listed under /hooks, then restart Claude Code. Do not build without them.")
    config = lockfile.settings(root)
    old, proposal, words = load(root), load(root, "proposal.json"), typed["args"].split()
    accept = "accept" in words
    here = branch(root)
    base_name = config["base"].split("/")[-1]
    if here == base_name:
        fail(f"NOT STARTED. You are on {here}. Make a branch for this work (git switch -c <name>), then ask the user "
             "to type /dev-flow:build again")
    if proposal:
        files = list(proposal["files"])
        now = {f: lockfile.digest(lockfile.read(os.path.join(root, f))) for f in files}
        moved = [f for f in files if now[f] != proposal["files"][f]]
        config_now = lockfile.config_hashes(root, config["protect"])
        moved += [f for f in sorted(set(config_now) | set(proposal["config"]))
                  if config_now.get(f) != proposal["config"].get(f)]
        if moved and not accept:
            fail("NOT STARTED. These changed after the user saw the list of tests: " + ", ".join(moved)
                 + "\nShow the user what changed. If they agree, they type: /dev-flow:build accept")
        spec = proposal["spec"]
    elif old and old["branch"] == here:
        files, spec = list(old["lock"]["files"]), old["spec"]
        moved = problems(root, old)
        if moved and not accept:
            print("Approved files differ from what the user approved:")
            print("\n".join(f"  {p}: {what}" for p, what in moved))
            print("Run `restore` to put them back, or show the user the difference. If they agree to the change, they "
                  "type: /dev-flow:build accept\n")
    else:
        fail("NOT STARTED. There is no approved design on this branch. The user starts one with "
             "/dev-flow:design <what they want>")
    if proposal or accept:
        path, lock = write_lock(root, spec, files, typed["prompt"])
        forget(root, "proposal.json")
    else:
        path, lock = old["lock_path"], old["lock"]
    save(root, {"spec": spec, "branch": here, "session": typed["session"], "lock_path": path, "lock": lock,
                "status": "building", "fails": 0, "passed": None, "lock_proven": False})
    print(f"Build open on branch {here}\nSpec: {spec}\nLock: {path} (commit it with the tests)\n"
          f"Locked: {', '.join(lock['files'])}\nCheck: {config['check']}\n"
          f"The user writes a key part themselves: {'yes' if config['your_part'] else 'no'}\n\n"
          f"First prove the lock works: use the Write tool to create {os.path.join(root, *CANARY.split('/'))} with the "
          "word test in it.\nIt must be refused. If the file is created, stop and tell the user that the lock is off.")


def problems(root, build):
    found = lockfile.compare(root, build["lock"], lockfile.settings(root)["base"])
    path = build["lock_path"]
    copy = lockfile.read(os.path.join(state_dir(root), "approved", path))
    if copy is not None and lockfile.digest(lockfile.read(os.path.join(root, path))) != lockfile.digest(copy):
        found.append((path, "the lock itself changed"))
    return found


def open_build(root):
    build = load(root)
    if not build or build["branch"] != branch(root):
        fail("no build is open on this branch")
    return build


def judge(root, build):
    """(ok, message) for the build as it stands. Runs the check command unless this exact tree already passed."""
    moved = problems(root, build)
    if moved:
        return False, ("Files the user approved no longer match:\n"
                       + "\n".join(f"  {p}: {what}" for p, what in moved)
                       + "\nRun `flow.py restore`, and delete any test configuration you added. If an approved test is "
                       "wrong, leave it as it is and use `flow.py pause` to ask the user.")
    # Read the settings only now: the lock has just shown that they are the approved ones.
    config, before = lockfile.settings(root), tree(root)
    if build["passed"] == before:
        return True, "the check passed and nothing has changed since"
    code, out = run(root, config["check"], config["check_timeout"])
    if code == 0:
        # What the check itself rewrote (a formatter, a snapshot) counts too.
        after = tree(root)
        if after != before and problems(root, build):
            return False, "The check command itself changed approved files. Run `flow.py restore`."
        build["passed"] = after
        return True, "the check passed"
    how = f"ran out of time after {config['check_timeout']}s" if code is None else f"failed (exit {code})"
    return False, f"The check {how}: {config['check']}\n{tail(out)}"


def check(root):
    build = open_build(root)
    ok, message = judge(root, build)
    save(root, build)
    print(("PASS: " if ok else "NOT YET: ") + message)
    raise SystemExit(0 if ok else 1)


def status(root):
    build = load(root)
    if not build:
        print("No dev-flow build in this repo.")
        return
    away = "" if build["branch"] == branch(root) else " (not the current branch, so nothing is locked now)"
    print(f"Spec: {build['spec']}\nBranch: {build['branch']}{away}\nStatus: {build['status']}\nLock refused a test "
          f"edit: {'yes' if build['lock_proven'] else 'not yet'}\nCheck passed on these files: "
          f"{'yes' if build['passed'] == tree(root) else 'no'}")
    for path, what in problems(root, build) if not away else ():
        print(f"  {path}: {what}")


def pause(root, reason):
    if not reason.strip():
        fail("say what the user has to decide or do: pause \"<reason>\"")
    build = open_build(root)
    build.update(status="paused", reason=reason.strip())
    save(root, build)
    print("Paused. The turn can end now, and the user will see that the work is not finished. Ask them your question.")


def restore(root):
    build = open_build(root)
    copies = os.path.join(state_dir(root), "approved")
    for rel, what in problems(root, build):
        copy = os.path.join(copies, rel)
        if os.path.basename(rel) in lockfile.SHARED_FILES and rel not in build["lock"]["files"]:
            print(f"{rel}: put its test settings back by hand; the approved copy is {copy}")
        elif os.path.exists(copy):
            os.makedirs(os.path.dirname(os.path.join(root, rel)), exist_ok=True)
            shutil.copyfile(copy, os.path.join(root, rel))
            print(f"{rel}: restored")
        else:
            print(f"{rel}: {what}. It didn't exist when the user approved the tests, so delete it")


def diff(root):
    base = lockfile.git(root, "merge-base", "HEAD", lockfile.settings(root)["base"])
    if not base:
        fail("can't find where this branch started. Check `base` in " + lockfile.SETTINGS)
    folder = os.path.join(root, ".dev-flow")
    os.makedirs(folder, exist_ok=True)
    # Compare the start of the branch with the files as they are, so that uncommitted and new files are included.
    r = subprocess.run(["git", "-C", root, "diff", base, tree(root), "--", ".", ":(exclude).dev-flow/review.diff"],
                       capture_output=True)
    with open(os.path.join(folder, "review.diff"), "wb") as f:
        f.write(r.stdout)
    print(f".dev-flow/review.diff: {len(r.stdout.splitlines())} lines, compared with {base[:9]}")


# --- hooks ---

def deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": "dev-flow: " + reason}}


def before_tool(event):
    tool, given = event.get("tool_name", ""), event.get("tool_input") or {}
    if tool not in EDIT_TOOLS:
        if STATE_NAME in str(given.get("command", "")):
            return deny("that folder records what the user approved. Only the user's own /dev-flow:build changes it.")
        return None
    path = given.get("file_path") or given.get("notebook_path") or ""
    path = os.path.join(event.get("cwd") or os.getcwd(), path)
    if f"/{STATE_NAME}/" in os.path.realpath(path).replace(os.sep, "/") + "/":
        return deny("that folder records what the user approved. Only the user's own /dev-flow:build changes it.")
    root = find_root(os.path.dirname(path))
    build = root and load(root)
    if not build or build["status"] == "designing" or build["branch"] != branch(root):
        return None
    rel = relative(root, path)
    if rel == CANARY:
        build["lock_proven"] = True
        save(root, build)
        return deny("the lock works. Carry on with the build.")
    lock = build["lock"]
    locked = {p.casefold() for p in (*lock["files"], *lock["protect"], build["lock_path"], lockfile.SETTINGS)}
    ask = (" If it has to change, don't work round it: run `flow.py pause \"<why>\"`, show the user the change, and "
           "stop. They approve it by typing /dev-flow:build accept.")
    if rel.casefold() in locked:
        return deny(f"{rel} is locked. The user approved it before this build." + ask)
    if lockfile.is_runner_file(os.path.basename(rel)):
        return deny(f"{rel} can change which tests run, so it is locked during a build." + ask)
    return None


def before_stop(event):
    root = find_root(event.get("cwd") or os.getcwd())
    build = root and load(root)
    if not build or build["session"] != event.get("session_id") or build["status"] == "designing":
        return None
    away = build["branch"] != branch(root)
    if away and build["passed"]:
        return None  # finished earlier; the user has moved on to something else
    if build["status"] == "paused":
        return {"systemMessage": f"dev-flow: NOT finished, waiting for you. {build.get('reason', '')}"}
    if away:
        ok, message = False, (f"This build is on branch {build['branch']}. On {branch(root)} nothing is locked or "
                              "checked. Go back with git switch.")
    elif not build["lock_proven"]:
        ok, message = False, (f"The lock has not been proven yet. Use the Write tool to create "
                              f"{os.path.join(root, *CANARY.split('/'))}; it must be refused.")
    else:
        ok, message = judge(root, build)
    if ok:
        build["fails"] = 0
        save(root, build)
        return {"systemMessage": f"dev-flow: {message}, and every approved test is as you approved it."}
    build.update(fails=build["fails"] + 1, passed=None)
    if build["fails"] >= MAX_FAILS:
        build.update(status="paused", reason=f"The finish check has stopped it {MAX_FAILS} times.")
        save(root, build)
        return {"systemMessage": f"dev-flow: NOT finished. It has failed the finish check {MAX_FAILS} times, so it "
                                 f"stopped for you. Last result:\n{tail(message, 12, 1500)}"}
    save(root, build)
    return {"decision": "block", "reason":
            f"dev-flow finish check, attempt {build['fails']} of {MAX_FAILS}. {message}\n"
            "Fix the cause in the code. If only the user can settle it, run `flow.py pause \"<why>\"` and ask them."}


def typed_command(event):
    """The user typed /dev-flow:build or /dev-flow:design. Claude can't cause this event."""
    root = find_root(event.get("cwd") or os.getcwd())
    if not root:
        return None
    if event.get("command_name") == "dev-flow:build":
        save(root, {"at": time.time(), "session": event.get("session_id"), "args": event.get("command_args") or "",
                    "prompt": (event.get("prompt") or "")[:200]}, "typed.json")
    elif event.get("command_name") == "dev-flow:design":
        build = load(root)
        if build:
            build["status"] = "designing"  # the user is changing the design, so its tests may change
            save(root, build)
    return None


def user_spoke(event):
    root = find_root(event.get("cwd") or os.getcwd())
    build = root and load(root)
    if build and build["session"] == event.get("session_id") and build["status"] in ("building", "paused"):
        build.update(status="building", fails=0)
        save(root, build)
    return None


def session_start(event):
    root = find_root(event.get("cwd") or os.getcwd())
    build = root and load(root)
    if not build or build["branch"] != branch(root) or build["status"] == "designing":
        return None
    mine = build["session"] == event.get("session_id")
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
            f"A dev-flow build is open on this branch. Spec: {build['spec']}. Its approved tests are locked: "
            f"{', '.join(build['lock']['files'])}. "
            + ("This session is doing the build; it ends when the finish check passes." if mine else
               "Another session was doing it; the user continues it here by typing /dev-flow:build.")}}


HOOKS = {"PreToolUse": before_tool, "Stop": before_stop, "UserPromptExpansion": typed_command,
         "UserPromptSubmit": user_spoke, "SessionStart": session_start}


def hook():
    name = "hook"
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        name = event.get("hook_event_name", name)
        answer = HOOKS[name](event)
    except (Exception, SystemExit) as e:
        answer = {"systemMessage": f"dev-flow: its {name} hook broke, so this was NOT checked: {type(e).__name__}: {e}"}
    if answer:
        print(json.dumps(answer))


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    command = args[0] if args else ""
    if command == "hook":
        hook()
    elif command == "selftest":
        import selftest
        selftest.main()
    elif command == "propose" and len(args) == 2:
        propose(repo(), args[1])
    elif command == "pause":
        pause(repo(), " ".join(args[1:]))
    elif command == "tree":
        print(tree(repo()))
    elif command in ("start", "check", "status", "restore", "diff"):
        {"start": start, "check": check, "status": status, "restore": restore, "diff": diff}[command](repo())
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
