"""Rehearse this branch's Alembic migrations on a throwaway Postgres in Docker. Stdlib only, Python 3.10+.

  python -I -S rehearse.py [--report FILE]     (from inside the repo)

It starts from the schema on the base branch, adds the project's seed data, then upgrades, checks the models match,
goes back down, comes up again and runs the database tests. It prints a Markdown report for the pull request: the SQL,
what Squawk says about its locks, and whether the way back works. The container is removed at the end.

Safe to run without asking: before anything is changed, it proves that the project takes its address from the variable
set here, by checking that a dead address makes it fail. If the project connects anyway, it stops.

Settings, in .dev-flow.json (all optional):
  "database": {"env": "DATABASE_URL", "scheme": "postgresql", "image": "postgres:17-alpine",
               "alembic": "alembic", "seed": "", "test": ""}
Databricks tables are not covered. A Lakebase branch holds a copy of real data, so it counts as shared: don't point
this at one.
"""
import os
import re
import secrets
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lockfile  # noqa: E402

DEFAULTS = {"env": "DATABASE_URL", "scheme": "postgresql", "image": "postgres:17-alpine", "alembic": "alembic",
            "seed": "", "test": ""}
REVISION = re.compile(r"^revision\s*(?::[^=\n]+)?=\s*['\"]([^'\"]+)['\"]", re.M)
PARENT = re.compile(r"^down_revision\s*(?::[^=\n]+)?=\s*(.+(?:\n\s+.+)*)", re.M)


class Stop(Exception):
    pass


def new_revisions(root, base):
    """{revision: (parents, file)} for the migrations this branch adds."""
    start = lockfile.git(root, "merge-base", "HEAD", base)
    if not start:
        raise Stop(f"can't find where this branch left {base}. Check `base` in {lockfile.SETTINGS}")
    names = (lockfile.git(root, "diff", "--name-only", "--no-renames", "--diff-filter=A", start, "--", "*.py") or "")
    names += "\n" + (lockfile.git(root, "ls-files", "--others", "--exclude-standard", "--", "*.py") or "")
    found = {}
    for name in dict.fromkeys(names.split("\n")):
        text = (lockfile.read(os.path.join(root, name)) or b"").decode("utf-8", "replace") if name else ""
        revision, parent = REVISION.search(text), PARENT.search(text)
        if revision and parent:
            value = parent[1].split("#")[0]
            found[revision[1]] = (re.findall(r"['\"]([^'\"]+)['\"]", value), name)
    return found


def starting_point(found):
    """The revision the new migrations build on ('base' when there is none)."""
    outside = {p for parents, _ in found.values() for p in parents if p not in found}
    if any(not parents for parents, _ in found.values()):
        outside.add("base")
    if len(outside) != 1:
        raise Stop(f"the new migrations start from {len(outside)} places ({', '.join(sorted(outside))}). Put them in "
                   "one line first, then rehearse")
    return outside.pop()


