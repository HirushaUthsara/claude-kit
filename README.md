<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/hero-dark.svg">
    <img src="docs/images/hero-light.svg" width="830" alt="claude-kit: memory, guardrails and learning for your coding agent. It remembers, asks first and teaches.">
  </picture>
</p>

<p align="center">
  <a href="#30-second-setup"><b>Set up</b></a> ·
  <a href="#pick-your-problem"><b>Pick your problem</b></a> ·
  <a href="#guess-what-the-guard-does"><b>Try the guard</b></a> ·
  <a href="#reference"><b>Everything inside</b></a> ·
  <a href="#your-setup-stays-yours"><b>Your settings</b></a>
</p>

Skills for engineers who run real systems: give your agent a long-term memory in Obsidian, make it ask before it changes
production in Azure or Databricks, stop it printing secrets by accident, and learn new topics properly. Markdown plus a
few small scripts, MIT, made to be adapted.

## 30-second setup

**In Claude Code**, add the kit once:

```
/plugin marketplace add HirushaUthsara/claude-kit
```

Then install the plugins you want, one command at a time:

```
/plugin install vault-memory@claude-kit
```
```
/plugin install infra-ops@claude-kit
```
```
/plugin install dev-flow@claude-kit
```
```
/plugin install toolbox@claude-kit
```

Restart Claude Code once so the hooks load. **Then just use it.** There is no config step: the first time a skill needs
something about your setup, such as your vault folder, it asks once and offers to save the answer on your machine.

<details>
<summary><b>I use Cursor, Codex, GitHub Copilot, Gemini CLI, OpenCode, Windsurf or another agent</b></summary>

<br>

