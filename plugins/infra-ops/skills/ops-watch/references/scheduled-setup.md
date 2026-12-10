# Running ops-watch as Desktop scheduled tasks

Use **local** scheduled tasks in the Claude desktop app (Code tab, Scheduled, New task, "Only on this computer").
They run on this machine, so they can use `az`, the Databricks CLI, the local Azure DevOps MCP server and the vault.
Cloud scheduled tasks start from a fresh clone with claude.ai connectors only, so they can't reach these.
Local tasks run only while the app is open and the computer is awake; a missed run gets one catch-up run on wake.
Source: https://code.claude.com/docs/en/desktop-scheduled-tasks (check it if the UI differs).

## One task per project and mode

| Setting | Digest | Drift |
|---|---|---|
| Name | `<project>-ops-digest` | `<project>-drift` |
| Folder | the project's repo folder | same |
| Schedule | Weekdays, 08:30 | Weekdays while implementing, otherwise Weekly (Monday 08:45) |
| Permission mode | Ask permissions (the default) | same |
| Worktree | off (reads only) | off |

Never use Bypass permissions for these tasks. With Ask permissions, anything not allowed below waits for a person
instead of running, so a surprise becomes a stalled run, not a change.

Prompt (digest; for drift replace `digest` with `drift`):

```
Run the ops-watch skill in digest mode for this project. This is an unattended scheduled run: read-only,
no questions, no messages to anyone. Write the vault note and stop.
```

## Read-only permission profile

Add to `"permissions"."allow"` in `~/.claude/settings.json` (allow rules there apply to scheduled runs). They are
reads, so they are also safe in your normal sessions. Replace the paths with yours; on Windows, rules use
`//c/Users/<you>/...` paths. Both `PowerShell(...)` and `Bash(...)` forms are given because the agents run `az`
through PowerShell on Windows.

```json
[
  "PowerShell(az account show *)",
  "PowerShell(az containerapp show *)", "PowerShell(az containerapp list *)",
  "PowerShell(az containerapp revision list *)", "PowerShell(az containerapp replica list *)",
  "PowerShell(az containerapp logs show *)",
  "PowerShell(az webapp show *)", "PowerShell(az webapp list *)",
  "PowerShell(az monitor log-analytics query *)",
  "PowerShell(az afd profile show *)", "PowerShell(az afd endpoint list *)", "PowerShell(az afd route list *)",
  "PowerShell(az afd security-policy list *)",
  "PowerShell(az network front-door waf-policy show *)",
  "PowerShell(az network nsg show *)", "PowerShell(az network nsg list *)", "PowerShell(az network nsg rule list *)",
  "PowerShell(az network private-endpoint list *)",
  "PowerShell(az storage account show *)", "PowerShell(az storage account list *)",
  "PowerShell(az keyvault show *)", "PowerShell(az acr show *)", "PowerShell(az acr repository show-tags *)",
  "PowerShell(az resource list *)", "PowerShell(az resource show *)",
  "PowerShell(wsl -e python3 /mnt/c/Users/<you>/.claude/claude-kit/bin/dbx_status.py *)",
  "Bash(databricks bundle validate *)",
  "Edit(//c/Users/<you>/Documents/<vault>/Projects/*/Ops/**)",
  "Edit(//c/Users/<you>/AppData/Local/Temp/claude-log-triage/**)"
]
```

Not on the list on purpose: `az keyvault secret show`, `appsettings list`, `keys list` (the security guard denies
them without a names-only `--query` anyway), any `create|update|delete|set|restart`, `databricks bundle deploy`,
`jobs run-now`, Azure DevOps write tools, `git push`. Don't add a bare `PowerShell` or `Bash` allow rule.

Keep the security guard (infra-ops) installed: it still asks before production changes and logs every change to
`~/.claude/audit/`, which the digest reads back the next morning.

Optional, stricter: set `"permissions": {"denyInsteadOfPrompting": true}` only if you never want an unattended
run to wait for you. It applies to every session, so most people leave it off.

## First runs (do these before turning the schedule on)

1. Copy the skill's `scripts/dbx_status.py` to `~/.claude/claude-kit/bin/` and run it by hand once with your profile.
2. Create the task, click **Run now**, and open the run's session. Answer each prompt: allow reads with
   "always allow"; deny anything that writes and fix the prompt or the rules instead.
3. Repeat until three runs in a row finish with no prompt. Then turn the schedule on.
4. Review the task's **Always allowed** panel: revoke anything broader than one read command.

## Off switch and review

- Pause a task from its detail page (Status: Paused). Deleting it archives its sessions.
- Monthly: read the Always allowed panel and the audit log; remove rules you no longer need.
- If a note ever reports a change it didn't expect in the audit trail, pause the tasks and look before anything else.
