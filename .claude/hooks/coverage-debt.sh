#!/usr/bin/env bash
# SessionStart hook. Says whether the slow coverage trace is owed.
#
# Owed means dictionary.yaml has changed since the trace last passed, so some
# PolicyEngine input may now be unclassified and silently defaulting. The fast
# tests do not catch that; only the trace does.
set -uo pipefail
. "$(dirname "$0")/_coverage-state.sh"

coverage_owed; owed=$?

if [ "$owed" -eq 2 ]; then
  echo "Cannot check the coverage debt: no sha256sum or shasum on PATH." >&2
  exit 2
fi

if [ "$owed" -eq 0 ]; then
  cat >&2 <<'MSG'
The slow coverage trace is owed: dictionary.yaml has changed since it last passed.
Until it runs, an input the programs read may be unclassified and silently
defaulting to 0, no, citizen, or the first county in the state.

  cd engine && uv run pytest -m slow        # about 13 minutes

When it passes, record it so this stops asking:

  sha256sum dictionary/dictionary.yaml | cut -d' ' -f1 > .claude/coverage-verified
MSG
  exit 2
fi
exit 0
