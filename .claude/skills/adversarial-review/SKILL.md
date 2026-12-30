---
name: adversarial-review
description: Review a component you just finished as an opponent would, before calling it done. Use after any component lands, when the review-debt hook blocks a task, and before publishing a number or a claim. Covers what to attack first, how to prove a test can fail, and what counts as verified.
---

# Adversarial review

Two files in this repo send you here: `.claude/agents/diff-reviewer.md` and the
message `.claude/hooks/review-debt.py` prints when a review is owed. This is
the procedure they mean.

Review happens **per component**, not per session. Split a task into components,
build one, review it, then start the next. A review at the end of five
components finds the shallow problems in all five and the deep problem in none.

## The stance

You are not checking your work. You are trying to make it fail in front of
someone who would enjoy that.

The question is never "does this look right". It is **"what would I have to
believe for this to be wrong, and can I check that in one command?"** Then run
the command. A claim you reasoned your way to is a hypothesis; a claim you ran
is a finding. This file's own history is the argument for the rule — see
`.claude/hooks/_coverage-state.sh`, whose comment confidently described a
sibling hook's behaviour that had never once been checked, and was wrong.

## What to attack, worst first

1. **Numbers that reach a reader.** Every figure in `README.md`, `docs/`, or a
   generated scorecard. Where did it come from? Recompute it. If the generator
   and the committed file disagree, the committed file is the one people quote.
2. **Defaults published as measurements.** A `0`, a `False`, an empty list that
   was never assigned. A reader cannot tell a cautious default from a finding,
   and an aggregate turns it into one. When you do not know, the value is
   `null` — see `simulator/simulator/live.py`, which gets this right, and the
   sites listed in `CLAUDE.md` that did not.
3. **Metrics that cannot fire.** A column that is always zero is not an
   observation that nothing happened. Ask what input would make it non-zero;
   if there is none, it is decoration.
4. **Tests that cannot fail.** See below. This is the most expensive class,
   because a green suite is what everyone trusts.
5. **The gap between a document and its code.** Especially a sentence written
   to be said out loud. A qualifier dropped in the pitch while kept in the
   methodology is the shape to look for.
6. **The failure direction.** A guard that exits clean when it could not read
   its input is worse than one that crashes, because clean is believed.

## Proving a test can fail

A test you have not watched fail is a test you have not verified.

1. Plant the exact defect the test is named for.
2. Run it. **It must fail, and the message must name the real problem** --
   not a `KeyError` three frames away.
3. Restore, and prove the restore: `cmp -s` against a copy taken before the
   plant, and `git status --porcelain` empty afterwards.

Two rules learned the hard way:

- **Use `;` between a mutation and its restore, never `&&`.** A probe command
  in the chain that exits non-zero -- `grep -c` finding nothing counts -- aborts
  the chain before the restore and leaves the file mutated.
- **Check the probe itself before believing it.** An empty-set assertion passes
  when the thing under test returns nothing; a count of dictionary entries is
  not a count of result lines. When a probe reports exactly what you hoped,
  that is the moment to test the probe.

## What "verified" means

Say which of these you did, in the review and in any claim it supports:

- **Ran it** -- the command and its output.
- **Read it** -- control flow is unambiguous, but nothing executed. Say so.
- **Could not check** -- and say what blocked it. `engine/` cannot run on a
  Windows checkout (PolicyEngine long paths); `eval/e3.py` and
  `eval/tier_c.py` spend real money. Neither is a reason to assert.

A review that reports only confirmations is a review that went looking for
confirmations. State what you tried to break and could not -- that is the part
a reader cannot get anywhere else, and it stops the next person re-chasing it.

## Independence

When you can, have the review done by something that did not write the code and
does not know what you expect. Hand it the diff and the claims, never your
conclusion: an agent given a hypothesis hands it back confirmed. Reviewers in
this repo have been wrong in both directions -- a finding is a lead to verify
yourself, not a verdict.

## Done

A component is done when its claims are checked, its tests have been watched
failing, and the review names what it could not verify. Record it so the hook
can see it: `python .claude/hooks/record-review.py`.
