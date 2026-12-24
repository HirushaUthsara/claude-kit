# Contributing to claude-kit

Bug reports, ideas and pull requests are welcome. One person maintains this repo, so small, focused changes are the
easiest to take in.

## Before you start

- **Something is broken:** open a [bug report](https://github.com/HirushaUthsara/claude-kit/issues/new?template=bug.yml).
- **A new skill, agent or hook:** open an
  [idea](https://github.com/HirushaUthsara/claude-kit/issues/new?template=idea.yml) first, so you don't build something
  that won't fit. Fixes and wording changes can go straight to a pull request.
- **A security problem:** don't open an issue. Follow [SECURITY.md](SECURITY.md).

A skill that only fits your own setup is better kept in your fork; see
[Make it yours](README.md#make-it-yours).

## Making a change

1. Fork the repo and create a branch from `main`.
2. Follow the [rules in CLAUDE.md](CLAUDE.md#rules). They are written for people and agents alike. The one that matters
   most: skills hold the method, never facts about a person, company or environment. Use placeholders such as `contoso`.
3. Run the four commands under [Before committing](CLAUDE.md#before-committing). They need only Python 3.10+. A change to
   a guard rule needs a new case in `CASES`.
4. To try it in Claude Code, run `/plugin marketplace add <path to your clone>` and install the plugin from there.
5. Open a pull request that says what changes for someone using the kit, and what you tested.

This repo is public. Read your own diff for names, paths, IDs and hostnames before you push: the privacy scan catches
common patterns, not everything.

## What happens next

GitHub Actions runs the self-tests on Windows, macOS and Linux, the privacy scan and `claude plugin validate`. `main` is
protected, so every change arrives through a pull request with passing checks, and the maintainer merges it. Every
commit on `main` reaches users as a new version, so there is no separate release step.

By contributing, you agree that your work is shared under the repo's [MIT license](LICENSE).
