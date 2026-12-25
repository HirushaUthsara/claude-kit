# <What will be true when this is done>

**Why:** <the problem, and who has it. One or two sentences>

**The design:** <how it works, in a short paragraph. Name the files, tables and endpoints it touches>

**Instead of:** <the alternative, and why not. Or "no real alternative">

**Not included:** <what a reader might expect here but won't get>

**Your part:** <file and function the user writes, or "none">

**Database:** <what changes in the schema, or "no change">

## Rules

### R1. <One result, stated so that a run can show it true or false>
Tests: `tests/test_example.py::test_name`

### R2. <Something that works today and must keep working>
Guards: `tests/test_example.py::test_other_name`
Support: `tests/factories.py`

## Assumptions

- <What you could not check, and what would change if it is wrong>
