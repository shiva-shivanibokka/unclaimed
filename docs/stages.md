# Build stages

Submitted on **Oct 22, 2026**, ahead of the Oct 23 noon PDT deadline. Judged Nov 9–20; the twelve winners
were announced on Dec 3 and Unclaimed was not among them. The hosted demo was taken down on Nov 22, once
judging had closed; `infra/deploy.sh` brings it back.

Stages overlap on purpose. The riskiest unknowns are answered first. Each stage has a "done when" check; we don't move on until it passes.

| # | Stage | Dates | Done when |
|---|---|---|---|
| 0 | Setup and de-risk | Sep 30 – Oct 2 | Our web simulator (Strands + Bedrock brain) calls the hello MCP tool by voice; latency measured |
| 1 | Engine service | Oct 1 – Oct 4 | 10 sample households return correct results, with latency measured |
| 2 | Dictionary and coverage | Oct 3 – Oct 8 | The coverage test passes: every input sorted into ask / derive / assume / out-of-scope |
| 3 | Question Engine + eval tiers A and B | Oct 6 – Oct 11 | The first scorecard exists; false "you qualify" = 0 on tier B |
| 4 | MCP server + Alexa+ simulator | Oct 9 – Oct 15 | A full screening works end to end by voice in the Unclaimed Alexa+ simulator (web app) against the deployed MCP server |
| 5 | Action plans + screen (MCP App) | Oct 12 – Oct 18 | Every result links to a verified plan card that renders in the simulator's Echo Show frame |
| 6 | Harden and polish | Oct 17 – Oct 21 | The scorecard is stable; a fresh clone runs from the README; friction log written |
| 7 | Demo and submit | Oct 20 – Oct 23 | Submitted on Devpost (Alexa+ track + AWS Builder mini-challenge) |