Most of the skills work in any agent that reads skills, through [`npx skills`](https://github.com/vercel-labs/skills).
This copies editable files into your project; add `-g` for all projects:

```
npx skills@latest add HirushaUthsara/claude-kit
```

It asks which skills and which agent. Update later with `npx skills@latest update`.

The hooks, the subagents and the security guard need Claude Code. `azure-ops`, `ops-watch` and `antigravity-factory` are
written for it too.

Pick one method per agent: installing both ways gives every skill twice.

</details>

<details>
<summary><b>Getting updates</b></summary>

<br>

Every commit here is a new version. To get them automatically, open `/plugin` → **Marketplaces** → **claude-kit** and
turn on auto-update (it is off by default for third-party marketplaces). To update by hand, choose **Update
marketplace** in the same place, or run `claude plugin update <plugin>@claude-kit` in a terminal.

</details>

<details>
<summary><b>What you need installed</b></summary>

<br>

- **For the vault script and the hooks:** Python 3.10+ as `python3` (macOS, Linux) or `python` (Windows). Standard
  library only. On Windows the hooks also need Git Bash, which Claude Code uses for hooks when it is installed.
- **For vault-memory:** an [Obsidian](https://obsidian.md) vault, which is a folder of Markdown notes.
- **For the Azure skills and agents:** `az`, run through Claude Code's
  [PowerShell tool](https://code.claude.com/docs/en/tools-reference#powershell-tool). On macOS and Linux that means
  installing PowerShell 7 and setting `CLAUDE_CODE_USE_POWERSHELL_TOOL=1`.
- **Only for the skill that uses it:** the Databricks CLI, `gh`, the Azure DevOps MCP server (named `azure-devops`),
  `agy` (the Antigravity CLI), and Docker for `dev-flow`'s migration rehearsal.

The self-tests are set to run on Windows, macOS and Linux for every push:
[see the latest runs](https://github.com/HirushaUthsara/claude-kit/actions/workflows/test.yml).

</details>

## Pick your problem

Click the one that sounds like you.

<p align="center">
  <a href="#i-explained-this-to-it-yesterday"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/tile-memory-dark.svg"><img src="docs/images/tile-memory-light.svg" width="400" alt="I explained this to it yesterday: the vault skill"></picture></a>
  <a href="#where-were-we"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/tile-handoff-dark.svg"><img src="docs/images/tile-handoff-light.svg" width="400" alt="Where were we? The handoff skill"></picture></a>
  <a href="#it-almost-ran-that-against-prod"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/tile-guard-dark.svg"><img src="docs/images/tile-guard-light.svg" width="400" alt="It almost ran that against prod: the security guard"></picture></a>
  <a href="#the-pr-review-is-full-of-noise"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/tile-review-dark.svg"><img src="docs/images/tile-review-light.svg" width="400" alt="The PR review is full of noise: the ado-pr-review skill, for Azure DevOps"></picture></a>
  <a href="#i-want-to-learn-this-not-skim-it"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/tile-learn-dark.svg"><img src="docs/images/tile-learn-light.svg" width="400" alt="I want to learn this, not skim it: two learning skills"></picture></a>
  <a href="#i-asked-for-a-strategy-and-got-a-to-do-list"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/tile-strategy-dark.svg"><img src="docs/images/tile-strategy-light.svg" width="400" alt="I asked for a strategy and got a to-do list: the strategy skill"></picture></a>
</p>

Or: [it said done, and it wasn't](#it-said-done-and-it-wasnt).

Something else, like a slow Windows PC or a morning check on Azure? It's in the [full list](#reference).

### I explained this to it yesterday

Keep project knowledge in an Obsidian vault and let the agent read only the section it needs, not the whole note.
**[vault](plugins/vault-memory/skills/vault/SKILL.md)** finds and reads one section at a time and writes dated updates
back.

Keep each project's notes in `Projects/<name>/`. On first use it asks where your vault is and which code folder belongs to
which project.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/vault-dark.svg">
    <img src="docs/images/vault-light.svg" width="600" alt="An example project note of about 480 tokens, split into sections. The agent reads only the Checkout timeouts section, about 104 tokens.">
  </picture>
  <br>
  <sub>A made-up note. The section sizes are the vault script's own estimates.</sub>
</p>

> **Try saying:** "What did we decide about the checkout timeouts?"

<details>
<summary>What the hooks add in Claude Code</summary>

<br>

- When a session starts, the agent gets a short index of your project's notes.
- When you send a message, it gets pointers to notes that look relevant.
- When a long conversation is compacted (shortened to free up space), it is told what to keep.
- When you come back to a folder, it gets a pointer to your last session there and the command to resume it.

The last two work without a vault.

</details>

### Where were we?

Ask for a handoff at the end of a session. **[handoff](plugins/vault-memory/skills/handoff/SKILL.md)** saves where the
work stands and prints a resume prompt that you can paste into any fresh session, on any account or machine.

```mermaid
flowchart TD
    A["Today's session"] --> H["Handoff"]
    H --> V["Your vault:<br/>status, decisions, next step"]
    H --> P["A resume prompt<br/>to paste"]
    V --> B["Tomorrow's session<br/>carries on"]
    P --> B
```

> **Try saying:** "Wrap up, I'll continue tomorrow."

### It almost ran that against prod

In Claude Code, the infra-ops plugin adds a **security guard**. It checks each command before it runs, then blocks it,
asks you, or stays out of the way. It knows git, Azure, Databricks and Azure DevOps commands, pull request merges,
Alembic and `psql`. It does not check Terraform, `kubectl`, AWS or other database clients.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/guard-dark.svg">
    <img src="docs/images/guard-light.svg" width="600" alt="git push --force is blocked because it rewrites shared history. databricks bundle deploy -t prod asks you because it changes production. databricks bundle validate -t prod runs because it only reads.">
  </picture>
</p>

#### Guess what the guard does

Blocked, asks you, or runs? Pick an answer, then open the command. The replies are the guard's own, from putting these
commands through it. "Runs" means the guard stays out of the way; Claude Code's own permission prompts still apply.

<details>
<summary><code>cat .env</code></summary>

> **Blocked.** Blocked by the security guard: prints the secret file `.env`; show variable names only, e.g.
> `cut -d= -f1 .env` or `(Get-Content .env) -replace '=.*'`

</details>
<details>
<summary><code>cat .env.example</code></summary>

> **Runs.** The guard says nothing: an example file holds no secrets.

</details>
<details>
<summary><code>git push origin feature/login</code></summary>

> **Runs.** The guard says nothing. It notes the push in your audit log.

</details>
<details>
<summary><code>git push origin main</code></summary>

> **Asks you.** Security guard: pushes to protected branch main. Approve only if you intended this.

</details>
<details>
<summary><code>git push --force origin feature/login</code></summary>

> **Blocked.** Blocked by the security guard: force-push rewrites shared history; push a new commit instead, or let the
> user force-push themselves

</details>
<details>
<summary><code>alembic upgrade head</code></summary>

> **Asks you.** Security guard: may change a shared database (`alembic upgrade`); a local one runs without asking when
> the command names its host, e.g. localhost. Approve only if you intended this.

</details>
<details>
<summary><code>az containerapp update -n contoso-api-prod -g rg-contoso-prod --image contoso/api:2</code></summary>

> **Asks you.** Security guard: Azure change in production (`az containerapp update`). Approve only if you intended
> this.

</details>
<details>
<summary><code>az containerapp show -n contoso-api-prod -g rg-contoso-prod --query properties.runningStatus</code></summary>

> **Runs.** The guard says nothing: it is production, but the command only reads.

</details>

<br>

[More on what the guard checks](#the-security-guard-claude-code), and what it can't do, is further down.

The guard catches accidents. **[azure-ops](plugins/infra-ops/skills/azure-ops/SKILL.md)** and
**[databricks-ops](plugins/infra-ops/skills/databricks-ops/SKILL.md)** add the habits: read the current state before
changing it, explain what a change could break and how to undo it, and get one approval per irreversible command.

### It said done, and it wasn't

The **dev-flow** plugin takes one line to a tested change, and stops for you twice: when a wrong design is cheap to
change, and when a wrong test is.

```mermaid
flowchart TD
    A["/dev-flow:design<br/>one line from you"] --> S1{{"You approve the design<br/>and its numbered rules"}}
    S1 --> S2{{"You see each rule's test<br/>failing, and approve them"}}
    S2 --> B["/dev-flow:build<br/>tests locked, fresh session"]
    B --> C["The repo's check decides<br/>when it is done"]
    C --> R["A reviewer that can only read<br/>compares it with the spec"]
    R --> M["You merge"]
```

**[build](plugins/dev-flow/skills/build/SKILL.md)** starts only when you type it, and refuses to start if the hooks that
lock the tests aren't running. For a one-line fix, skip all of this and just ask.

> **Try saying:** "/dev-flow:design keep every reading instead of overwriting the last one"

<details>
<summary>What is enforced, and what isn't</summary>

<br>

| | |
|---|---|
| Starting a build | Only you can: it needs your typed command |
| Editing an approved test, the spec, or a test config file | Refused |
| Changing one through the shell instead | Not refused, but found when Claude tries to finish, and again by CI |
| Finishing while the check fails | Sent back with the output; after three failures it stops and tells you |
| Migrations | Rehearsed on a throwaway Postgres in Docker, after proving that the project really points there |
| Cheating inside the product code, such as a special case for a test's value | Not blocked: the reviewer looks for it |
| A new dependency | Claude is told to ask first; nothing enforces it |

CI reports a changed test only if you make that check required, and a pull request can edit its own CI file.
`/dev-flow:setup` prepares a repo once and says which switches are yours to set. It covers GitHub and Azure DevOps.

</details>

### The PR review is full of noise

**[ado-pr-review](plugins/infra-ops/skills/ado-pr-review/SKILL.md)** reviews an Azure DevOps pull request, checks every
finding against the source branch, and posts only what you approve.

```mermaid
flowchart TD
    A["Pull request"] --> R["AI reviewers read it"]
    R --> C["Each finding is checked"]
    C -->|confirmed| Y["You pick"]
    C -->|"can't confirm"| D["Dropped"]
    Y --> P["Comments posted"]
```

After the author pushes fixes, ask again: it checks each of your open comments, tells you which are really fixed, and
marks those as fixed once you agree.

> **Try saying:** "Review this PR", with the link.

### I want to learn this, not skim it

**[accelerated-learning](plugins/toolbox/skills/accelerated-learning/SKILL.md)** tutors you one idea at a time, starting
from what you can already do.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/learn-dark.svg">
    <img src="docs/images/learn-light.svg" width="600" alt="Five steps going up: 1, try it first. 2, one idea at a time. 3, one check before moving on. 4, less help each time. 5, review later.">
  </picture>
</p>

> **Try saying:** "Teach me how Azure virtual networks work."

Prefer videos and quizzes? **[notebooklm-study](plugins/toolbox/skills/notebooklm-study/SKILL.md)** turns NotebookLM into
a study loop with verified sources, quizzes and a progress tracker.

### I asked for a strategy and got a to-do list

**[strategy](plugins/toolbox/skills/strategy/SKILL.md)** helps you reach one clear choice for a product, a career or a
goal that keeps slipping. It also tells you plainly when what you have is a goal or a plan.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/strategy-dark.svg">
    <img src="docs/images/strategy-light.svg" width="600" alt="Crossed out: a goal, being better, a to-do list, a label, both sides at once. What remains: one clear choice, resting on something true you noticed, with what it costs you and what would prove it wrong.">
  </picture>
</p>

> **Try saying:** "Is this a strategy?", and paste what you have.

## Reference

Four plugins. Open one to see everything in it. Most skills start by themselves when your request fits. To start one
yourself in Claude Code, type its command with the plugin's name in front, as shown.

<details>
<summary><b>vault-memory</b>: project memory in Obsidian (2 skills, 1 agent, hooks)</summary>

<br>

- **[vault](plugins/vault-memory/skills/vault/SKILL.md)**: look up or record project knowledge in an Obsidian vault
  at section level. Ships its own stdlib Python script. Used automatically when a question needs project context.
- **[handoff](plugins/vault-memory/skills/handoff/SKILL.md)** `/vault-memory:handoff`: record where the work stands and
  print a self-contained resume prompt. Needs `vault` installed next to it for the vault part.
- Claude Code only: **vault-scout** agent (answers questions that span many notes without filling your context) and
  hooks (project index at session start, note pointers per prompt, the vault command for subagents, what to keep
  when context is compacted, and a pointer to the last session in this folder with its resume command). The
  compaction and last-session hooks work without a vault.

</details>

<details>
<summary><b>infra-ops</b>: safer Azure, Databricks and Azure DevOps work (4 skills, 3 agents, security guard)</summary>

<br>

- **[azure-ops](plugins/infra-ops/skills/azure-ops/SKILL.md)**: change, deploy and track Azure against a written
  state store (`target` / `intended` / `observed` per resource, drift vs violation, environment parity). The store is
  kept in the project's Claude Code memory.
- **[databricks-ops](plugins/infra-ops/skills/databricks-ops/SKILL.md)**: safety tiers for bundles, jobs, pipelines,
  notebooks and SQL; failed-run and deploy workflows.
- **[ado-pr-review](plugins/infra-ops/skills/ado-pr-review/SKILL.md)** `/infra-ops:ado-pr-review <link>`: verified Azure
  DevOps PR review, posted only on approval. Needs the Azure DevOps MCP server.
- **[ops-watch](plugins/infra-ops/skills/ops-watch/SKILL.md)**: read-only morning digest (errors, firewall blocks,
  restarts, failed Databricks runs) and UAT/prod drift check per project, written to the vault. Made to run as a
  Desktop scheduled task; [setup](plugins/infra-ops/skills/ops-watch/references/scheduled-setup.md) has the
  read-only permission profile.
- Claude Code only: agents **code-reviewer**, **log-triage** (read-only incident triage across Azure and Databricks
  logs), **azure-auditor** (read-only drift sweep), and the [**security guard**](#the-security-guard-claude-code) hook.

</details>

<details>
<summary><b>dev-flow</b>: from one line to a tested change (3 skills, 1 agent, hooks)</summary>

<br>

Claude Code only. You start each step by typing it.

- **[setup](plugins/dev-flow/skills/setup/SKILL.md)** `/dev-flow:setup`: once per repo. One check command, a small
  settings file (`.dev-flow.json`), and a CI step, on a branch for you to review.
- **[design](plugins/dev-flow/skills/design/SKILL.md)** `/dev-flow:design <what you want>`: reads the code, asks its
  questions together, shows the design as a local page, then shows a failing test for every rule.
- **[build](plugins/dev-flow/skills/build/SKILL.md)** `/dev-flow:build`: locks those tests and works until the check
  passes. `/dev-flow:build accept` approves tests that changed since. With `your_part` on, it leaves one key piece for you
  to write.
- **spec-reviewer** agent: compares the change with its spec. It has no tool that can edit or run anything.
- Two ideas come from others: asking in rounds and recording only decisions that are hard to undo, from Matt Pocock's
  skills; and fixing only the review findings that a run proves, from Lauren Tan's pstack.

</details>

<details>
<summary><b>toolbox</b>: learning, strategy, problem solving, a build loop and Windows diagnosis (6 skills, 1 hook)</summary>

<br>

- **[accelerated-learning](plugins/toolbox/skills/accelerated-learning/SKILL.md)**
  `/toolbox:accelerated-learning <topic>`: adaptive, visual, one-step-at-a-time tutoring.
- **[notebooklm-study](plugins/toolbox/skills/notebooklm-study/SKILL.md)**: the Study Loop with NotebookLM and a
  Study HQ tracker (the tracker page needs Claude's Artifacts).
- **[antigravity-factory](plugins/toolbox/skills/antigravity-factory/SKILL.md)**: Claude writes the spec and
  verifies; the Antigravity CLI (`agy`) implements, test-first, one cycle at a time. Written for Windows with WSL and
  Node projects.
- **[strategy](plugins/toolbox/skills/strategy/SKILL.md)**: form or check a strategy for a product, startup, career or
  personal goal. [Sources](plugins/toolbox/skills/strategy/references/sources.md) credits the thinkers it draws on and
  says where they disagree.
- **[first-principles](plugins/toolbox/skills/first-principles/SKILL.md)**: question a problem before solving it, then
  delete, simplify, speed up and automate, in that order. [Sources](plugins/toolbox/skills/first-principles/references/sources.md)
  says where the method has gone wrong and what testing did and didn't show.
- **[windows-perf-diagnosis](plugins/toolbox/skills/windows-perf-diagnosis/SKILL.md)**: read-only diagnosis of a
  slow, freezing or crashing Windows PC with bundled PowerShell scripts; ends in a short, prioritised report.
- Claude Code only: a hook that adds two sentences at session start, reminding Claude to use `first-principles` on
  substantial work and to skip it for small edits.

</details>

## The security guard (Claude Code)

A hook that runs before shell commands, file reads and searches. It reads the text of a command, so treat it as a seat
belt and not a lock. It can stop a harmless command that only mentions a risky one, and if the guard itself fails, for
example because Python is missing, the command goes through.

| It... | When |
|---|---|
| **blocks** | printing secrets, `git push --force`, `--no-verify` |
| **asks you** | Azure and Databricks changes in production, database changes, merges, pushes to protected branches, throwing away local work |
| **logs** | Azure, Databricks, database and Azure DevOps changes, merges and git pushes, with secrets redacted |
| **tells you** | when a settings file changes mid-session |

<details>
<summary><b>In more detail</b></summary>

<br>

- **Denies** printing secrets: `.env` and credential files, `az ... keys list` / connection strings / Key Vault values
  without a names-only `--query`, `databricks auth token`, commands that create credentials, printing the environment;
  `git push --force`; `--no-verify`.
- **Asks** before Azure and Databricks writes in production, any command with a prod target (`-t prod`, `TARGET=prod`),
  Azure DevOps pipeline runs, PRs set to merge by themselves or bypass policies, pushes to protected branches, deleting a
  remote branch, merging a pull request with `gh` or `az repos`, `--force-with-lease`, `reset --hard`, `clean -f`,
  `branch -D`, `checkout .` and `restore .`.
- **Asks** before `alembic upgrade`, `downgrade` and `stamp`, `pg_restore`, `dropdb`, and `psql` unless it only reads.
  It can't see which database a config file points to, so it asks every time, except when the command itself names this
  machine, such as `psql -h localhost`. A migration started inside a Python script or a Makefile gets past it: the
  strongest protection is to give the agent no write login for a shared database.
- **Logs** to `~/.claude/audit/<YYYY-MM>.jsonl`.

</details>

<details>
<summary><b>Teach it your names</b></summary>

<br>

It asks when a name contains `prod`, `production` or `prd` as a word of its own. UAT and staging names are only labelled
in the log. In `guard.json` ([example](examples/claude-kit/guard.json)):

- `prod`: patterns and IDs of yours that don't say "prod". Put IDs and hostnames under `triggers` as well.
- `uat`: the same, for the log label.
- `protected_branches`: replaces the built-in list, which is `main`, `master`, `development`, `develop`, `dev`, `uat`,
  `prod`, `production` and `release` branches.

</details>

<details>
<summary><b>Run the tests yourself</b></summary>

<br>

The guard ships with 140 self-test cases. From a clone of this repo:

```
python3 -I -S plugins/infra-ops/hooks/guard.py selftest
python3 -I -S plugins/vault-memory/skills/vault/scripts/vault.py selftest
python3 -I -S plugins/infra-ops/skills/ops-watch/scripts/dbx_status.py selftest
python3 -I -S plugins/dev-flow/skills/build/scripts/flow.py selftest
python3 -I -S .github/scripts/privacy_scan.py              # no personal or company details in tracked files
```

</details>

## Your setup stays yours

The skills hold the method. Your facts live in `~/.claude/claude-kit/` on your machine, never in this repo. Skills
create these files when you agree, or you can start from [`examples/claude-kit/`](examples/claude-kit/).

<details>
<summary><b>The settings files, who reads them and what they hold</b></summary>

<br>

| File | Read by | Holds |
|---|---|---|
| `vault.json` | vault, handoff, hooks | `vault_dir`; `projects`: repo folder → folder under `Projects/` |
| `vault.md`, `handoff.md` | vault, handoff | note naming, status notes, where your repos live |
| `guard.json` | security guard | extra prod/uat name patterns, IDs to watch, protected branches |
| `databricks.md` | databricks-ops, log-triage | environments, CLI profiles, workflows |
| `log-triage.md` | log-triage | apps, subscriptions, infra stores, known traps |
| `ops-watch.md` | ops-watch | per project: vault project, environments, bundle targets, drift cadence |
| `dev-flow-state/` | dev-flow hooks | written by the hooks: which build is open in each repo, and copies of its approved tests |
| `checkpoints.json` | vault-memory hooks | written by the hooks: last session per folder (id, time, branch) |
| `ado-pr-review.md` | ado-pr-review | organization, project, repos, clone folder |
| `notebooklm-study.md` | notebooklm-study | your Study HQ URL |
| `antigravity-factory.md` | antigravity-factory | your agy setup and probe settings |

`CLAUDE_KIT_DIR` moves the three `.json` files and `dev-flow-state/`. The `.md` files stay in `~/.claude/claude-kit/`.

The kit also writes the guard's audit log in `~/.claude/audit/`, a search index of your vault next to the settings files,
`azure-ops` notes in the project's Claude Code memory, and your progress from `accelerated-learning` in `learning/` in the
folder you work in, if it can write there.

</details>

## Make it yours

Fork it and edit the Markdown. Each skill is one folder with a `SKILL.md` (name, a description that says when to use
it, then the method) and any files it needs next to it. Keep facts out of skills: put them in a
`~/.claude/claude-kit/` file and have the skill read it.

## Contributing

Bug reports, ideas and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Report security problems
privately, as [SECURITY.md](SECURITY.md) describes.

## License

[MIT](LICENSE) © 2026 HirushaUthsara
