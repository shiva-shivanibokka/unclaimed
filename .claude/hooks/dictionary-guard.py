"""PostToolUse hook: the cheap half of the dictionary's rules.

Divides the work by cost. The rules checkable from the YAML alone run here, in
well under a second, on every edit. The rules that need PolicyEngine itself --
whether `engine:` names a real variable, whether the entity matches, whether
every input the programs read is classified -- stay in the test suite, because
importing PolicyEngine takes over a minute and the coverage trace takes 13.

Reads the dictionary directly; needs only pyyaml, never the engine's venv.
Exits 2 with the findings on stderr, which is how a PostToolUse hook speaks.
"""

import os
import re
import sys

import yaml

# Exactly the allowlist in engine/tests/test_dictionary.py. Numbers are allowed
# only in names and calendar facts; anything else is a program rule that can go
# stale, and those live in PolicyEngine, not in words said to a person.
ALLOWED = ("401(k)", "Section 8", "3-month", "4 quarters")

root = os.environ.get("CLAUDE_PROJECT_DIR", ".")
path = os.path.join(root, "dictionary", "dictionary.yaml")

try:
    with open(path, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
except FileNotFoundError:
    sys.exit(0)
except yaml.YAMLError as exc:
    print(f"dictionary.yaml is not valid YAML:\n{exc}", file=sys.stderr)
    sys.exit(2)

questions = doc.get("questions") or []
findings = []

seen = set()
for q in questions:
    qid = q.get("id", "<no id>")

    if qid in seen:
        findings.append(f"{qid}: duplicate question id")
    seen.add(qid)

    if not q.get("definition"):
        findings.append(f"{qid}: no definition")
    if not q.get("ask"):
        findings.append(f"{qid}: no ask phrasing")

    what_if = q.get("what_if")
    if what_if is not None and len(what_if) != 2:
        findings.append(f"{qid}: what_if needs a low and a high value, got {what_if!r}")

    cost = q.get("cost")
    if cost is not None and not (isinstance(cost, int) and 1 <= cost <= 5):
        findings.append(f"{qid}: cost must be 1-5, got {cost!r}")

    texts = [q.get("definition") or "", q.get("ask") or ""]
    texts += [c for c in (q.get("clarifiers") or []) if isinstance(c, str)]
    for text in texts:
        stripped = text
        for name in ALLOWED:
            stripped = stripped.replace(name, "")
        if re.search(r"\d", stripped):
            findings.append(
                f"{qid}: a number in phrasing said to a person -- a rule or "
                f"threshold belongs in PolicyEngine: {text!r}"
            )

if findings:
    print(
        f"dictionary.yaml has {len(findings)} problem(s). "
        "These are the checks that do not need the engine:\n",
        file=sys.stderr,
    )
    for f in findings[:15]:
        print(f"  - {f}", file=sys.stderr)
    if len(findings) > 15:
        print(f"  ... and {len(findings) - 15} more", file=sys.stderr)
    sys.exit(2)

sys.exit(0)
