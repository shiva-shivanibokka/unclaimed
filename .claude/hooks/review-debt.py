"""TaskCompleted hook: a component cannot be marked done while a review is owed.

Blocks a task from closing when the tracked source has changed since the last
recorded adversarial review. The hook does no reviewing -- it only knows whether
one has happened, and refuses to let the work go quiet until it has.

The debt is a fingerprint mismatch, not a flag: .claude/review-verified holds the
state of the tracked source at the last recorded review. Nothing can forget to
set it, because there is nothing to set.

A task that changed no source -- reading, planning, answering a question -- costs
nothing here: the fingerprint is unchanged, so the task closes. That stands in for
a matcher, which this event does not take.

What this cannot do: tell whether the findings were fixed, or fixed well. A hook
enforces sequence, not judgment. That is why each finding becomes its own task.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _review_state import fingerprint, verified_path  # noqa: E402

try:
    json.load(sys.stdin)
except Exception:
    pass  # the payload is not needed; never block because it would not parse

now = fingerprint()
if now is None:
    sys.exit(0)  # no git, or it failed: never block on our own failure

path = verified_path()
if os.path.isfile(path):
    try:
        with open(path, encoding="utf-8") as fh:
            if fh.read().strip().split()[0] == now:
                sys.exit(0)  # reviewed at exactly this state
    except (OSError, IndexError):
        pass

print(json.dumps({"decision": "block", "reason": (
    "The tracked source has changed since the last recorded adversarial review, "
    "so this cannot be marked done yet.\n\n"
    "Run the diff-reviewer agent, which follows the adversarial-review skill. "
    "Then create a task for each finding, so it stays visible in the list instead "
    "of being lost in the transcript.\n\n"
    "When the review and its fixes are settled:\n\n"
    "  python .claude/hooks/record-review.py\n\n"
    "If a finding was deliberately rejected, record the review anyway and say why "
    "in the commit message. Recording without reviewing is the one thing that "
    "makes this mechanism lie."
)}))
sys.exit(0)
