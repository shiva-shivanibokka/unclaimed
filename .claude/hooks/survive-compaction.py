#!/usr/bin/env python3
"""PreCompact: keep the one distinction this repo cannot afford to lose.

Short on purpose. PreCompact's stdout is not context -- it becomes the
instructions for the compaction summary -- so this hook has exactly one lever,
and spending it on the rules would waste it: a project-root CLAUDE.md is re-read
from disk afterwards, so re-injecting it only creates a second copy of the rules
to drift from the first.

What it preserves instead is the ran/read line. Most of this repo's test suite
CANNOT run on a Windows checkout -- PolicyEngine hits the long-path limit -- and
eval/e3.py and eval/tier_c.py spend real money, so they get read rather than
run. A session here therefore holds two kinds of statement that look identical
once a summary compresses them: "I ran this and saw it" and "I read this and it
looks right". Summaries written for brevity flatten both into "checked", and
after that nobody can tell which claims rest on evidence.

That is also the failure this repo keeps having -- docs/scorecard.md's false
"you qualify" zero, the explainer's missing qualifier, a hook comment asserting
a sibling's behaviour nobody had checked.

The debts need no help from here: the coverage hash and the review fingerprint
are recomputed by their own hooks on the next session and after the next task,
so they cannot be forgotten by a summary.

Never blocks. A blocked automatic compaction does not postpone anything -- it
fails the request -- and a manual /compact is the author deciding to move on.
"""

import json
import sys

# PreCompact stdout is capped and truncated past it. This block is well inside
# the cap; counted in bytes because Windows text mode turns every \n into \r\n.
STDOUT_CAP = 10_000

GUIDANCE = """When you write the summary, keep these separable, because this
session cannot reconstruct them afterwards:

1. For every claim about this repo's behaviour, say which it is:
   - RAN: a command was executed and its output read. Quote the command.
   - READ: the code was read and the control flow is unambiguous. Say so.
   - COULD NOT CHECK: and what blocked it (engine/ cannot run on a Windows
     checkout; eval/e3.py and eval/tier_c.py spend real money).
   Do not compress these into "verified" or "checked". The distinction is the
   whole of this session's reliability.

2. Any finding not yet written into a file, with the path it belongs in. An
   unwritten finding stops being checkable the moment this context goes.

3. Any number quoted to the person or put in a doc, and where it came from.

Drop transcript chatter, tool output already acted on, and anything restating
CLAUDE.md -- that file is re-read from disk after you finish.
"""


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        # Nothing to aim at. Say nothing rather than guess, and never block.
        return 0

    custom = (payload.get("custom_instructions") or "").strip()
    out = GUIDANCE
    if custom:
        out += f"\nThe author also asked for:\n{custom[:1500]}\n"

    sys.stdout.buffer.write(out.encode("utf-8")[:STDOUT_CAP])
    return 0


if __name__ == "__main__":
    sys.exit(main())
