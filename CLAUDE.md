# claude-kit: maintaining this repo

A public plugin marketplace (`.claude-plugin/marketplace.json`) with four plugins under `plugins/`:
`vault-memory`, `infra-ops`, `dev-flow`, `toolbox`. Each plugin has `.claude-plugin/plugin.json` and any of `skills/<name>/SKILL.md`,
`agents/<name>.md`, `hooks/hooks.json`.

## Rules

- **Method, not facts.** Skills hold how to do something. Anything specific to one user (paths, resource names,
  IDs, hosts, org/project names, URLs) lives in `~/.claude/claude-kit/<file>`, which the skill reads at run time and
  offers to create on first use. Never commit personal names, emails, local paths, secrets, subscription/tenant/
  workspace IDs, internal hostnames or company names. Examples use placeholders (`contoso`, `00000000-...`).
- **Self-contained skills.** Everything a skill uses sits in its own folder (`scripts/`, `references/`, `assets/`),
  referenced via `${CLAUDE_SKILL_DIR}` so the folder also works when copied by `npx skills add`. The one exception is
  `dev-flow`: its three skills share the scripts in `build/scripts/`, and they are no use without the plugin's hooks.
- **Skill format.** Frontmatter `name` equals the folder name (lowercase, hyphens); `description` says what it does
  and when to use it, third person, under 1,024 characters. Keep `SKILL.md` under 500 lines; move detail into
  reference files one level deep.
- **Hooks** run through `hooks/py.sh` (picks `python3` or `python`) with `${CLAUDE_PLUGIN_ROOT}` paths, stdlib-only
  Python 3.10+, and must exit 0 on internal errors (exit 2 blocks the user).
- **No `version` in `plugin.json`**: every commit is a new version.
- Adding, removing or renaming a skill or agent: update the README's Reference section and the plugin description.
- README pictures are drawn by `docs/images/build.py` (light and dark versions). Edit that script and run it, not the
  `.svg` files. The guard replies quoted in the README are real output: rerun them when a rule's wording changes.

## Before committing

```
python3 -I -S plugins/infra-ops/hooks/guard.py selftest
python3 -I -S plugins/vault-memory/skills/vault/scripts/vault.py selftest
python3 -I -S plugins/infra-ops/skills/ops-watch/scripts/dbx_status.py selftest
python3 -I -S plugins/dev-flow/skills/build/scripts/flow.py selftest
python3 -I -S .github/scripts/privacy_scan.py
```

(`python` instead of `python3` on Windows.) A guard rule change needs a new case in `CASES` in `guard_rules.py`.
A way round the test lock needs a new line in `cheats` in `selftest.py`. CI has no Docker database, so after changing
`rehearse.py` run it by hand on a repo with a migration.
The privacy scan catches real-looking emails, user folders, GUIDs, Azure DevOps orgs and cloud hostnames; company
and client names come from the `PRIVACY_DENYLIST` repository secret, so still read the staged diff for anything
personal or company-specific (see Rules). GitHub Actions runs the self-tests on
Windows, macOS and Linux and `claude plugin validate` on every push.

## Commits

Small and focused, imperative subject, body says why. `main` is protected: work on a branch, open a pull request, and
leave the merge to the maintainer.

The protection names the checks it needs, and they come from the job and matrix names in `test.yml`. If you rename a job
or change a required matrix entry, `main` waits for a check that no longer exists until the maintainer updates the
ruleset (Settings > Rules > Rulesets).
