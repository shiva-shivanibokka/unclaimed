---
name: friction-log
description: Add a row to the friction log when a tool, SDK, CLI, API or documentation wastes time — a 404 on an install, an undocumented requirement, an error that names the wrong cause, access that worked yesterday and not today. Use when I say something was confusing, broken, badly documented, or took far longer than it should have, and when I want to write up a vendor's tooling problems.
---

# Friction log

`docs/friction-log.md` records anything in a vendor's tools that cost us time.
It is read by the vendor, so every row is a bug report, not a complaint.

## The shape

One row, eight columns, newest at the bottom:

`Date | Task attempted | Steps taken | Expected | Actual | Severity | Workaround | Suggestion`

## What each column has to contain

- **Date** — the day it happened, `YYYY-MM-DD`. Not the day it was written up.
- **Task attempted** — what I was trying to achieve, not what I was clicking.
  "Get access to the CLI registry", not "ran the aws command".
- **Steps taken** — enough for the vendor to reproduce it: the exact command,
  the OS, the runtime version, the account or profile. If someone can't repeat
  it from this cell, it isn't finished.
- **Expected** — what the docs led me to believe would happen, ideally quoting
  them. This is half the value of the row.
- **Actual** — the real error text, verbatim, plus what was actually going on
  underneath if we found out. The gap between Expected and Actual is the bug.
- **Severity** — exactly one of `Low`, `Medium`, `High`, `Blocker`.
  `Blocker` means there is no way through and we changed the plan.
- **Workaround** — what we actually did. Write `Pending: ...` when we hadn't
  solved it yet. An empty cell is not allowed.
- **Suggestion** — addressed to the vendor, and specific enough to act on.
  "Publish the CLI to public npm, or put the install steps in the quickstart"
  is a suggestion. "Improve the docs" is not.

## How to write a row

1. If I describe the problem in one sentence, don't guess the rest. Ask me for
   the missing columns — usually the exact command, the real error text, and
   what the docs had said.
2. Paste error messages verbatim, in backticks. Never paraphrase an error.
3. Say what the error *claimed* and what was *actually* wrong when they differ.
   A form requirement reported as "resource not found" is itself the finding.
4. Keep it factual. No blame, no sarcasm, no "obviously".
5. Append to the bottom of the table. Don't reorder or rewrite old rows.

## Not for the friction log

- Our own bugs. Those are issues in this repo.
- Something I simply hadn't read yet, where the docs do say it plainly.
- A one-off network failure with no pattern behind it.
