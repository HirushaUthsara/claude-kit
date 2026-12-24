# Security

## Reporting a problem

Please report it privately: open the
[private report form](https://github.com/HirushaUthsara/claude-kit/security/advisories/new), or go to this repo's
**Security and quality** tab and choose **Report a vulnerability**. It goes to the maintainer without being made public,
so don't open an issue or pull request for it.

Say which file is affected, how to reproduce it and what someone could do with it. Replace real secrets, names and IDs
with placeholders.

Fixes go to `main`, and only the latest commit is supported. Update with `/plugin marketplace update claude-kit`, or
`npx skills@latest update` in other agents.

## What counts

This kit runs hooks and scripts on your machine and tells agents how to work on real systems. Examples of what to report
privately:

- a hook or script that can be made to run a command, or read or write a file, that it shouldn't
- a secret that ends up in the audit log, the vault or the agent's output because of this kit
- a skill whose instructions could lead an agent to leak data or skip an approval

## What the security guard is not

The guard hook in `infra-ops` catches accidents. It matches patterns, lets the action through if the guard itself fails,
and is not a sandbox or a replacement for access control. A command that it doesn't recognise is a normal
[bug report](https://github.com/HirushaUthsara/claude-kit/issues/new?template=bug.yml), ideally with the missing test
case.
