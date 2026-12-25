"""Which files a dev-flow lock covers, and whether they still match it. Stdlib only, Python 3.10+.

flow.py uses this during a build. /dev-flow:setup copies this same file into a repo as .dev-flow/verify_lock.py, where
CI runs it, because CI can't see the plugin:

  python .dev-flow/verify_lock.py origin/main     # exit 1 if an approved test changed since the user approved it

A lock (<spec>.lock.json) stores a hash per approved file, and a hash per file that can change how tests run
(conftest.py, pytest.ini, the check script, ...). Line endings are ignored, so a Windows checkout matches.
"""
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys

SETTINGS = ".dev-flow.json"
DEFAULTS = {
    "base": "origin/main",                       # the branch this work goes back to
    "check": "",                                 # the one command that decides "done"
    "test_one": "python -m pytest -q {test}",    # runs a single test by its id
    "specs": "docs/specs",
    "decisions": "docs/decisions",
    "protect": [],                               # extra files the check depends on: its script, its CI workflow
    "your_part": False,                          # the user writes one key piece of each job
    "check_timeout": 540,
}
# A new or changed file with one of these names can switch tests off without touching them.
RUNNER_FILES = ("conftest.py", "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "tox.ini", "setup.cfg",
                ".coveragerc", "sitecustomize.py", "usercustomize.py", "vitest.config.*", "vitest.workspace.*",
                "jest.config.*", "playwright.config.*", ".mocharc.*", "karma.conf.*")
# These also hold dependencies, so only the parts that steer the tests are locked.
SHARED_FILES = ("pyproject.toml", "package.json")
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "env", ".tox", ".nox", "__pycache__", "dist", "build", ".next",
             "site-packages", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".terraform", "target"}


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def digest(data):
    return None if data is None else hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def settings(root):
    data = read(os.path.join(root, SETTINGS))
    try:
        found = json.loads(data.decode("utf-8")) if data else {}
    except ValueError as e:
        raise SystemExit(f"{SETTINGS} is not valid JSON: {e}")
    return {**DEFAULTS, **found}


def is_runner_file(name):
    return any(fnmatch.fnmatch(name.lower(), pattern) for pattern in RUNNER_FILES)


def shared_part(name, data):
    """The parts of pyproject.toml / package.json that decide how tests run, as bytes."""
    text = data.decode("utf-8", "replace").replace("\r\n", "\n")
    if name == "package.json":
        try:
            pkg = json.loads(text)
        except ValueError:
            return text.encode()
        keep = {k: pkg[k] for k in ("scripts", "jest", "vitest", "mocha", "ava") if k in pkg}
        return json.dumps(keep, sort_keys=True).encode()
    parts, on = [], False
    for line in text.split("\n"):
        header = re.match(r"\s*\[+\s*([^\]]+?)\s*\]+", line)
        if header:
            on = bool(re.match(r"\"?tool\"?\s*\.\s*\"?(pytest|coverage|tox|nox|hatch\.envs|poe|pdm\.scripts|taskipy)",
                               header.group(1)))
        elif re.match(r"\s*tool\.(pytest|coverage)", line):  # dotted key, no table header
            parts.append(line.strip())
        if on and line.strip() and not line.lstrip().startswith("#"):
            parts.append(line.rstrip())
    return "\n".join(parts).encode()


def config_hashes(root, protect=()):
    """{relative path: hash} of every file that steers the tests, including ones git ignores."""
    out = {}
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            path = os.path.join(folder, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if is_runner_file(name):
                out[rel] = digest(read(path))
            elif name in SHARED_FILES:
                part = shared_part(name, read(path) or b"")
                if part not in (b"", b"{}"):
                    out[rel] = digest(part)
    for rel in [SETTINGS, *protect]:
        value = digest(read(os.path.join(root, rel)))
        if value:
            out[rel.replace("\\", "/")] = value
    return out


def moved_on_base(root, lock, base, rel, have):
    """True if the file differs only because the base branch changed it and this branch has taken that change in."""
    if not (base and lock.get("base")):
        return False
    whole = rel in lock["files"] or rel in lock.get("protect", ()) or os.path.basename(rel) not in SHARED_FILES

    def on(commit):
        r = subprocess.run(["git", "-C", root, "show", f"{commit}:{rel}"], capture_output=True)
        if r.returncode:
            return None
        return digest(r.stdout if whole else shared_part(os.path.basename(rel), r.stdout))

    now = on(base)
    return now == have and now != on(lock["base"])


def compare(root, lock, base=None):
    """List of (relative path, what happened) for everything that no longer matches the lock."""
    found = []
    for rel, want in lock["files"].items():
        have = digest(read(os.path.join(root, rel)))
        if have != want:
            found.append((rel, have, "approved file deleted" if have is None else "approved file changed"))
    now, then = config_hashes(root, lock.get("protect", ())), lock.get("config", {})
    for rel in sorted(set(now) | set(then)):
        if rel in lock["files"] or now.get(rel) == then.get(rel):
            continue
        what = "added" if rel not in then else "deleted" if rel not in now else "changed"
        found.append((rel, now.get(rel), f"test configuration {what}"))
    return [(rel, what) for rel, have, what in found if not moved_on_base(root, lock, base, rel, have)]


def git(root, *args):
    r = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout.strip() if r.returncode == 0 else None


def verify(root, base):
    """CI: check every lock that this branch adds or changes against the files as they are now."""
    if git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}") is None:
        print(f"::error::dev-flow: can't find {base}. Fetch the full history (fetch-depth: 0) so locks can be checked.")
        return 1
    specs = settings(root)["specs"]
    failed, seen = 0, 0
    # From the commits, not the total difference: a lock added and then deleted on this branch must not go unnoticed.
    names = git(root, "log", "--format=", "--name-only", "--no-renames", f"{base}..HEAD", "--", specs) or ""
    for rel in sorted({n for n in names.splitlines() if n.endswith(".lock.json")}):
        data = read(os.path.join(root, rel))
        if data is None:
            print(f"::error::dev-flow: the lock {rel} was deleted")
            failed += 1
            continue
        seen += 1
        lock = json.loads(data.decode("utf-8"))
        for path, what in compare(root, lock, base):
            print(f"::error file={path}::dev-flow: {what} after you approved it: {path} (lock: {rel})")
            failed += 1
        commits = (git(root, "log", "--format=%h", f"{base}..HEAD", "--", rel) or "").split()
        if len(commits) > 1:
            print(f"::warning file={rel}::dev-flow: the approval was recorded {len(commits)} times "
                  f"({', '.join(reversed(commits))}). Check that you approved each one.")
    if not failed:
        print(f"dev-flow: {seen} lock(s) checked, every approved test is as you approved it"
              if seen else "dev-flow: no lock on this branch, nothing to check")
    return 1 if failed else 0


if __name__ == "__main__":
    top = git(os.getcwd(), "rev-parse", "--show-toplevel")
    sys.exit(verify(top or os.getcwd(), sys.argv[1] if len(sys.argv) > 1 else "origin/main"))
