---
name: first-principles
description: "Questions a problem before solving it: is it needed, what can go, then simplify, speed up and automate last. ALWAYS use before designing, building, automating, optimizing or fixing anything substantial: a new feature, app or system, a slow or costly process, a pipeline, a workflow, or a problem that keeps coming back, even if nobody says \"first principles\". Not for small clear edits, lookups, explanations, live outages, work whose design is already agreed, or choosing how to win (that is strategy)."
---

# First principles

Settle what is needed before how to do it. If the usual way is cheap and works, use it: starting from scratch pays only
when the usual way is costly, slow or failing.

Where this comes from, and where it has gone wrong: `${CLAUDE_SKILL_DIR}/references/sources.md`. Read it only when
someone asks why or challenges the method.

## The steps, in this order

1. **Question the requirement.** Say the result needed in one sentence, without naming a solution. Find who needs it and
   what breaks without it. Look in the code, data, docs and history before asking. "Best practice", "we always do" and
   "in case" are not reasons.
   - **The need is gone** (the people or the reason it was for no longer exist): stop. Show the evidence and ask before
     building any of it.
   - **It holds:** don't argue with it. Carry on. For something new, someone wanting it, or wanting to learn from it, is
     reason enough.
2. **Delete, on paper first.** Design from nothing and add back only the parts, steps and tools the result fails
   without. Physics, law, contracts and measured numbers stay; habits don't. In something that already exists, propose
   removals outside the task instead of making them.
3. **Simplify** what is left.
4. **Speed up** the slowest step only, after measuring it.
5. **Automate** last, and only a process worth keeping. Checks, backups and alerts are worth automating from the start.

If a change makes another part useless, go round again.

## Before anything is removed

- Say what it was there to prevent. If you can't, find out first. No use for months proves nothing about a backup, a
  standby or a safety check.
- Check at the source. A simulation, a diagram or a second-hand report is not a check.
- If the loss can't be undone or lands on other people, ask its owner before touching it. With their yes, switch it off
  and watch before removing it. Watching proves nothing for things that only matter in an emergency.
- Never cut security, safety, legal duties, backups, accessibility, input validation, error handling, tests or
  monitoring, or the reviews that protect them.

## The answer

If they asked for the work, do it. Never quietly drop something they asked for: say what you'd leave out and why, and
what to do if it has to stay. Give the whole answer the request needs, including what happens when a step fails, and
mention the method only where it changed something. Name the assumption you're least sure of and the cheapest way to
check it.

If Ponytail is active, settle "does it need to exist?" here, once. All its other rules still apply, and these notes go
in its closing lines.
