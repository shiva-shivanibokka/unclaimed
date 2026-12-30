---
name: run-the-evals
description: Run the evaluation tiers and read the scorecard — Tier A handwritten households, Tier B generated households, Tier C simulated conversations, and the research experiments. Use when I ask to run the evals, check the scorecard, measure accuracy, see whether a change broke anything, or check the false-qualify rate.
---

# Running the evals

Every household is compared against its **full-information answer**: what the
engine says when every question has been answered.

**The headline metric is a false "you qualify". The target is 0.** Telling
someone they qualify when they don't sends them to an office for nothing.
Everything else — programs missed, questions asked, amount error, latency —
is secondary to that number.

## Which tier answers which question

| Tier | What it tests | Needs |
|---|---|---|
| A | Handwritten CA and IL households, including every case a past review broke | engine only |
| B | Generated households: pairwise input combinations, every program's income cutoff ±$1 | engine only |
| C | A model plays the person in everyday words, through the real MCP server | all three services + Bedrock |
| E1, E2 | Question-selection policies; showing results mid-interview | engine only, free |
| E3 | Our design vs a model with the calculator as a tool vs a model alone | Bedrock, budget-capped |

## Commands

The oracle tiers and experiments run from `engine/`. Anything that talks runs
from `simulator/`. The environments are separate — running from the wrong
directory is the usual mistake.

```bash
cd engine
uv run python ../eval/run.py a b               # Tiers A and B, writes docs/scorecard.md
uv run python ../eval/experiments.py e1 e2     # writes docs/research-results.md
uv run python ../eval/tier_c.py prepare        # build the cases for Tier C and E3

cd ../simulator                                # engine + MCP server must be running
uv run python ../eval/tier_c.py run
uv run python ../eval/e3.py --model us.amazon.nova-2-lite-v1:0 --budget 15
```

## Reading the result

1. Look at false "you qualify" first. If it is not 0, stop and find out which
   household, before looking at anything else.
2. Compare against the committed `docs/scorecard.md` to see what moved.
3. `docs/scorecard.md` is **generated — never edit it by hand.**
4. Raw per-household results land in `eval/results/`, which is not committed.
   Read them to find out *why* a case failed.
5. A case that broke and then got fixed belongs in `tier_a.yaml`, so it can
   never break silently again.

## Before spending money

- Tiers A, B and experiments E1/E2 are free. Run them first and always.
- Tier C and E3 call Bedrock. Run them when the conversation itself changed —
  the prompt, the tools, the screen — not after an engine-only change.
- E3 takes `--budget`. Set it. Don't run it uncapped.

## Clearing the coverage debt

The slow coverage trace is the one check that proves no PolicyEngine input is
silently defaulting. It is marked `slow`, so `pytest -m 'not slow'` skips it,
and for a while nothing noticed that the safety net wasn't running.

One hook tracks it (`.claude/hooks/coverage-debt.sh`, on SessionStart), and the
debt is simply a hash mismatch — there is no flag anyone can forget to set:

- `.claude/coverage-verified` holds the hash of `dictionary/dictionary.yaml` as
  it was the last time the trace passed.
- If the file's hash differs, the trace is owed, and `SessionStart` says so.

So after the trace passes, record it:

```bash
cd engine && uv run pytest -m slow
sha256sum dictionary/dictionary.yaml | cut -d' ' -f1 > .claude/coverage-verified
```

Never write that file without running the trace first. Doing so is the one way
to make this whole mechanism lie.