## Stage 0: Setup and de-risk (Sep 30 – Oct 2)
> **Change (Sep 30):** the hackathon FAQ says Alexa+ developer tools (MCP Toolkit, `alexa-ai` CLI, Web Simulator) are partner-only. We build a self-hosted MCP server + our own web simulator. Hosting is optional; a locally runnable public repo + demo video is enough.
- [x] Join the hackathon on Devpost
- [x] Amazon Developer account
- [x] AWS account (Paid plan) · [x] $25 budget alert (`unclaimed-monthly-25`, emails the owner at 50/80/100% actual + 100% forecast) · [x] Bedrock model access in us-east-1 (Sep 30: working with `us.anthropic.claude-haiku-4-5-20251001-v1:0`, `us.anthropic.claude-sonnet-4-6`, `us.anthropic.claude-sonnet-4-5-20250929-v1:0`; Sonnet 5 / 5.5 say "not available for this account" on the new account) · [x] hackathon credits ($150 from AWS, in the account's $270)
- [x] WSL2 Ubuntu 26.04 with Node 24 (nvm) and AWS CLI v2
- [x] Publish the repo to GitHub: https://github.com/shiva-shivanibokka/unclaimed (public, AGPL-3.0, topics set)
- [x] Hello MCP server (TypeScript, Streamable HTTP, stateless, JSON responses). Verified it negotiates protocol `2025-11-25`; local smoke test: warm calls 2–7 ms
- [x] Hello web simulator (built in Stage 4): Echo Show–style frame, push-to-talk (browser STT/TTS), MCP client with a Strands + Bedrock brain
- [x] Host the simulator + MCP server publicly (free, no login, rate-limited; Stage 4, `infra/`). Judges can't be expected to bring their own Bedrock access to run it locally
- [x] Measure per-turn latency (our MCP server + simulator brain; the real Alexa+ round trip isn't measurable without access); record it (Stage 4 below)
- [x] Log every friction point in `docs/friction-log.md` (5 entries so far)

Decisions and answers (Sep 30):
- **No sign-in / OAuth.** Alexa+ docs: "Account linking is optional"; only needed "if your tools genuinely require user identity". We store nothing about the person, and judges must be able to test without logging in.
- **500 ms:** Alexa+ docs only say the server "must meet a round-trip query response latency of less than 500 ms" (no word on enforcement). We treat it as a per-call budget for our MCP server and measure it; the `hello` tool's `delay_ms` knob stays for testing if access ever opens.
- **No real-Echo bridge.** We have no Amazon device, and the classic-skill bridge is voice-only; the simulator shows more.
- Add-on tooling: our AWS account is denied by Amazon's role (allowlist-only), and the hackathon FAQ says participants won't get it. Not on any path.

## Stage 1: Engine service (Oct 1 – Oct 4)
- [x] FastAPI service wrapping PolicyEngine-US (version pinned in `engine/uv.lock`); warm on startup. Runs in WSL/Linux (Windows path-length limit)
- [x] Household schema (people, ages, relationships, income, hours worked, pregnancy, disability, immigration, rent, child care, state, county); unknown fields are reported as `assumptions`
- [x] Program list for CA + IL: SNAP/CalFresh, WIC, school meals, Lifeline, SSI, EITC, CTC, ACA credit, Medicaid/Medi-Cal, CHIP, CalWORKs, CalEITC, YCTC, CARE, FERA, CA child care, IL TANF, IL EITC, IL CTC, IL LIHEAP, IL CCAP. CA LIHEAP isn't modeled by the engine → plan card only
- [x] Correctness vs. official figures (32 tests total with API, ZIP, explain and consistency checks) (USDA SNAP FY2026 max allotments + benefit formula, IRS 2026 EITC maxima, CTC incl. refundable phase-in, IL EITC = 20% of federal, Medicaid expansion, children's coverage, WIC, the H.R.1 SNAP work rule, API validation)
- [x] Latency measured: numbers in `engine/README.md`
- [x] "Why you qualify" facts: per program, the engine's own eligibility tests and figures (labels and units from PolicyEngine; the AI phrases them). Eligibility comes from the engine's flag where one fully decides it, so "qualifies, amount depends on your bill" is no longer shown as "not eligible"
- [x] ZIP → county crosswalk: HUD USPS 2026 Q2, weighted by residential addresses (`engine/data/zip_county.csv`, rebuilt by `scripts/build_zip_county.py` with `HUD_API_TOKEN`). Auto-assign when one county has ≥ 95% of residences; otherwise return candidates to ask (58 CA / 250 IL ZIPs)

Findings that change later stages:
- The SNAP work rule for adults 18–64 without dependents makes **weekly hours worked** a must-ask question (Stage 2), and results must mention the 3-month allowance the engine ignores.
- Discount amounts (Lifeline, CARE/FERA, child care) depend on bills the engine silently defaults to $0; Stage 2's coverage checker must surface them.
- A full screening already uses most of the 500 ms turn target (see `engine/README.md`), so Stage 3's what-ifs must be batched and computed ahead.

### Stage 0–1 adversarial review (Sep 30)
Independent reviewer (fresh subagent): 2 blockers, 3 majors, 9 minors, all verified and fixed; 46 engine tests pass.
- **Blocker:** tax roles were guessed by PolicyEngine from age, so an 18-year-old child became the spouse (EITC $4,427 instead of $7,082) and a 25-year-old earning child was merged into the parents' return. Now set from `relationship`; adults 19+ file their own return (stated assumption).
- **Blocker:** `is_disabled` didn't reach SSI's separate disability input (defaulted False): a disabled adult with no income showed $0 SSI. Now $994 (2026 federal rate).
- **Major:** school meals counted only the free tier. Now free + reduced.
- **Major:** `as_of` unbounded: 1990 → 500, 2099 → extrapolated benefits. Now within one year of today.
- **Major:** sync `/health` starved under load (9 s) and requests queued without limit. Now async health, bounded in-flight with 503, compute vs. wait time.
- **Minor:** MCP server accepted any `Origin` (spec violation), returned HTML on bad JSON, exposed the `delay_ms` test knob to the model. Fixed (allow-list via `MCP_ALLOWED_ORIGINS`; JSON-RPC parse error; probe behind `UNCLAIMED_LATENCY_PROBE=1`).
- **Minor:** absurd incomes → NaN (now ±$10M limits); county not checked against ZIP (now must contain it); IL households saw "CalFresh" (per-state names); default county hidden (now named, read from the engine); partly circular SNAP test (added a hand-computed IL case: $120); duplicated numbers and version pins in docs and code (one home each).
- Checked and held up: USDA/IRS figures, IL EITC/CTC, period math, ZIP data integrity (no cross-state gaps in HUD's national file), no personal data in logs, MCP 2025-11-25 transport.

## Stage 2: Dictionary and coverage (Oct 3 – Oct 8)
- [x] Trace-based coverage checker over generated CA + IL households (13 shapes incl. infants, seniors on SSI, a disabled child, students, non-citizens and a homeowner; each unanswered and fully answered); `test_coverage.py` fails on any unclassified input
- [x] Classify every read input (`dictionary/dictionary.yaml` is the live source). Evidence: `sensitivity_scan.py` (values on both sides of each default, every enum option, 156 households). Every input that changes a result is asked, derived, or covered by a statement that is true of the default
- [x] Dictionary entries for the 5 core questions (ZIP and household are structure; pay, other income (17 income types asked as one group), housing) and every follow-up, with definition, phrasing guidance, answer type and units, what-if range, applies_when, requires, cost, clarifiers
- [x] Assumptions list: each unanswered question comes back as `{question, person, value, status}`; the `assumed` groups' statements come back for the results screen
- [x] Single source: the engine's API schema is generated from `dictionary/dictionary.yaml`; `GET /dictionary` serves it to the MCP server and Question Engine; enum options come from the engine; ZIP data uses PolicyEngine's own county FIPS table (rebuilt file identical to the Census-based one)
- [x] Known / unknown / declined: `declined` answers are calculated as unknown and reported as declined

Findings:
- Hidden defaults fixed by deriving them: `state_fips` defaulted to California's code (6) for Illinois households; `is_household_head`, `own_children_in_household`, tax unit IDs and `county_fips` defaulted wrong. None changed a result in the grid today, but they're now correct by construction.
- Full-time students under 24 are now dependents (IRC 152), replacing the Stage 1 stated assumption.
- Tracing is slow per household, so the sensitivity scan batches ~300 variants of a household into one simulation (all 42 households in minutes instead of ~7 hours). Stage 3's what-ifs should use the same batching.

### Stage 2 adversarial review (Sep 30)
Independent reviewer: 1 blocker, 6 majors, 8 minors, all verified and fixed; regression tests in `engine/tests/test_answers.py`.
- **Blocker:** immigration status never reached `ssn_card_type`, which federal EITC/CTC read: an undocumented parent was shown ~$6.1k of credits they can't get. Now derived from immigration status (undocumented: no SSN; other non-citizen statuses: SSN valid for work); CalEITC (ITIN allowed) unaffected.
- **Major:** medical costs were placed on the head, so SNAP's elderly/disabled medical deduction was lost ($24 vs $90/mo). Now asked per person; household answers on per-person inputs need an explicit `on_person` placement (loader-enforced).
- **Major:** CARE/FERA denied to renters with heat in the rent who pay their own electric bill. `tenant_pays_utilities` now follows the electricity/gas bills.
- **Major:** non-citizen defaults (5 years in the US, 40 work quarters) silently granted Medicaid/SSI. Now asked (`years_in_us`, `work_quarters`).
- **Major:** "no special circumstances" statement was false for two defaults: no kitchen (cut a CA senior's state supplement) and WIC nutrition risk = yes. Kitchen now derived True and stated; WIC and SSDI-months have their own statements.
- **Major:** the sensitivity scan only tested one direction and skipped enums. Now both directions + every enum option; re-run over 156 households.
- **Major:** owners' property tax/insurance and the gas bill weren't askable. Added; part-time college students added from the re-run scan.
- **Minor:** tax unit IDs started at 0 (= "no claiming unit" to the engine), now from 1; dependent ages read from the engine's IRS parameters; entity names from the engine; `UNSPECIFIED` enum values never offered; savings is a household total; `declined` rejects empty prefixes and duplicates; CHIP take-up classified; duplicated figures removed from docs.
- Known for Stage 3: an employed adult with unknown hours gets $0 SNAP (hours default 0 fails the work rule), so hours is high-value, and "estimate now" must say SNAP depends on it.

## Stage 3: Question Engine + eval tiers A and B (Oct 6 – Oct 11)
- [x] Candidate listing (applies_when, requires; value conditions such as "rent only for renters"); core questions first; related questions asked household-wide in one breath (other income, disability)
- [x] Batched what-ifs; scoring (flips ≫ dollars ÷ cost); stop rule (no candidate flips anything and every swing < $25/mo). Generic library: `engine/question_engine/` (no benefits knowledge; its own README and tests)
- [x] Think-ahead cache for latency (`POST /next`): computes the likely next households in the background
- [x] Tier A: 32 handwritten CA + IL households (`eval/tier_a.yaml`)
- [x] Tier B: generator (pairwise coverage + every cutoff ±$1): 360 households. Pairwise needs 56 and every cutoff ±$1 needs 304; thousands of random households would add run time, not coverage
- [x] Scorecard v1: `docs/scorecard.md` (generated by `eval/run.py`; numbers live only there). Both tiers: 0 false "you qualify", 0 missed

Findings:
- Declining a question that decides eligibility (e.g. immigration status → federal EITC) now makes the program **conditional** ("if you have an SSN valid for work"), not "you qualify" (`conditional` in `/calculate` and `/next`).
- A gig worker was never asked hours (it required job wages), so SNAP's work rule failed them. Hours is now asked whenever it changes a result.
- The eval only accepts households that can exist: an answer to a question that doesn't apply (Social Security retirement at 50, work hours at 70) is an error, and the generator gives only answers allowed at that age (from the dictionary). The first Tier B run had 2 false "you qualify": one was such a household (retirement benefits at 50, never asked, correctly); the other (pair-027) didn't reproduce alone, in sequence, after the cutoff sweep, under 8 hash seeds or in a full rerun, and that run started the same minute as the last dictionary edit. The scorecard now records the commit it ran on.
- Decision time is above the 500 ms turn target (median and p95 in the scorecard). Think-ahead hides it when the answer is one of the likely ones; Stage 4 measures the real turn, and Stage 6 works on the slow cases.

### Stage 3 adversarial review (Oct 1)
Independent reviewer: 1 blocker, 6 majors, 6 minors, all verified; fixed or accepted below. The reviewer's households are now Tier A cases; regression tests in `test_interview.py`, `test_api.py`, `test_question_engine.py`.
- **Blocker:** answers above a question's high what-if were invisible. IL single at $32K paying $15K/yr child support: SNAP and Lifeline missed, never asked (the high was $6K; SNAP opens near $7K). The high is now defined as a realistic maximum and **checked**: `test_what_if_ranges.py` (slow) finds any flip between the high and twice it across the coverage grid, wherever the amount is plausible (an expense at most half of pay; savings always). It found more: savings $15K → $200K (IL elderly/disabled Medicaid, CalWORKs with a disabled member, CA's 2026 Medi-Cal asset test), medical $3K → $24K, child care $12K → $24K, child support paid → $24K, other incomes → $60K (they only matter for declined answers: they're asked up front).
- **Major:** declining "rent or own?" meant rent was never asked (SNAP missed). A declined prerequisite now counts as met ("if you rent, how much?").
- **Major:** results were compared per household only, so a spouse declining immigration status kept a flat Medicaid "yes" through the child. Programs decided per person (Medicaid, CHIP, WIC) are now compared and scored per person (`medicaid:b`), in the Question Engine, `conditional`, and the eval. Declined multiple-choice answers are tried at every option, not just two.
- **Major:** a split ZIP ran every what-if in the engine's default county. `/next` now asks the county first (with the ZIP's counties as options); the Tier A split-ZIP case was vacuous before (both sides defaulted) and now has a true county.
- **Major:** one request could hold the engine ~9 s (12 people × 401 declined). `declined` is capped at 20. Large households remain slower (12 people ≈ 2.8 s per decision); accepted, measured again in Stage 6.
- **Major:** a real request could wait behind a think-ahead guess, and the guess queue was unbounded. Guesses now run only when no real request is waiting, and only for the latest request; `/next` reports `wait_ms`. A real request can still wait for one guess already running.
- **Major:** Tier B never varied the inputs where early stops go wrong. Added: deductions above the old highs, mixed-status and disabled spouses, declined answers, pregnancy, utilities; the generator only gives answers that can exist (dictionary `applies_when`). The scorecard now shows amount error p95 and max, not just the median.
- **Found while verifying (not in the review):** Illinois LIHEAP (~$100/mo) needs the heating type and the energy bills together; tried one at a time, each changed nothing, so the interview stopped without asking. Questions asked together are now tried together (`Candidate.together` in the library), and the utility questions (heating type, energy, phone and internet bills) are one group. The remaining large amount errors in the scorecard are all households with a declined answer, where the amount is genuinely unknown and reported as an assumption.
- **Minor, fixed:** child care not asked for a disabled teen (gate now "child under 13 or disabled"); think-ahead cache keyed without the date when none is given (now keyed by today); tests and generator retyped dictionary facts (now read from it); simulator docstring wrong about defaults.
- **Minor, accepted:** many sub-$25 swings can add up (by design each unasked question moves less than $25/mo; the scorecard reports the total error); `Candidate.together` was pass-through (now used: see above).
- Held up: batching isolation (batched = unbatched for diverse households), pregnancy, working grandparent, SSDI, large savings, CA child support, API error paths, no household data in logs, the library has no domain knowledge.

## Stage 4: MCP server + Alexa+ integration (Oct 9 – Oct 15)
- [x] Tools: start_screening, answer, get_results. get_plan moves to Stage 5 (it reads the plan cards)
- [x] Answer schemas (amount + frequency + before/after taxes), validation, conversion, read-back
- [x] Sign-in: not required (account linking is optional for Alexa+; nothing is stored)
- [x] Deploy the MCP server publicly (free, no login: judges must be able to test it): ECS Express Mode, `infra/deploy.sh`
- [x] Unclaimed Alexa+ simulator (web app): browser speech in/out, Echo Show-style frame, a Strands agent on Bedrock acting as the Alexa+ orchestrator and calling our MCP server over Streamable HTTP; rate-limited so public judge access can't run up the Bedrock bill
- [x] Tier C: simulated conversations (`eval/tier_c.py`). Done as research experiment E3 (`eval/e3.py`, Oct 2): our design on 38 households on each of Amazon Nova 2 Lite and Claude Haiku 4.5, alongside two baselines, 228 conversations in all; results in `docs/research-results.md`, transcripts in `eval/transcripts/`. Haiku stayed at 10 requests/minute (the quota increase was denied), so it ran one conversation at a time

Latency (Oct 1; the real Alexa+ round trip isn't measurable without access):
- Simulator turn: ~1.5 s per model call; a turn that calls a tool is two calls, ~3.4 s, of which the MCP tool is ~15 ms when the engine's think-ahead already has the answer.
- MCP `answer`, scripted screening with no pause between answers (the worst case: think-ahead never gets a head start): median 0.8 s locally, 2.3 s on AWS (1 vCPU shared by the engine and its think-ahead). A person takes seconds to answer, which is when think-ahead runs; Stage 6 measures it with realistic pauses and sizes the task.

### Stage 4 adversarial review (Oct 1)
Independent reviewer (code, data and deploy; explicit hard-coding audit): 2 high, 7 medium, a hard-coding list, 4 low; all verified. Fixed unless marked accepted.
- **High:** results gave a flat "you qualify" for programs that hinged on a question not asked yet (an estimate before the questions run out: the engine reads a missing answer as 0/no), and could be computed in the engine's default county. Now `/next` reports, for an early stop, which programs could still change with which unasked question (`unanswered`), and `get_results` marks those programs `conditional_on` alongside declined answers; it gives no results until the essentials (location, pay) are in. After a normal stop nothing unasked can change eligibility (the stop rule), so nothing is added.
- **High:** the simulator's Bedrock bill could be run up with a fabricated history (400 KB resent every turn) and no per-turn caps. Now: history ≤ 150 KB (a long screening is about a third of that), replies capped at 4,096 tokens, at most 6 model calls per turn, and a daily budget of tokens billed at the full rate (new input, cache writes, output) in place of a daily turn count.
- **Medium:** "none of the rest" silently recorded a "no" the person never said (heat not included in the rent). The yes/no answers it fills in are now read back, and the utilities group asks about heat in the rent.
- **Medium:** two partners' take-home pay was converted one at a time, the first seeing the other's pay as $0 (joint taxes understated). Each conversion now starts from the take-home figure and runs again once the other's pay before taxes is known.
- **Medium:** answering a question after declining it made the engine reject the household. An answer now replaces the decline.
- **Medium:** the engine sidecar listened on all interfaces; in AWS it now listens on localhost only (`UVICORN_HOST`).
- **Medium:** an engine failure was reported as "busy, try again", so the model would retry something that fails every time. Failure is now 500 ("retrying won't help"), busy stays 503; unexpected errors no longer echo internal messages.
- **Medium:** deploy image tags could mislabel content (untracked files and the root `.dockerignore` didn't make a build "dirty"), and `SKIP_BUILD` didn't check the image exists (it didn't, once: an infra-only commit pointed at a tag never pushed). Both fixed.
- **Medium, accepted:** one client can keep the single-threaded engine busy for others within its 300 requests/minute. The engine's own slot limit bounds the work; acceptable for a demo, revisited in Stage 6 with load numbers.
- **Hard-coding, fixed:** state names (prompt, tool text: now from the engine's `/programs`); question ids in the MCP server (hourly pay's hours question is now declared in the dictionary as `hours_from`; ZIP/county come from the dictionary's `structure`); the unit list (now from the dictionary's `person_units`); the model id in three places and the rate limits in two (now `simulator/simulator/defaults.env`, read by the simulator, Tier C and `deploy.sh`); the region (from the AWS environment); ports repeated through `deploy.sh` (named once there); the server version (from `package.json`); the results card guessing why an amount is $0; drifting numbers in comments and READMEs.
- **Hard-coding, accepted:** each image's default port in its Dockerfile, and the `uv` version pinned in two Dockerfiles (each image is built on its own).
- **Low, fixed:** person ids containing a dot; "none of the rest" while the county is being asked; read-backs out of order when hours came after pay; the take-home test's IL exemption is now the official $2,925 (IDOR Bulletin FY 2026-15) and the tolerance $5, not $300.
- **Low, accepted:** correcting hours after giving hourly pay doesn't recompute the pay (the model re-sends both, as the tool asks).
- New tests: early-estimate conditions (engine), dictionary `hours_from` validation, dotted person ids, location answers, read-back order (MCP), and the simulator's client identity, rate limit, token budget and history checks.
- Held up: X-Forwarded-For handling on both services, the Origin check, the Bedrock permission scoped to one model, the service-linked-role setup, no circular tests.

## Stage 5: Action plans + screen (Oct 12 – Oct 18)
- [x] Plan cards per program per state: what, why you, where/how, bring, next, watch out, handoff. Cards in `plans/`, one per application (programs applied for together share one, like the EITC and Child Tax Credit on a tax return), with ways to apply defined once in `plans/channels.yaml`; checked on load (`engine/unclaimed_engine/plans.py`): no amounts or eligibility rules (those come from the calculator), https sources, a handoff link. "Why you" is the calculator's own facts (`why` in get_results). CA LIHEAP isn't calculated: a card only, offered as "also worth checking"
- [x] Every card has source URLs + a last-verified date (Oct 1: read on the agencies' own pages)
- [x] MCP App: result cards, checklist, QR code. One screen (`mcp-server/ui/screen.html`, `ui://unclaimed/screen`) for get_results and get_plan, per the MCP Apps spec (2026-01-26); the QR code is drawn on the screen from the card's handoff link (library inlined: nothing loads from outside). The simulator now hosts MCP Apps (sandboxed frame, the spec's messages) instead of drawing its own cards
- [x] get_plan tool (moved from Stage 4)

### Stage 5 adversarial review (Oct 1)
Independent reviewer (cards against the agencies' pages, engine, MCP server, screen, simulator host; explicit hard-coding audit of code and data files): 2 high, 4 medium, 5 low; all verified. Fixed unless marked accepted.
- **High:** CARE and FERA were shown as "you qualify" although they also depend on which utility serves the home, which the calculator can't check. Cards can now list `not_calculated` conditions; results carry them as `if_also`, and the screen and the agent say "if ..." for those programs.
- **High:** "why you" listed every fact the engine explains, including ones that were false (a "no" shown as a reason). The engine now returns `why`: only the yes/no tests a program passed, for the people who qualify. Tests check these are yes/no variables and that a CA parent's CalFresh reasons are the tests actually met.
- **Medium:** the CA Lifeline card left out the federal National Verifier route; added.
- **Medium:** the screen didn't say who was covered by health coverage, and dropped cards' watch-outs for conditions; both shown now.
- **Medium (hard-coding):** the same phone numbers, links and steps were typed into several cards (the federal tax credits, Medi-Cal/CHIP/Covered California, CARE/FERA, the state tax credits). Ways to apply are now defined once in `plans/channels.yaml`, and programs applied for together share one card; a test fails if a program has two cards in a state.
- **Medium:** nothing caught a card going stale, and some cards repeated eligibility rules. Cards now fail the tests after `plans.MAX_AGE_DAYS` without re-verification; rules moved to the engine or to `not_calculated`. **Accepted:** no automatic link check yet (Stage 6).
- **Low, fixed:** the simulator's MCP Apps host: CSP domains are validated, the view gets the tool's id, and a view is torn down (`ui/resource-teardown`) before it's replaced; "per" and coverage wording on tiles; the QR caption; the WIC contact source and SSI wording; an outdated YCTC line; a test that hard-coded "CalFresh" (names come from the program list); card counts in this file.
- **Low, fixed:** `get_plan` took a state the model could get wrong; it now takes the household, and a shared card is titled with only the programs asked about.
- **Low, accepted:** `also_check` offers CA LIHEAP to every CA household (it isn't calculated, so there's no verdict to filter on).
- New tests: card checks on load (fields, https, no amounts, channels, handoff, one card per program, staleness, folder and state), `why` polarity, card lookup by program (MCP); the smoke test now also fetches the plans.
- Held up: the screen loads nothing from outside, the frame is sandboxed, every card line traced to a cited agency page.

## Stage 6: Harden and polish (Oct 17 – Oct 21)
- [x] Fix the scorecard's worst cases; latency; error handling. Rerun on the Stage 5 code: no false "you qualify" and nothing missed in either tier, so there were no worst cases to fix (numbers in `docs/scorecard.md`). Latency: once the interview stops, the engine computes the results ahead (results are always asked for next), so `get_results` no longer recomputes them. Error handling held up in review (the engine's busy/failed split from Stage 4; the simulator's messages for limits, oversize history and an unreachable Alexa or screen)
- [x] Plan cards: `engine/scripts/check_plan_links.py` opens every link and separates pages that are gone, agency sites that refuse scripts (open by hand), and pages that redirect elsewhere (re-check what the card cites). First run: the CA WIC site stopped answering on `www.` (fixed); the redirected pages were re-read and the cards updated
- [x] Friction log complete (no new Amazon-tool friction in Stages 5–6); README rewritten to run from a fresh clone; architecture doc final; component READMEs and the eval README brought up to date
- [x] Latency with realistic pauses on AWS (`npm run smoke -- <url> 4`: 4 s before each answer, Oct 1): `answer` median 0.26 s, max 2.4 s (an exact amount think-ahead couldn't guess); `get_results` 0.1 s (was 3.1 s before results were computed ahead); `get_plan` 0.5 s

### Research piece (added Oct 1)
The project is also written up as a research paper (arXiv): `docs/research-plan.md` (question, experiments, threats to validity), `docs/research-results.md` (generated, and the source of the paper's tables). The paper's own draft is kept outside this repository; its transcripts are in `eval/transcripts/`. Experiments: E1 question-selection policies and E2 results shown mid-interview (oracle, free); E3 the same simulated people talking with our design, a model with the calculator as a tool, and a model alone, on Amazon Nova and Claude Haiku (Bedrock, capped at $60 in total). Spent by Oct 2, by our token count (the AWS bill is the truth): the final rows' cost is in `docs/research-results.md`; superseded rows kept in `eval/transcripts/e3v1-*.json` carry their own; about $3 more went to pilots and to rows discarded unkept (a flawed person prompt, Haiku before the zero-unit fix). About $29 in all. E4 (`eval/e4.py`) traces the baselines' errors from the E3 rows (no model calls).

### Stage 6 adversarial review (Oct 1)
Independent reviewer (engine change, research code, link checker, docs; hard-coding audit): 5 high, 6 medium, 7 low, all verified. Most were in the research code, where a flaw would have reached a paper. Fixed unless marked accepted.
- **High:** the "model alone" baseline was given Alexa's prompt saying "your tools do every eligibility decision; you only talk" and then told to decide on its own. Alexa's voice and speaking rules now live in `simulator/simulator/voice.md`, shared by every design; how to run our tools stays in `prompt.md`.
- **High:** the calculator baseline couldn't see why the engine refused its input (an HTTP error without the engine's message), while our design gets the message. It now gets the engine's message.
- **High:** E3 and Tier C counted errors only among conversations that reached results, so a design that gave up on hard households looked better. Every conversation now counts; one that never reached results counts as missing every program the household qualifies for.
- **High:** E3's cost guard undercounted (cached input subtracted twice; failed conversations cost $0; the budget restarted at $0 on every run; no reserve for conversations in flight). Fixed; the budget is now the total of every E3 run so far.
- **High:** the paper claimed the agent runs as an Alexa+ add-on (it runs in our simulator, built to Alexa+'s published MCP requirements), that the simulated person is a different model family (it now always is, in E3), and that transcripts are published (E3's now go to `eval/transcripts/`).
- **Medium:** think-ahead didn't re-check the cache after waiting, so a request could wait for a guess and then compute the same thing again; it now re-checks. Guessing results for a household with declined answers could hold the engine for seconds; those aren't guessed now. The docs' "guesses never delay a request" is corrected to "at most one guess already running".
- **Medium:** E2's rows mixed different households (each dropped out when its interview stopped); a stopped household now keeps its final results. E1 counted turns, not questions (a group asked together counts each question now), stopped the "ask everything" policy at 60 turns (now 500, with cap hits reported).
- **Medium:** the link checker passed redirects to other pages, treated a vanished domain as "open by hand", and failed on one server error. Fixed (DNS check, one retry, redirects listed).
- **Medium:** E3's results file could be lost by a crash mid-write (now replaced in one step); E3 and the E1/E2 runner both rewrite `docs/research-results.md` (don't run them at the same time: said in both).
- **Low, fixed:** the new think-ahead test left entries in the shared cache; "DONE" from the simulated person was case-sensitive; the cache-size comment; the README's warm-up claim; the demo script's unsourced opening line (now the IRS's own EITC figure).
- **Low, accepted:** non-citizen cases' oracle truth uses 1 year in the US while the person is told "anything not listed is zero" (both are under every program's 5-year bar); E3's prices are typed in from the AWS pricing page (only used to stop at the budget; the bill is the truth).
- Held up: cache keys (kind, household, date) and no mutation of cached results; E1 policies differ only in question choice; E2's "tracked" matches what `get_results` reports; no truth leaks to the agents; the calculator baseline gets the engine's real household schema; every citation key exists.
- Found while verifying: the scorecard's decision times were inflated by other work on the same machine during the run; rerun on an idle machine (Tier B's households were also found in two passes instead of trying every dollar: the same 437 households).
- Found by the E3 conversations: a ZIP split between counties broke every screening through the API (think-ahead looked up the county question in the dictionary, where it has no entry), since think-ahead arrived in Stage 3; the scorecard missed it because it calls the interview directly. Fixed, with a test through the API.
- Found while deploying: the simulator read the MCP server's tools and screens once at startup and kept them. Started mid-rollout, it kept the old screen; after a change to a tool's input it would have called the tool the old way. It now lists the tools every turn and reads the screens on every page load.

### Review of the fixes found by E3 (Oct 2)
Independent reviewer on the three changes made after the Stage 6 review (split-ZIP think-ahead, the simulated person's household in plain words, an amount of zero needing no unit): no high findings.
- **Low-medium, fixed:** the simulated person was told to decline a question by its internal id ("housing tenure") while the same prompt said "you rent unless told otherwise"; in one Nova conversation the person gave in and said they rent. Declines now use the dictionary's definition and say to keep declining if asked again. The 18 conversations of the three households that decline something were rerun with it (old rows kept in `eval/transcripts/e3v1-declines.json`).
- **Low, fixed:** `noneForTheRest` still attached a unit to its zero answers (no longer needed); the `unit` field now says it isn't needed for 0, so models learn the rule from the schema rather than from an error.
- **Low, accepted:** two children of the same age would read alike in the simulated person's prompt (no Tier A household has that); while the county is being asked, think-ahead guesses nothing (latency only).
- Checked, not a gap: money answers' bounds (`min`, `negative`) are enforced by the engine's household schema, which the MCP server passes errors on from.

### Review of E4 and the paper's results (Oct 2)
Independent reviewer on the failure analysis (`eval/e4.py`), the table generator and the paper's results sections: 1 high, 7 medium, 4 low, all verified and fixed.
- **High:** E4 counted programs "missed" by conversations that never showed results as the model leaving out what the calculator found ("overrode"). They now have their own cause ("no results"); with that, the model almost never left out a program the calculator reported, and the paper's claim that misses were "split between" the two causes is corrected.
- **Medium:** E4 now uses the last calculation the engine accepted *before* the results were shown (one Nova conversation calculated again afterwards), and counts calculator calls the engine refused (the calculator tool hands errors back as a result, so they weren't marked failed: the baselines' "0 refused" was an artifact).
- **Medium:** the paper said the tool design's errors came from asking "too little"; E4 can't tell missing facts from wrong ones, so it now says "the facts it gave the calculator".
- **Medium:** E3 now reports false "maybe" (our design moves some claims to "if ...": about a third of its conversations show one) and an exact paired McNemar test against our design, generated with the table.
- **Medium:** the paper misdescribed the two Haiku conversations of our design that never reached results. Checked against the data and the engine: after "rent or own?" was declined, the interview asked the rent ("if you rent"), as designed; the person declined again, the model never recorded it, and results stayed withheld. Now described as that, and the follow-up within a declined topic is a stated limitation.
- **Medium:** E2's tracked false "you qualify" cases (`pair-011` and `pair-028`: CTC; `pair-036`: Medicaid), diagnosed on Oct 1 as eligibility depending on two unanswered facts (an immigration status and a later answer); the paper said what-ifs vary "one question at a time", but questions asked together are varied together. Corrected.
- **Low, fixed:** "a small and a larger model" vs "two small models" (now "two model families"); E4 records the commit the calculator was re-run on; E3's budget guard now counts superseded rows too; E4 asserts every program it scores is in the calculator's output.

### Experience overhaul (Oct 5): fewer questions, hands-free, real voice, new screen
From the user's trial run: the page looked plain, the voice was robotic, the mic needed a tap every turn, and the interview asked too many questions.
- **Fewer questions:** after the core questions the interview asks at most `QUICK_QUESTIONS` (3) more, then shows results; programs an unasked answer could flip are "maybe". Asking about a maybe sets the household's `focus` and the Question Engine runs on those programs alone (new MCP tool `check_programs`); with every program in focus it is the full interview, so E1/E2 still measure the paper's policy (`eval/experiments.py: full_interview`). Chosen by the user from measured options (Tier A+B, oracle answers): median 7 questions before results (was 12), 3 maybes; 1 of 475 households gets a false "you qualify" in the first results (`pair-028`, CTC: immigration status and child care jointly, which single what-ifs can't see; a stated limitation), 0 after checking every maybe, 475/475 exact. The scorecard reports both.
- **Code decides the wording:** each result carries `status` (likely / maybe / no) and a `summary` (likely programs biggest first, maybes by name only): in live tests the model had called a "maybe" tax credit one of the biggest benefits.
- **Voice:** Amazon Polly, generative "Matthew" (the user's pick; "Danielle" long-form sounded best but took up to 8 s for a long sentence). Said sentence by sentence, made in parallel; capped at 600 characters a reply and 100,000 a day (then the browser's voice).
- **Hands-free:** one tap (browsers require it for the mic and sound), then the mic reopens after every reply and otherwise waits for "Alexa" / "Hey Alexa"; "go back" and "stop" are device commands; screen history with a back button.
- **Screen:** Echo Show-style page (2-inch side gutters on wide screens), "Likely"/"Maybe" cards, assumptions listed on the results screen.

Independent reviewer: 2 high, 5 medium, 5 low, all verified.
- **High, fixed:** questions that only change an amount were never asked (only flips were), so amounts could be off with no "if". The quick questions are the Question Engine's own choice again (flips or dollars), and focus runs the full stop rule (flips or `STOP_BELOW` a month) on the focused programs.
- **High, fixed:** E1/E2 called the interview that now stops early; the paper's stop rule was unreachable. `full_interview` (every program in focus) reproduces it exactly.
- **Medium, fixed:** checking a maybe that depends on a declined answer went nowhere: `check_programs` now returns those declined questions to offer again. Polly spend is capped (above). After the silence limit the first tap muted instead of listening. The device shrank at 1100-1500px (the gutter now grows to 2 inches gradually). Stale docs (browser speech, `STOP_BELOW`).
- **Low, fixed:** `could_change` now comes from the asked question itself; the conversation log is an `aria-live` region; reset during a turn, mute after a caught phrase, audio errors and browsers without speech recognition are handled; tests now check the asked question and count quick questions per question, not per person; `check_programs` takes program ids from the engine's list.
- **Noted:** `voice.md` (shared with the E3 baselines) changed after E3 was recorded (warmer tone, amounts as digits); the paper's E3 numbers are from the recorded run.

### Live voice (Oct 5): Amazon Nova 2 Sonic
From the user's trial of the Polly version: still a bit robotic, and slow (a turn was the text model, 2-9 s, then Polly, 1-3 s). The user chose speech to speech (Nova Sonic) over streaming the old pipeline.
- **How it works:** the page streams the microphone (16 kHz PCM from an AudioWorklet) over a WebSocket (`/api/live`) to the simulator, where a Strands BidiAgent runs Amazon Nova 2 Sonic (`amazon.nova-2-sonic-v1:0`, voice "tiffany"; the user got samples of both US voices). Alexa's voice streams back (24 kHz PCM) and plays as it arrives; the person can cut in (barge-in). Hands-free after one tap; after 40 s of quiet the conversation rests (the server closes it: it bills by the audio token), and the wake word ("Alexa", the browser's speech recognition) carries it on with the transcript and household so far.
- **The device keeps the household draft:** each tool's `household` argument is removed from what the model sees and filled in from the last result, as Alexa+ keeps a conversation's context. The model never copies the draft (the speech model would get it wrong), Nova Sonic's 8-minute reconnect (which replays text turns only) can't lose it, and the MCP server is unchanged and stateless. Screens are sent to the page as each tool call finishes; `go_back` is a device tool.
- **Removed:** Polly (`speech.py`, its IAM policy), `POST /api/turn`, browser speech-to-text and text-to-speech. The text pipeline (`agent.turn`, Haiku) stays for the research evaluations (E3, Tier C); `TEXT_PROMPT` adds the "pass the household" rule only there. The simulator's IAM now allows only `InvokeModelWithBidirectionalStream` on Nova 2 Sonic.
- **Limits** (`defaults.env`): 10 open at once, 2 per client; 30 started per client per hour; 120 minutes a day in all, 30 per client; 20 minutes per conversation; 40 s of quiet; microphone audio no faster than 1.25 × real time; one typed line a second.
- **Measured:** a screening costs about 9 cents (probe, Oct 5: ~10K input and ~5K output tokens). Tier C live (the simulated person types into the live Alexa through the WebSocket; new `eval/tier_c.py --live`): 10 households, 10 reached results; Alexa starts answering a median 2.2 s after the person's words (p95 3.8 s); about 12K input and 6K output tokens a conversation; no reply repeated. One household went wrong (`ca-sf-single-adult-gig-18k`): told about gig income while asked about pay from a job, Alexa recorded it as take-home job pay, so the income came out too high (a false "you qualify" for the ACA credit, and EITC, CalEITC and Medi-Cal missed). The same household failed the same way in three runs, despite a prompt rule naming `self_employment_income`; a known weakness of the live model, to fix in how the tools ask about income if time allows. An earlier run had one conversation loop on its results line (12 times, after a verbatim example in the prompt, since removed); Tier C now counts repeated replies.
- **Tuned from transcripts:** Nova read out clarifiers and long lists, re-asked what the person had said, listed every program in the results, and once recorded self-employment income as take-home job pay. Device rules now come first in the prompt (one or two short sentences; never confirm; results name at most two programs, with an example; plans in one sentence; call `check_programs` as soon as they say yes; never repeat a reply), and `prompt.md` says never to record an answer as a question it doesn't answer.

Independent reviewer: 1 high, 3 medium, 7 low, all verified.
- **High, fixed:** one client could hold all 10 places and spend the day's minutes (send a word every 30 s, 20 minutes each). Now 2 open and 30 minutes a day per client.
- **Medium, fixed:** audio faster than real time (billed) was accepted: paced now, and typed lines too. A muted conversation's late close could wipe out the next one on the page: each connection's handlers act only while it's the current one. `go_back`'s screen count reset after a rest: the page sends its count at start and after its own back button.
- **Low, fixed:** "limit" and "error" endings now say why; a failed or slow start (20 s) closes the model's connection and frees the place; the wake word waits 3 s after an error instead of looping; without an AudioWorklet the page sends silence so typing still works (Nova Sonic answers only while audio streams); the two prompts agree on tool errors (retry once, then say sorry); old clients drop out of the per-hour table; `$defs` stay while anything references them. The README says Chrome and Edge send wake-word audio to their speech service.
- **Tests:** the stand-in for Nova Sonic emits Strands' own event classes; new tests for the per-client limits, pacing, bad and slow starts, every ending, barge-in and the person's words (29 pass).
- **Scoring:** Tier C counts a program the person was told is a "maybe" (`status`, which also covers conditions the calculator can't check, like the utility) as not a "you qualify", matching what Alexa says.
- **Noted:** the simulated person (Haiku) sometimes invents facts (utility bills not in its household), which shows up as a CARE "false qualify" that Alexa computed correctly from what it was told.

### Reading the transcripts (Oct 8): the live voice bugs the score couldn't show

The Tier C score said one conversation in ten went wrong. Reading all ten transcripts said
why, and found more. Everything below was fixed and re-verified live.

- **The income double count (the cause of every error in `ca-sf-single-adult-gig-18k`).** Asked
  about pay from a job, the person described gig work; Alexa pressed for a "gross before
  expenses" figure (the opposite of the question's definition), then recorded the one amount
  under *both* `employment_income` and `self_employment_income`. $18,000 became $36,000, which
  moved the household out of Medi-Cal and the two earned-income credits and into an ACA credit
  it couldn't have. Fixed in the dictionary, not the prompt: job pay, self-employment and hours
  are now one `earnings` group asked in one breath, so one answer has one slot, with clarifiers
  saying gig pay belongs to the self-employment question, that what they keep after expenses is
  the answer, and that one amount is never recorded under both. Re-verified live: correct
  programs, and the interview fell from 22 turns to 9 (tokens roughly halved).
- **An invented eligibility condition.** Alexa said the ACA credit applies "if you don't have
  job-based insurance and are not a U.S. citizen, national, or legal permanent resident",
  turning an open question into a requirement, and into its negation. `prompt.md` now says
  `conditional_on` names questions still open, never a condition, and that no answer's meaning
  is hers to state.
- **A "maybe" presented as money.** She quoted "$424 a month" for a maybe and offered to help
  apply, without calling `check_programs`. Now: no amount and no plan for a maybe until it's
  settled.
- **Plans answered from memory.** A Californian was sent to HealthCare.gov, and CalFresh to the
  CDSS site instead of BenefitsCal; elsewhere the same programs were right, so those lines did
  not come from `get_plan`. Both the device rules and `get_plan`'s own description now say to
  say only the first way to apply and one thing to have ready, from what the tool just
  returned, and never to read out a phone number or web address (they were spoken as one long
  number, e.g. "18008525770").
- **Mixed-status households.** With an undocumented parent and citizen children, one person's
  immigration status was applied to everyone, dropping the federal child tax credit. `prompt.md`
  now says a per-person question is answered per person. Re-verified live: nothing missed, and
  the credit is disclosed as conditional rather than silently lost.
- **Also fixed:** re-asking and asking to confirm what was just said; markdown and numbered
  lists spoken aloud; results read out five to eight programs deep (now never a third name);
  programs that were a maybe vanishing without a word; a benefit the person already receives
  folded into another kind of income; narrating "let me calculate that" and then saying nothing;
  answering a direct question with only thanks; and amounts that changed after checking without
  a word.
- **Tests:** two engine fixtures had to change because earnings are now one group (`test_api`'s
  think-ahead guess, and `test_interview`'s "other income asked once" household, which now
  answers the core questions first). Each test's intent is unchanged. Engine 120, MCP server 11,
  simulator 29 pass. `live.py` now logs a failure's message, not just its class: the one
  model-side rejection below was unreadable without it.
- **Final run (10 households), honestly:** false "you qualify" 0 in the run right after the
  income fix. In the last run, 9 of 10 conversations finished, with one false "you qualify"
  (`ca-single-adult-no-work`: SNAP and SSI) — the simulated person invented a disability that
  isn't in its household, the same harness artifact noted above, and Alexa computed correctly
  from what she was told. One conversation ended on a Bedrock `ValidationException` just after
  `start_screening`. Ten conversations is a small, stochastic sample: the per-case fixes were
  each verified directly rather than by waiting for a run whose summary looked good.

## Prize strategy
- Primary track: Alexa+ (1st place includes the Amazon team meeting)
- Mini-challenge 1: AWS Builder. It requires Bedrock / AgentCore / Strands / Kiro / SageMaker with documented integration (plain hosting does not count). Plan: the same Strands agent on Bedrock powers both the public simulator and the Tier C test harness (plus an LLM playing the person); consider hosting the MCP server on AgentCore Runtime if latency allows.
- Mini-challenge 2: Open Source. It requires a NEW additional open-source project or a PR to a public repo. Plan: publish the Question Engine as a standalone library (generic calculator interface), and/or upstream fixes to PolicyEngine-US.
- One project can win at most 1 track prize + 1 mini-challenge prize; entering both mini-challenges doubles the chances.

## Stage 7: Demo and submit (Oct 20 – Oct 23)
- [x] Demo video, strongest moment first: [4 min 14 s](https://youtu.be/6KOZU37lJcQ). It overran the three
      minutes the rules said judges need not watch past, which was the wrong call to make knowingly.
- [x] Devpost: description, repo, video, product feedback, friction log, track + mini-challenge.
      Submission: https://devpost.com/software/unclaimed-a-benefits-screener-for-alexa
- [x] Submitted Oct 22, 2026
