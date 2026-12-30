---
name: design
description: Turns a one-line request into an approved design and a set of failing tests, before any code is written. Reads the code first, asks its questions together, shows the design as a local page with alternatives and numbered rules, then shows each rule's test failing. The user starts it with /dev-flow:design and approves it by starting /dev-flow:build.
disable-model-invocation: true
argument-hint: <what you want, in one line>
allowed-tools: Bash(sh "${CLAUDE_SKILL_DIR}/../build/scripts/flow.sh" *)
---

# Design

The request: $ARGUMENTS

The user decides twice, and nothing else needs them: **stop 1** is the design and its rules, **stop 2** is the list of
failing tests. Write no product code in this skill.

The script is `sh "${CLAUDE_SKILL_DIR}/../build/scripts/flow.sh" flow.py <command>`, called `flow.py` below.

## 0. Is this the right size?

- **Small** (a fix or change whose result is obvious and easy to undo): say that this flow would cost more than it
  saves, and offer to do it directly with a normal `/code-review` at the end. Carry on only if they want it.
- **Too big for one pull request**: split it into steps that each leave the product working, show the list, and design
  only the first.
- No `.dev-flow.json` in the repo: ask the user to type `/dev-flow:setup` first, and stop.

If a build is already open on this branch (`flow.py status`), the user is changing its design. Go through the same two
stops for the part that changes.

## 1. Read before asking

Read the code the change touches, its tests, `CLAUDE.md`, the specs and decisions folders named in `.dev-flow.json`, and
project notes if a notes skill is available. If the design rests on how a library or service behaves, check its current
official documentation and keep the link. Note what you found out and what you only assume.

## 2. Ask together, not one by one

Put the questions that the code can't answer in one message, numbered, at most five. For each: what you recommend, why in
one sentence, and what changes with the other answer. The user should be able to reply "your picks". A second round is
fine when an answer opens a new question. Skip the round if you have no real question.

Ask about what goes wrong as well as what goes right: bad input, a repeat run, two at once, old data, who may do it.

## 3. Stop 1: the design

1. Write the spec from [assets/spec.md](assets/spec.md) to `<specs>/<YYYY-MM-DD>-<short-name>.md`.
   Each rule states one result that a run can show to be true or false. "Handles errors well" is not a rule. "A reading
   with no timestamp is rejected and logged, and the rest of the batch is saved" is.
2. Look for a real alternative, meaning one that a good engineer would pick for a reason. If there is none, say so
   instead of inventing one.
3. If `your_part` is true in `.dev-flow.json`, choose one piece for the user to write: the logic at the heart of the
   change, 10 to 40 lines, where getting it right teaches the most. Name the file and function in the spec.
4. Make the page from [assets/design.html](assets/design.html) as `.dev-flow/design.html`: your pick, the alternatives,
   one picture of how it fits together, and the numbered rules. Escape anything that goes into it. It stays on this
   machine: publish it nowhere. Open it with `python3 -m webbrowser -t "file://<full path>"` (`python` on Windows). If no
   browser opens, give the path.
5. In chat, give your pick in two sentences and what you most want them to check. Ask them to approve it or say what to
   change. **Stop and wait.**

After they approve, save the choice as a decision record from [assets/decision.md](assets/decision.md) in the decisions
folder only when all three are true: it is hard to undo, someone would later wonder why, and there was a real
alternative. Most changes don't need one.

## 4. Stop 2: tests that fail for the right reason

1. If you are on the base branch, make a branch: `git switch -c <short-name>`.
2. Write the tests, following how the repo already tests. Test what a user or caller can see, not how the code is
   written, so that a better implementation would still pass. Cover each rule's edge, not only its normal case.
3. Name each rule's tests in the spec:
   - `Tests:` fail now and will pass when the rule is true.
   - `Guards:` pass now and must keep passing.
   - `Support:` helper files or fixtures the tests use. They are locked too.
   - `By hand:` what the user will check themselves, for something no test can show. Use it rarely.
4. Run `flow.py propose <spec path>`. It runs every test and prints rule, test and result. A test must fail because the
   behaviour is missing. An import error, a typo or a missing fixture proves nothing, so if a module doesn't exist yet,
   import it inside the test. Fix and repeat until `propose` accepts the list.
5. Show the user the list as a table: rule, test in plain words, why it fails now, and anything they must check by hand.
   Say which rule is covered least well. Then end with exactly this, and stop:

   > If this is what you want, type `/clear` and then `/dev-flow:build`. That approves these tests and locks them.

If they ask for a change, change the test or the rule and run `propose` again. The lock records only what `propose` last
showed, so never edit a test after it.

Never start the build yourself.
