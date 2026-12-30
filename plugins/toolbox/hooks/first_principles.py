"""SessionStart hook: remind Claude that the first-principles skill exists. What it prints becomes session context."""
print(
    "Before you design, build, automate, optimize or fix anything substantial, load the toolbox:first-principles skill "
    "and follow it. Skip it for small clear edits, lookups, explanations, live outages and work whose design is already "
    "agreed."
)
