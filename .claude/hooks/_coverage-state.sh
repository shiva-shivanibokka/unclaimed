# Sourced by coverage-debt.sh, not run. (It once had a sibling; only the
# SessionStart hook uses it now.)
#
# The debt IS the hash mismatch. There is no marker file to go stale:
# .claude/coverage-verified holds the hash of dictionary.yaml as it was the last
# time the slow coverage trace passed. If the file's hash differs from that, the
# trace is owed. Nothing can forget to set a flag, because there is no flag.

# Claude Code sets CLAUDE_PROJECT_DIR for hook processes, but this file runs
# under `set -u`, so an absent one killed the hook with a raw
# "unbound variable" instead of saying anything useful -- and that is what a
# reader sees if they run the hook by hand to check it. The sibling Python
# hooks derive the root from their own location and cannot fail this way, so
# do the same here and keep the env var as the override.
ROOT="${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)}"

DICT="$ROOT/dictionary/dictionary.yaml"
VERIFIED="$ROOT/.claude/coverage-verified"

dict_hash() {
  [ -f "$DICT" ] || return 1
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$DICT" | cut -d' ' -f1
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$DICT" | cut -d' ' -f1
  else
    return 1
  fi
}

# 0 = the coverage trace is owed, 1 = the dictionary is verified, 2 = can't tell
coverage_owed() {
  local now
  now=$(dict_hash) || return 2
  [ -f "$VERIFIED" ] || return 0
  [ "$now" = "$(cat "$VERIFIED")" ] && return 1 || return 0
}
