# Unclaimed — working notes for Claude

A voice benefits screener for Alexa+. Someone talks to it, it asks only the
questions that could change the answer, and it hands back a plan to apply.
Three parts: a Python engine, a TypeScript MCP server, and a simulator that
stands in for an Alexa device.

## The rule that must never break

**The model talks; code decides.**

The language model phrases questions and explains results. It never chooses
what to ask, when to stop, or what anyone qualifies for. Every eligibility
decision and every number comes from PolicyEngine-US through the Question
Engine.

If a change would move a decision, a threshold, or any arithmetic into a
prompt, don't make it. Say so instead. This is the whole design, and two
alternatives were tried and rejected: a hand-written decision tree (needs
rewriting per state and per rule change) and letting the model pick questions
(not repeatable, not testable, and the model can't see which answer would
change a result).

## Nothing is silently assumed

PolicyEngine reads anything missing as a default — 0, no, citizen, the first
county in the state. We never let a default stand in for an answer.

- Every answer is known, unknown, or declined. Unknown and declined fields are
  not sent to the engine.
- A result that an unanswered question could still change says "if ...", never
  "you qualify".
- Structural inputs (tax units, household head, FIPS codes) are derived from
  the stated relationships, never left to the engine's age-based guesses.
- `engine/tests/test_coverage.py` fails if an input the programs read isn't
  classified. It is marked `slow` (about 13 minutes) so the usual
  `pytest -m 'not slow'` skips it — run `uv run pytest -m slow` before you
  trust it. Don't silence it; classify the input.

## Nothing is stored

No database, no sign-in. The household draft rides inside each tool call and
the device holds it for the open conversation. Never add storage. Never ask for
a name, a Social Security number, or anything the tools don't ask for.

## Where things live, and what owns what

| Folder | What's there |
|---|---|
| `engine/` | PolicyEngine wrapper, the Question Engine, the interview, ZIP → county |
| `dictionary/dictionary.yaml` | Every question we can ask. The single source |
| `plans/` | Plan cards per program and state, cited and dated |
| `mcp-server/` | TypeScript MCP server (five tools) and the Echo Show screen |
| `simulator/` | The Alexa stand-in: web page plus Nova 2 Sonic on Bedrock |
| `eval/` | Tiers A, B, C and the research experiments |

Facts owned by someone else (rules, amounts, engine defaults, ZIP data) are
read from their owner, never copied. Our own decisions are defined once: the
MCP server and simulator read `/programs`, `/dictionary` and `/plans/<state>` from
the engine at startup. The MCP server holds no program knowledge — if you find
yourself hardcoding a question, a threshold or a program name in it, that's the
bug.

Test expectations are the one exception: official figures are typed in with a
citation, because a test that reads its answer from the engine can't catch the
engine being wrong.

Plan cards carry the agency's process only. The loader rejects a card with a
dollar amount or a percentage in it, and a card past its re-verification date
fails the tests.

## Running it

Linux or macOS. On Windows use WSL2 — PolicyEngine-US has paths longer than
Windows allows. Needs uv and Node 24+.

```bash
cd engine && uv sync && uv run uvicorn unclaimed_engine.app:app --port 8000
cd mcp-server && npm ci && npm run build && ENGINE_URL=http://localhost:8000 npm start
cd simulator && uv sync && AWS_REGION=us-east-1 MCP_URL=http://localhost:8080/mcp uv run uvicorn simulator.app:app --port 8090
```

Tests:

```bash
cd engine && uv run pytest -m 'not slow'
cd mcp-server && npm test
cd simulator && uv run pytest
cd mcp-server && npm run smoke    # a whole screening, no Bedrock needed
```

`policyengine-us` is pinned at 2.18.2. An upgrade changes behaviour the design
depends on, so `engine/tests/test_engine_behavior.py` pins that behaviour and
will fail loudly. Read that file before touching the pin.

The licence is AGPL-3.0, because PolicyEngine-US is.

## How we work on this

- Split the task into components and write the list down before starting.
- Build one component. Don't start the next one until the last is done.
- **Review each component adversarially before moving on.** Read it as someone
  trying to break it, not as the person who just wrote it. Say what's wrong
  plainly. Measure rather than reason where you can — in this repo, the eval
  and the telemetry have both caught things reading the code could not.
- When a rule gets broken twice, it belongs in this file.
- When a procedure gets repeated twice, it becomes a skill in `.claude/skills/`.
- **Say which claims you ran and which you only read.** Most of this suite
  cannot run on a Windows checkout (PolicyEngine's long paths), and
  `eval/e3.py` and `eval/tier_c.py` spend real money, so plenty here is read
  rather than run. Both look the same in a sentence and only one is evidence.

## When the context is about to be compacted

`.claude/hooks/survive-compaction.py` runs on both triggers, automatic and
manual. PreCompact's stdout is not context -- it becomes the instructions for
the summary -- so the hook has one lever and spends it on the ran/read/could-not-
check distinction above, plus any finding not yet written to a file.

It deliberately does **not** restate the rules: this file is re-read from disk
after a compaction, so re-injecting it would only create a second copy to drift
from the first. The two debts need no help either -- the coverage hash and the
review fingerprint are recomputed by their own hooks, so a summary cannot lose
them. It never blocks: a blocked automatic compaction does not postpone
anything, it fails the request.

## Git

Commit straight to `main`. No feature branches. Don't push and don't open a
pull request unless I ask.
