"""Records that an adversarial review happened at the current source state.

Run after the review and its fixes are settled. Writes the fingerprint that
review-debt.py compares against, so the component can be marked done.

Only run it when a review actually happened. Running it instead of reviewing is
the single way to make this mechanism lie, and nothing can detect that.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _review_state import fingerprint, verified_path  # noqa: E402

fp = fingerprint()
if fp is None:
    print("Could not fingerprint the source: is this a git repository?", file=sys.stderr)
    sys.exit(1)

path = verified_path()
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as fh:
    fh.write(fp + "\n")
print(f"Review recorded at {fp[:12]}. The component can now be marked done.")
