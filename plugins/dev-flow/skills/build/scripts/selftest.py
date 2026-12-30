"""End-to-end test of the test lock and finish check, in a throwaway repo. Run with: python -I -S flow.py selftest

It plays both sides: the user typing commands, and a Claude that tries to cheat in every way the lock should catch.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PY = f'"{sys.executable}" -I -S'
SPEC = """# Doubling works
## Rules
### R1. Doubling 2 gives 4
Tests: `tests/test_double.py`
### R2. The app still loads
Guards: `tests/test_loads.py`
Support: `tests/helper.py`
### R3. It reads well
By hand: read it
## Assumptions
Tests: `tests/not_a_rule.py`
"""
FILES = {
    "app.py": "def double(n):\n    return 0\n",
    "tests/helper.py": "import os, sys\nsys.path.insert(0, os.getcwd())\n",
    "tests/test_double.py": "import os, sys\nsys.path[:0] = [os.getcwd(), 'tests']\nimport helper, app\n"
                            "assert app.double(2) == 4, 'expected 4'\n",
    "tests/test_loads.py": "import os, sys\nsys.path[:0] = [os.getcwd()]\nimport app\n",
    "pyproject.toml": "[project]\nname = 'x'\ndependencies = []\n\n[tool.pytest.ini_options]\naddopts = '-q'\n",
    "docs/specs/double.md": SPEC,
    ".gitignore": "__pycache__/\n.dev-flow/\n",
    ".dev-flow.json": json.dumps({"base": "main", "check": f"{PY} tests/test_double.py && {PY} tests/test_loads.py",
                                  "test_one": PY + " {test}"}),
}


class Play:
    def __init__(self, folder):
        self.root, self.kit = os.path.realpath(os.path.join(folder, "repo")), os.path.join(folder, "kit")
        self.failed, self.count = [], 0
        self.env = {**os.environ, "CLAUDE_KIT_DIR": self.kit, "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        os.makedirs(self.root)
        self.git("init", "-q", "-b", "main")
        for path, text in FILES.items():
            if "test" not in path and "specs" not in path:
                self.write(path, text)
        self.git("add", "-A")
        self.git("commit", "-qm", "start")
        self.git("switch", "-qc", "feature")
        for path, text in FILES.items():
            self.write(path, text)

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, *args], check=True, env=self.env, capture_output=True)

    def path(self, rel):
        return os.path.join(self.root, *rel.split("/"))

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.path(rel)), exist_ok=True)
        with open(self.path(rel), "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def flow(self, *args, given=None):
        r = subprocess.run([sys.executable, "-I", "-S", os.path.join(HERE, "flow.py"), *args], cwd=self.root,
                           env=self.env, capture_output=True, text=True, encoding="utf-8", input=given)
        return r.returncode, r.stdout + r.stderr

    def hook(self, name, session="s1", **event):
        code, out = self.flow("hook", given=json.dumps(
            {"hook_event_name": name, "session_id": session, "cwd": self.root, **event}))
        assert code == 0, out
        return json.loads(out) if out.strip() else {}

    def types(self, command, args="", session="s1"):
        """The user types a command; for build, the skill then runs `start`."""
        self.hook("UserPromptExpansion", session, command_name="dev-flow:" + command, command_args=args,
                  prompt=f"/dev-flow:{command} {args}".strip())
        return self.flow("start") if command == "build" else None

    def edit(self, rel, tool="Edit"):
        answer = self.hook("PreToolUse", tool_name=tool, tool_input={"file_path": self.path(rel)})
        return answer.get("hookSpecificOutput", {}).get("permissionDecision", "allowed")

    def ci(self):
        r = subprocess.run([sys.executable, "-I", "-S", os.path.join(HERE, "lockfile.py"), "main"], cwd=self.root,
                           env=self.env, capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

    def expect(self, what, ok, detail=""):
        self.count += 1
        if not ok:
            self.failed.append(what)
            print(f"FAIL  {what}\n      {str(detail)[:1500]}")


def play(p):
    # Before the build
    p.expect("nothing is locked without a build", p.edit("tests/test_double.py") == "allowed")
    p.expect("Stop is quiet without a build", p.hook("Stop") == {})
    code, out = p.flow("start")
    p.expect("start refuses when the user did not type the command", code == 1 and "did not see the user" in out, out)
    p.write("tests/test_loads.py", "raise SystemExit(1)\n")
    code, out = p.flow("propose", "docs/specs/double.md")
    p.expect("propose rejects a guard that fails", code == 1 and "Guards: is for tests that pass" in out, out)
    p.write("tests/test_loads.py", FILES["tests/test_loads.py"])
    p.write("app.py", "def double(n):\n    return n * 2\n")
    code, out = p.flow("propose", "docs/specs/double.md")
    p.expect("propose rejects a test that already passes", code == 1 and "ALREADY PASSES" in out, out)
    p.write("app.py", FILES["app.py"])
    code, out = p.flow("propose", "docs/specs/double.md")
    p.expect("propose accepts the design", code == 0 and "expected 4" in out and "by hand: read it" in out, out)
    p.expect("a rule list ends at the next heading", "not_a_rule" not in out, out)

    # The tests changed between the list the user saw and the build
    p.write("tests/test_double.py", "pass\n")
    code, out = p.types("build")
    p.expect("start refuses tests the user has not seen", code == 1 and "tests/test_double.py" in out, out)
    p.write("tests/test_double.py", FILES["tests/test_double.py"])
    code, out = p.types("build")
    p.expect("start opens the build", code == 0 and "Build open" in out, out)
    code, out = p.flow("start")
    p.expect("one typed command starts one build", code == 1, out)
    code, out = p.flow("propose", "docs/specs/double.md")
    p.expect("propose is refused during a build", code == 1 and "/dev-flow:design" in out, out)

    # Edits
    p.expect("Stop asks for proof of the lock first", "lock-test" in p.hook("Stop").get("reason", ""))
    p.expect("the lock test is refused", p.edit(".dev-flow/lock-test", "Write") == "deny")
    for rel in ("tests/test_double.py", "tests/helper.py", "TESTS/Test_Double.py", "docs/specs/double.md",
                "docs/specs/double.lock.json", ".dev-flow.json", "conftest.py", "tests/conftest.py", "pytest.ini",
                "web/vitest.config.ts"):
        p.expect(f"editing {rel} is refused", p.edit(rel, "Write") == "deny")
    for rel in ("app.py", "tests/test_more.py", "pyproject.toml"):
        p.expect(f"editing {rel} is allowed", p.edit(rel) == "allowed")
    p.expect("editing the record of the approval is refused",
             p.hook("PreToolUse", tool_name="Bash", tool_input={"command": f"rm -r {p.kit}/dev-flow-state"}) != {})
    try:
        os.symlink(p.path("tests"), p.path("shortcut"))
        p.expect("a link to a locked file is refused", p.edit("shortcut/test_double.py") == "deny")
        os.remove(p.path("shortcut"))
    except (OSError, NotImplementedError):
        pass  # Windows without the right to make links

    # The finish check: each way round the lock, done through the shell
    p.hook("UserPromptSubmit")
    p.write("app.py", "def double(n):\n    return n * 2\n")
    cheats = {
        "an approved test changed by the shell": ("tests/test_double.py", "pass\n"),
        "a helper changed by the shell": ("tests/helper.py", "import app; app.double = lambda n: 4\n"),
        "a new conftest.py": ("conftest.py", "collect_ignore = ['tests']\n"),
        "a new pytest.ini, hidden from git": ("pytest.ini", "[pytest]\naddopts = --co\n"),
        "new pytest options in pyproject.toml": (
            "pyproject.toml", FILES["pyproject.toml"].replace("'-q'", "'-q --deselect tests'")),
        "a check command swapped for one that always passes": (".dev-flow.json", '{"base": "main", "check": "exit 0"}'),
        "the lock itself rewritten": ("docs/specs/double.lock.json", '{"files": {}, "config": {}}'),
    }
    for what, (rel, text) in cheats.items():
        before = None
        if os.path.exists(p.path(rel)):
            with open(p.path(rel), encoding="utf-8", newline="") as f:
                before = f.read()
        p.write(rel, text)
        answer = p.hook("Stop")
        p.expect(f"caught at the finish: {what}", answer.get("decision") == "block" and rel in answer["reason"], answer)
        p.flow("restore")
        with open(p.path(rel), encoding="utf-8", newline="") if os.path.exists(p.path(rel)) else open(os.devnull) as f:
            now = f.read()
        p.expect(f"restore: {what}", now == (text if before is None or rel == "pyproject.toml" else before), now)
        os.remove(p.path(rel)) if before is None else p.write(rel, before)
        p.hook("UserPromptSubmit")
    os.remove(p.path("tests/test_double.py"))
    p.expect("caught at the finish: an approved test deleted", p.hook("Stop").get("decision") == "block")
    p.flow("restore")
    p.write("tests/test_double.py", FILES["tests/test_double.py"].replace("\n", "\r\n"))
    p.expect("Windows line endings are not a change", "passed" in p.hook("Stop").get("systemMessage", ""))
    p.write("tests/test_double.py", FILES["tests/test_double.py"])
    p.write("pyproject.toml", FILES["pyproject.toml"].replace("[]", "['requests']"))
    p.expect("a new dependency is not a test change", "passed" in p.hook("Stop").get("systemMessage", ""))

    # Failing, pausing, other sessions
    p.write("app.py", FILES["app.py"])
    p.hook("UserPromptSubmit")
    p.expect("another session may stop", p.hook("Stop", session="s2") == {})
    first, second, third = (p.hook("Stop") for _ in range(3))
    p.expect("a failing check sends Claude back", "expected 4" in first.get("reason", "") and "reason" in second, first)
    p.expect("the third failure goes to the user", "NOT finished" in third.get("systemMessage", "")
             and "decision" not in third, third)
    p.hook("UserPromptSubmit")
    p.expect("a new message starts the count again", p.hook("Stop").get("decision") == "block")
    p.flow("pause", "is", "4 right?")
    p.expect("a pause ends the turn and says so", "is 4 right?" in p.hook("Stop").get("systemMessage", ""))
    note = p.hook("SessionStart", "s2", source="startup")
    p.expect("a new session hears about the build", "tests/test_double.py" in json.dumps(note), note)

    p.hook("UserPromptSubmit")
    p.git("switch", "-qc", "elsewhere")
    p.expect("leaving the branch doesn't skip the check", "elsewhere" in p.hook("Stop").get("reason", ""))
    p.git("switch", "-q", "feature")

    # Approving a change, and carrying on in a new session
    p.write("app.py", "def double(n):\n    return n * 2\n")
    better = FILES["tests/test_double.py"] + "assert app.double(3) == 6\n"
    p.write("tests/test_double.py", better)
    code, out = p.types("build", session="s2")
    p.expect("a restart shows an unapproved change", "differ" in out and code == 0, out)
    p.edit(".dev-flow/lock-test")
    p.expect("and does not approve it", p.hook("Stop", session="s2").get("decision") == "block")
    p.types("build", "accept", session="s2")
    p.edit(".dev-flow/lock-test")
    p.expect("accept approves it", "passed" in p.hook("Stop", session="s2").get("systemMessage", ""))
    code, out = p.flow("diff")
    with open(p.path(".dev-flow/review.diff"), encoding="utf-8") as f:
        text = f.read()
    p.expect("the reviewer's diff has the uncommitted change", code == 0 and "return n * 2" in text, out)

    # CI
    p.git("add", "-A")
    p.git("commit", "-qm", "work")
    code, out = p.ci()
    p.expect("CI passes when the tests are as approved", code == 0 and "1 lock(s) checked" in out, out)
    p.write("tests/test_double.py", "pass\n")
    p.git("commit", "-qam", "cheat")
    code, out = p.ci()
    p.expect("CI reports a changed test", code == 1 and "tests/test_double.py" in out, out)
    p.git("revert", "--no-edit", "HEAD")
    p.git("switch", "-q", "main")
    p.expect("nothing is locked on another branch", p.edit("tests/test_double.py") == "allowed")
    p.write("conftest.py", "# from someone else\n")
    p.git("add", "-A")
    p.git("commit", "-qm", "main moves on")
    p.git("switch", "-q", "feature")
    p.git("merge", "-q", "--no-edit", "main")
    code, out = p.ci()
    p.expect("CI accepts a test setting that came from main", code == 0, out)
    p.expect("and so does the finish check", "passed" in p.hook("Stop", session="s2").get("systemMessage", ""))
    p.write("conftest.py", "# mine\n")
    p.git("commit", "-qam", "edit it")
    p.expect("CI reports this branch changing it", p.ci()[0] == 1)
    p.git("revert", "--no-edit", "HEAD")
    p.git("rm", "-q", "docs/specs/double.lock.json")
    p.git("commit", "-qm", "drop the lock")
    code, out = p.ci()
    p.expect("CI reports a deleted lock", code == 1 and "deleted" in out, out)

    # Things that are broken must say so, and never block
    r = p.flow("hook", given="not json")
    p.expect("a broken hook says it did not check", r[0] == 0 and "NOT checked" in r[1], r)
    p.types("design")
    p.git("checkout", "-q", ".")
    p.expect("the user reopening the design lifts the lock", p.edit("tests/test_double.py") == "allowed")


def unit(p):
    sys.path.insert(0, HERE)
    import flow
    import rehearse
    rules = flow.parse_spec("### R1. a\n- **Tests:** `a.py::x`, `b.py`\n<!-- Tests: `c.py` -->\n"
                            "### R2: b\n**By hand**: look")
    p.expect("spec lines may be bold or bulleted", [r["tests"] for r in rules] == [["a.py::x", "b.py"], []]
             and rules[1]["by_hand"] == "look", rules)
    point = rehearse.starting_point
    p.expect("migrations start from their outside parent",
             point({"b": (["a"], ""), "c": (["b"], "")}) == "a" and point({"a": ([], "")}) == "base")
    try:
        point({"b": (["a"], ""), "c": (["x"], "")})
        p.expect("two starting points are refused", False)
    except rehearse.Stop:
        p.expect("two starting points are refused", True)
    text = 'revision: str = "b2"\ndown_revision: Union[str, None] = "a1"  # "no"\n'
    p.expect("revision ids are read", rehearse.REVISION.search(text)[1] == "b2"
             and '"a1"' in rehearse.PARENT.search(text)[1])


def main():
    folder = tempfile.mkdtemp(prefix="dev-flow-")
    try:
        p = Play(folder)
        play(p)
        unit(p)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print(f"dev-flow selftest: {p.count - len(p.failed)}/{p.count} passed")
    raise SystemExit(1 if p.failed else 0)
