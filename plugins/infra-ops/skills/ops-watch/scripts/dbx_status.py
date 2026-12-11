"""Read-only Databricks health summary for the ops-watch digest. Stdlib only, Python 3.10+.

  python3 dbx_status.py --profile <cli profile> [--hours 24] [--cli databricks] [--limit 200]
  python3 dbx_status.py selftest

Lists job runs that started in the window and pipelines whose latest update failed, using only
`databricks jobs list-runs` and `databricks pipelines list-pipelines` (both reads). Prints a short
summary: counts, then one line per failed or still-running item. Never prints tokens or configs.
Exit 0 with a `DBX: unavailable` line when the CLI fails, so a scheduled digest still completes.
"""
import argparse
import datetime
import json
import subprocess
import sys

FAILED = {"FAILED", "TIMEDOUT", "CANCELED", "MAXIMUM_CONCURRENT_RUNS_REACHED", "INTERNAL_ERROR",
          "UPSTREAM_FAILED", "UPSTREAM_CANCELED"}


def items(data, key):
    """The CLI prints a bare array for paginated lists; older versions wrap it in an object."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get(key) or []
    return []


def run_cli(cli, profile, *args):
    cmd = [cli, *args, "-o", "json", "-p", profile]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=90, encoding="utf-8", errors="replace")
    if out.returncode != 0:
        first = (out.stderr or out.stdout).strip().splitlines()[:1]
        raise RuntimeError(f"`{' '.join(args[:2])}` exited {out.returncode}: {first[0][:160] if first else ''}")
    return json.loads(out.stdout or "[]")


def stamp(ms):
    try:
        return datetime.datetime.fromtimestamp(int(ms) / 1000, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except (TypeError, ValueError, OSError):
        return "?"


def summarize(runs, pipelines):
    lines, bad, active = [], 0, 0
    for r in runs:
        state = r.get("state") or {}
        result = state.get("result_state") or (r.get("status") or {}).get("termination_details", {}).get("code")
        life = state.get("life_cycle_state") or (r.get("status") or {}).get("state")
        name = r.get("run_name") or f"job {r.get('job_id', '?')}"
        if result in FAILED:
            bad += 1
            msg = (state.get("state_message") or "").replace("\n", " ")[:140]
            lines.append(f"  FAILED  {name} · run {r.get('run_id')} · {stamp(r.get('start_time'))} · {result}"
                         + (f" · {msg}" if msg else ""))
        elif life in ("PENDING", "RUNNING", "QUEUED", "BLOCKED", "WAITING_FOR_RETRY"):
            active += 1
            lines.append(f"  RUNNING {name} · run {r.get('run_id')} · since {stamp(r.get('start_time'))}")
    pfail = 0
    for p in pipelines:
        latest = (p.get("latest_updates") or [{}])[0]
        if latest.get("state") == "FAILED" or p.get("health") == "UNHEALTHY":
            pfail += 1
            lines.append(f"  PIPELINE {p.get('name', p.get('pipeline_id', '?'))} · latest update "
                         f"{latest.get('state', '?')} · health {p.get('health', '?')}")
    head = (f"DBX: {len(runs)} job runs in window, {bad} failed, {active} still running; "
            f"{len(pipelines)} pipelines, {pfail} failing")
    return "\n".join([head] + lines)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", required=True)
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--cli", default="databricks")
    ap.add_argument("--limit", type=int, default=200)
    a = ap.parse_args(argv)
    since = int((datetime.datetime.now(datetime.timezone.utc)
                 - datetime.timedelta(hours=a.hours)).timestamp() * 1000)
    try:
        runs = items(run_cli(a.cli, a.profile, "jobs", "list-runs", "--start-time-from", str(since),
                             "--limit", str(min(a.limit, 25))), "runs")[:a.limit]
        pipelines = items(run_cli(a.cli, a.profile, "pipelines", "list-pipelines"), "statuses")
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"DBX: unavailable ({e})")
        return 0
    print(summarize(runs, pipelines))
    return 0


def selftest():
    runs = [
        {"run_id": 1, "run_name": "nightly", "start_time": 1765400000000,
         "state": {"life_cycle_state": "TERMINATED", "result_state": "SUCCESS"}},
        {"run_id": 2, "run_name": "refresh", "start_time": 1765400000000,
         "state": {"life_cycle_state": "INTERNAL_ERROR", "result_state": "FAILED", "state_message": "Task x\nfailed"}},
        {"run_id": 3, "job_id": 9, "start_time": 1765400000000, "state": {"life_cycle_state": "RUNNING"}},
    ]
    pipes = [{"name": "sync", "latest_updates": [{"state": "FAILED"}], "health": "UNHEALTHY"},
             {"name": "ok", "latest_updates": [{"state": "COMPLETED"}], "health": "HEALTHY"}]
    out = summarize(runs, pipes)
    assert out.splitlines()[0] == "DBX: 3 job runs in window, 1 failed, 1 still running; 2 pipelines, 1 failing", out
    assert "FAILED  refresh · run 2" in out and "Task x failed" in out and "RUNNING job 9" in out, out
    assert "PIPELINE sync" in out and "PIPELINE ok" not in out, out
    assert items({"runs": [1]}, "runs") == [1] and items([2], "runs") == [2] and items(None, "runs") == []
    assert summarize([], []).startswith("DBX: 0 job runs")
    assert stamp("x") == "?"
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]:
        selftest()
    else:
        sys.exit(main(sys.argv[1:]))
