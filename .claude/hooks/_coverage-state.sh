# Shared by the two coverage-debt hooks. Sourced, not run.
#
# The debt IS the hash mismatch. There is no marker file to go stale:
# .claude/coverage-verified holds the hash of dictionary.yaml as it was the last
# time the slow coverage trace passed. If the file's hash differs from that, the
# trace is owed. Nothing can forget to set a flag, because there is no flag.

DICT="$CLAUDE_PROJECT_DIR/dictionary/dictionary.yaml"
VERIFIED="$CLAUDE_PROJECT_DIR/.claude/coverage-verified"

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
