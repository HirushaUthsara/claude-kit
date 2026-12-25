---
name: setup
description: Prepares a repo for dev-flow, once. Finds or writes its single check command, adds the settings file, and adds a CI step that reports when an approved test was changed. Leaves the result on a branch for the user to review. The user starts it with /dev-flow:setup.
disable-model-invocation: true
---

# Set up a repo for dev-flow

This is done once per repo. The result is a small branch for the user to review. Change no product code.

## 1. Look first

Find how the repo tests, lints, type-checks and builds today: CI files, `Makefile`, `justfile`, `package.json`,
`pyproject.toml`, `CLAUDE.md`. Note the base branch, whether it is GitHub or Azure DevOps, and whether it uses Alembic.

## 2. One check command

The build is finished when this command passes, so it has to be one that the user would trust.

- If one command already covers what CI runs, use it. Otherwise add the smallest script that runs those same steps and
  stops at the first failure (`scripts/check.py` works on every system). Don't add new tools.
- Run it. It must pass on the base branch today, and finish well under `check_timeout` (540 seconds at most). If it fails
  today, stop and show the user: the build can't tell their old failure from a new one.
- Prove that it can fail: break one line, run it, see it fail, and put the line back.

## 3. Ask the user, in one message

Give your recommendation for each, so they can answer "your picks":

1. The check command you found, and what it leaves out.
2. `your_part`: should they write one key piece of each job themselves? Suggest yes for a personal repo and no for work.
3. If the repo uses Alembic: which command adds a few realistic, invented rows for the rehearsal? Without rows it can't
   catch an upgrade that only fails on existing data. Never use real data.

## 4. Write the files

On a new branch:

1. `.dev-flow.json`, from [assets/dev-flow.json](assets/dev-flow.json). Leave out `database` if there is none. Set
   `test_one` to run a single test by its id. In `protect`, list the check script, `.dev-flow/verify_lock.py` and the CI
   file, so that a build can't quietly change them.
2. `.dev-flow/verify_lock.py`: a copy of `${CLAUDE_SKILL_DIR}/../build/scripts/lockfile.py`. CI can't see this plugin, so
   it needs its own copy.
3. `.dev-flow/.gitignore`, with the lines `design.html`, `review.diff`, `rehearsal.md` and `__pycache__/`.
4. CI: add the steps from [assets/github.yml](assets/github.yml) or
   [assets/azure-pipelines.yml](assets/azure-pipelines.yml) to the existing pipeline, matching its versions and style.
   Add a new file only if there is no CI.
5. `CLAUDE.md`: at most five lines, and only what isn't there yet: the check command, and that specs live in the specs
   folder. Say nothing a tool already enforces.

## 5. Show that it works

Run the check command and `python .dev-flow/verify_lock.py <base>`; both must pass. Show the user the diff and say in a
few lines what it does and doesn't protect. Commit, and offer to open the pull request.

Tell them two things they have to do themselves, because only an owner can:

- Make the CI check **required** before merging (GitHub: Settings > Rules. Azure DevOps: a build validation policy on the
  base branch, which also is what makes the pipeline run on pull requests from Azure Repos). Without that the report is
  advice.
- A pull request can change its own CI file. If that matters here, require their review for `.github/` or the pipeline
  file.