def docker(*args, timeout=300):
    return subprocess.run(["docker", *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


class Database:
    """A Postgres container that only this machine can reach. It goes when the `with` block ends."""

    def __init__(self, image):
        self.image, self.name = image, "dev-flow-" + secrets.token_hex(4)
        self.password = secrets.token_hex(12)

    def __enter__(self):
        if not shutil.which("docker"):
            raise Stop("Docker isn't installed, so the migration was NOT rehearsed. Tell the user")
        if docker("info").returncode:
            raise Stop("Docker isn't running, so the migration was NOT rehearsed. Ask the user to start it")
        r = docker("run", "--rm", "-d", "--name", self.name, "-e", "POSTGRES_PASSWORD=" + self.password,
                   "-e", "POSTGRES_DB=rehearsal", "-p", "127.0.0.1::5432", self.image)
        if r.returncode:
            raise Stop("the database container didn't start: " + r.stderr.strip()[-400:])
        try:
            self.port = docker("port", self.name, "5432/tcp").stdout.strip().rsplit(":", 1)[-1]
            for _ in range(120):
                # Over TCP: while it sets itself up, the image runs a first server that only listens on a socket.
                if docker("exec", self.name, "pg_isready", "-h", "127.0.0.1", "-d", "rehearsal").returncode == 0:
                    return self
                time.sleep(0.5)
            raise Stop("the database container didn't become ready in a minute")
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *_):
        docker("rm", "-f", "-v", self.name)

    def url(self, scheme):
        return f"{scheme}://postgres:{self.password}@127.0.0.1:{self.port}/rehearsal"


def rehearse(root):
    settings = lockfile.settings(root)
    config = {**DEFAULTS, **settings.get("database", {})}
    found = new_revisions(root, settings["base"])
    if not found:
        return "No new migrations on this branch, so there was nothing to rehearse.\n", True
    start = starting_point(found)
    alembic, report, ok = config["alembic"], [], True

    def run(command, url):
        env = {**os.environ, config["env"]: url, "PYTHONDONTWRITEBYTECODE": "1"}
        r = subprocess.run(command, shell=True, cwd=root, env=env, capture_output=True, timeout=900)
        out, err = (b.decode("utf-8", "replace").replace("\r\n", "\n") for b in (r.stdout, r.stderr))
        return r.returncode, out, err

    with Database(config["image"]) as db:
        url = db.url(config["scheme"])
        dead = f"{config['scheme']}://nobody:nothing@127.0.0.1:1/nowhere"
        if run(f"{alembic} current", dead)[0] == 0:
            raise Stop(f"STOPPED before changing anything. `{alembic} current` reached a database although "
                       f"{config['env']} pointed nowhere, so this project gets its address somewhere else and the "
                       f"rehearsal could have changed a real database. Set `database.env` in {lockfile.SETTINGS} to "
                       "the variable that migrations/env.py reads")
        code, out, err = run(f"{alembic} current", url)
        if code:
            raise Stop(f"`{alembic} current` failed on the throwaway database, so nothing was rehearsed:\n"
                       + (out + err)[-1500:])

        def step(title, command, required=True):
            nonlocal ok
            began = time.time()
            code, out, err = run(command, url)
            report.append(f"| {title} | {'ok' if code == 0 else 'FAILED'} | {time.time() - began:.1f}s |")
            if code:
                ok = False
                report.append(f"\n```\n{(out + err).strip()[-3000:]}\n```\n")
                if required:
                    raise Stop("")
            return out

        try:
            if start != "base":
                step(f"Build the schema as it is on `{settings['base']}` (`{start}`)", f"{alembic} upgrade {start}")
            if config["seed"]:
                step("Add seed data", config["seed"])
            step("Upgrade", f"{alembic} upgrade head")
            step("Models match the database (`alembic check`)", f"{alembic} check", required=False)
            step("Way back: downgrade", f"{alembic} downgrade {start}")
            step("Upgrade again", f"{alembic} upgrade head")
            if config["test"]:
                step("Database tests", config["test"], required=False)
        except Stop:
            pass
        code, sql, err = run(f"{alembic} upgrade {start}:head --sql", url)

    head = ["## Migration rehearsal", "", f"Migrations: {', '.join(f'`{f}`' for _, f in found.values())}",
            f"Database: throwaway `{config['image']}`, removed afterwards", "",
            "| Step | Result | Time |", "| :- | :- | :- |"]
    foot = [""]
    if not config["seed"]:
        foot += ["**The tables were empty.** An upgrade that fails on existing rows (a new NOT NULL column, a unique "
                 "index) would still pass here. Set `database.seed` to rehearse with rows.", ""]
    if not config["test"]:
        foot += ["No database tests ran: `database.test` isn't set.", ""]
    foot += ["### Locks", "", squawk(sql) if code == 0 else "Not checked: there is no SQL to read.", "", "### SQL", "",
             f"```sql\n{sql.strip()}\n```" if code == 0 else f"`--sql` failed:\n```\n{err.strip()[-800:]}\n```", ""]
    return "\n".join(head + report + foot), ok


def squawk(sql):
    """What Squawk (https://squawkhq.com) says about the locks this SQL takes. A warning is for the user to weigh."""
    if not shutil.which("squawk"):
        return ("**Not checked:** Squawk isn't installed (`pip install squawk-cli` or `npm install -g squawk-cli`). "
                "Read the SQL for locks by hand.")
    r = subprocess.run(["squawk", "--reporter", "gcc", "--stdin-filepath", "migration.sql"], input=sql.encode("utf-8"),
                       capture_output=True)
    out = (r.stdout + r.stderr).decode("utf-8", "replace").strip()
    return ("Squawk found nothing." if r.returncode == 0 else f"Squawk warns:\n```\n{out[-6000:]}\n```")


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    root = lockfile.git(os.getcwd(), "rev-parse", "--show-toplevel")
    try:
        if not root:
            raise Stop("this folder is not in a git repository")
        report, ok = rehearse(root)
    except (Stop, subprocess.TimeoutExpired) as e:
        report, ok = f"dev-flow rehearsal: {e}\n", False
    print(report)
    if len(sys.argv) == 3 and sys.argv[1] == "--report":
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            f.write(report)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
