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

# Claude Code sets CLAUDE_PROJECT_DIR, so the env var is the normal path and
# the fallback is for a person running this hook by hand to check it. That
# fallback was ".", the WORKING directory -- so run from anywhere but the repo
# root the guard found no dictionary and, with the handler below, exited 0.
# A guard that reports clean when it never read the file is worse than one that
# fails, because the clean result is the one a reader believes.
root = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", ".."
)
path = os.path.join(root, "dictionary", "dictionary.yaml")

try:
    with open(path, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
except FileNotFoundError:
    # Not "nothing to check": this hook only runs on an edit to the dictionary,
    # so the file it was told about is one it could not read. Say so rather
    # than reporting clean.
    print(
        f"dictionary-guard could not read the dictionary it was asked to check.\n"
        f"  looked in: {os.path.abspath(path)}\n"
        f"The dictionary's own rules are therefore UNCHECKED on this edit -- "
        f"this is not a clean result. Run engine/tests/test_dictionary.py, which "
        f"is the full version of these checks.",
        file=sys.stderr,
    )
    sys.exit(2)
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
    if what_if is None:
        # The engine indexes what_if[0] and [1] unconditionally
        # (interview._single), so an absent one is an IndexError at run time,
        # not a permitted omission. The guard used to accept it and only a
        # wrong-length one was reported.
        findings.append(f"{qid}: no what_if -- the engine indexes both ends of it")
    elif len(what_if) != 2:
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


def _numbers_in(label, text):
    """The same rule, for phrasing that does not live under `questions`."""
    if not isinstance(text, str):
        return
    stripped = text
    for name in ALLOWED:
        stripped = stripped.replace(name, "")
    if re.search(r"\d", stripped):
        findings.append(
            f"{label}: a number in phrasing said to a person -- a rule or "
            f"threshold belongs in PolicyEngine: {text!r}"
        )


# `questions` is not the only place the person is spoken to, and the guard used
# to read nothing else -- so a stale threshold in a group's ask, in the ZIP or
# county phrasing, or in an assumption STATED ON THE RESULTS SCREEN passed the
# fast check and waited for the full suite. These are the remaining surfaces
# engine/tests/test_dictionary.py::test_phrasing_states_no_program_rules
# covers, which this hook's header claims to be the cheap half of.
for key, entry in (doc.get("structure") or {}).items():
    if isinstance(entry, dict):
        _numbers_in(f"structure.{key}.definition", entry.get("definition"))
        _numbers_in(f"structure.{key}.ask", entry.get("ask"))

for key, entry in (doc.get("groups") or {}).items():
    if isinstance(entry, dict):
        _numbers_in(f"groups.{key}.ask", entry.get("ask"))

for i, entry in enumerate(doc.get("assumed") or []):
    if isinstance(entry, dict):
        _numbers_in(f"assumed[{i}].statement", entry.get("statement"))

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
