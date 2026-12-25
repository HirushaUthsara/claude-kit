---
name: build
description: Builds an approved dev-flow design in a fresh session, with the approved tests locked, until the repo's own check passes, then has a read-only reviewer compare it with the spec. Only the user can start it, by typing /dev-flow:build, and that is what approves the tests. "/dev-flow:build accept" approves tests that changed since.
disable-model-invocation: true
argument-hint: "[accept]"
allowed-tools: Bash(sh "${CLAUDE_SKILL_DIR}/scripts/flow.sh" *)
---

# Build

!`sh "${CLAUDE_SKILL_DIR}/scripts/flow.sh" flow.py start`

If the text above does not begin by saying that the build is open, or approved files differ, do what it says and stop.

The script is `sh "${CLAUDE_SKILL_DIR}/scripts/flow.sh" flow.py <command>`, called `flow.py` below.

## The deal

The user approved the spec and its tests. Until the pull request is merged those files are theirs, not yours.

- **Locked:** the approved tests, the spec, and everything that decides how tests run. An edit is refused. A change
  through the shell isn't refused, but the finish check finds it and CI reports it to the user.
- **When you stop, the repo's check runs by itself.** If it fails, you get the output and carry on. After three failed
  attempts the work goes back to the user.
- **If a test or rule looks wrong**, or you need a decision, run `flow.py pause "<reason>"`, then ask. Show why, with the
  smallest example. A wrong test is a useful thing to report, and never a reason to work round it.
- A new dependency, or anything the spec lists as not included: pause and ask first.

## 1. Prove the lock

Do what the last lines of the output above say. Then read the spec, the approved tests and the code they touch.

If nothing is committed yet, commit the spec, the tests and the lock file by themselves, so the user's approval is one
commit that is easy to find.

## 2. Build

Work rule by rule, in small commits. Write the simplest code that makes the rule true for every input, not only for the
test's. Add your own tests in new files when they help. Fix causes: no special case for a test's values, no swallowed
error, no skipped check.

If the spec names a **Your part**, the user writes that piece:

1. Build everything around it first. Leave the function with its signature, a docstring that says what goes in and out,
   and `raise NotImplementedError`.
2. Explain the idea behind it in a few sentences, say which tests cover it and what usually goes wrong.
3. `flow.py pause "your part: <file> <function>"`, then wait.
4. When they say it's ready, run the tests and review it like a colleague's. Hint, one step at a time. Write it yourself
   only if they ask.

## 3. If the database changes

Run `sh "${CLAUDE_SKILL_DIR}/scripts/flow.sh" rehearse.py --report .dev-flow/rehearsal.md`. It tries the migration on a
throwaway Postgres and needs no approval. Never run a migration against any other address, and don't point the script at
a Lakebase branch: that holds a copy of real data. If Docker is missing, say plainly that the migration was not
rehearsed. Databricks tables are not covered: use the project's own Databricks steps.

For the user, note which statement could hold a lock for long, whether going back loses data, and whether the code
running today survives the new schema. Those are judgements that the script can't make.

## 4. Check and review

1. `flow.py check` until it says PASS.
2. `flow.py diff`, then `flow.py tree` and keep the hash.
3. Start the `dev-flow:spec-reviewer` agent with the spec's path and `.dev-flow/review.diff`. Give it nothing else: no
   summary of yours, so that it judges the code and not your account of it. Wait for its report before you change
   anything.
4. `flow.py tree` again. If the hash differs, something changed during the review: find out what before going on.
5. For each finding, write the test or run the command that would prove it. Fix it if it really fails, and keep the test.
   If it can't be made to fail, leave the code alone and list the finding as not confirmed. After a fix, start again from
   step 1. Two rounds are enough: hand what is left to the user.

## 5. Hand over

Commit. Don't push or open a pull request unless the user asks: they type `/ship`, or ask you to open it. The pull
request then says:

- what changed, and the rules with their tests
- what the user must check by hand
- the rehearsal report, if the database changed
- review findings you did not confirm, and anything left out

End with at most ten lines: whether every rule is met, what the reviewer found and what you did about it, what the user
should look at first, and what you are unsure of. Tell them the next step is `/ship`, and that on a work repo they should
tell it to show them its replies to review comments before posting, because those go out under their name. Merging is
always theirs.
