# Where this comes from

The method is a synthesis, written in its own words. Links were read in December 2026, some through a summarising tool
or as a stored copy.

## The steps

- **Elon Musk's five steps:** make the requirements less dumb, delete, simplify, speed up, automate, in that order.
  He gives them in [Lex Fridman's podcast 438](https://lexfridman.com/elon-musk-and-neuralink-team-transcript)
  (from 00:44) and in a [2021 factory tour](https://cleantechnica.com/2021/08/16/elon-musk-reveals-his-5-step-engineering-protocol/),
  where he says he went through them backwards on the Model 3. He later called
  [excessive automation at Tesla](https://www.space.com/40367-elon-musk-humans-underrated.html) his mistake.
- **Ponytail** by Dietrich Gebert ([MIT](https://github.com/DietrichGebert/ponytail)) inspired the shape: one short core
  skill, options tried in a fixed order, a list of things never to cut, and a hook that makes it present in every session.
  No text is copied. Ponytail decides how to write code; this skill decides what should exist, in code or out of it.

## What was changed, and why

- **The 10% rule is left out.** Musk says that if you don't put back at least 10% of what you delete, you aren't deleting
  enough. That is one person's rule of thumb, and a target for mistakes is a poor fit for work that can't be undone.
- **"Before anything is removed" is added,** because deleting has failed in public at Musk's own companies:
  - SpaceX flew its second Falcon 1 without baffles against sloshing fuel, because simulations said the control system
    would cope. Sloshing ended the flight early, and
    [baffles were the planned fix](https://spaceflightnow.com/falcon/f2/070328musk.html).
  - Starship's first launch, from a pad with no flame trench,
    [blew a crater under it](https://www.space.com/spacex-starship-damage-starbase-launch-pad). Musk had written in 2020
    that leaving the diverter out "could turn out to be a mistake".
  - Twitter closed a data centre after Musk was told its data centres could cover for each other. He
    [later called it a mistake](https://www.cnbc.com/2023/09/11/elon-musk-moved-twitter-servers-himself-in-the-night-new-biography-details-his-maniacal-sense-of-urgency.html):
    other systems still pointed at it.

## Evidence

- **People overlook removing things.** In eight experiments, people missed solutions that take something away, more so
  without a prompt to look for them ([Nature, 2021, abstract](https://ui.adsabs.harvard.edu/abs/2021Natur.592..258A)).
  This supports asking the question. It doesn't test the five steps.
- **No controlled test of the five steps was found.** The case for them is one person's results, which others can't
  repeat and which came with many other causes.
- **Against starting from scratch:** the usual way is cheap and mostly right, conventions can hold knowledge you can't
  see, and we mostly hear from those it worked for
  ([an argument, not a study](https://eduardordzl.substack.com/p/first-principles-works-rarely)). That is why the skill
  opens by keeping the usual way when it works.

## Tests of this skill

Small and in-house, with Claude Opus 5.6 only. The cases were written by the same assistant that wrote the skill.

- **Answers:** on nine requests, most with a questionable premise, plain Claude and Claude with the skill reached the
  same main conclusion every time. Two blind reviewers read one set of answers from each: one preferred the skill in 5
  of 9, the other in 7 of 9, and both called every gap small or trivial. With one reviewer, an earlier draft had lost
  6 to 1, with 2 ties.
- **Builds:** asked to build something nobody could use any more, Claude with Ponytail alone behaved the same as with this
  skill added.
- **Starting by itself:** shown a list of skills and 24 messages, a fresh Claude chose this skill for all 11 larger
  problems and none of the small ones. One learning project went to the tutoring skill instead. This was a paper test,
  not a live session.
- **Why there is a hook:** in [one tester's 104 prompts](https://towardsdatascience.com/a-session-start-hook-raised-claude-code-skill-firing-from-15-to-62/),
  skills whose words weren't in the request started 15% of the time from their description, and 62% with a session-start
  hook.
