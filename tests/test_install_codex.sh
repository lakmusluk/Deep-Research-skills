#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_HOME="$(mktemp -d)"
trap 'rm -rf "$TMP_HOME"' EXIT

assert_contains() {
  local path="$1"
  local expected="$2"
  if ! grep -qF "$expected" "$path"; then
    echo "expected '$expected' in $path" >&2
    exit 1
  fi
}

HOME="$TMP_HOME" bash "$ROOT_DIR/scripts/install-codex.sh"
HOME="$TMP_HOME" bash "$ROOT_DIR/scripts/install-codex.sh"

if [[ ! -f "$TMP_HOME/.codex/config.toml" ]]; then
  echo "expected config.toml to exist" >&2
  exit 1
fi

# A Windows python writes CRLF, which breaks the line-anchored checks below.
CONFIG="$TMP_HOME/config.normalized.toml"
tr -d '\r' < "$TMP_HOME/.codex/config.toml" > "$CONFIG"

if [[ -d "$TMP_HOME/.codex/skills" ]]; then
  echo "did not expect skills directory to be created" >&2
  exit 1
fi

if [[ -d "$TMP_HOME/.codex/agents" ]]; then
  echo "did not expect agents directory to be created" >&2
  exit 1
fi

assert_contains "$CONFIG" "multi_agent = true"
assert_contains "$CONFIG" "default_mode_request_user_input = true"
assert_contains "$CONFIG" "suppress_unstable_features_warning = true"
assert_contains "$CONFIG" "[agents.web_researcher]"
assert_contains "$CONFIG" 'config_file = "agents/web-researcher.toml"'

if [[ "$(grep -c '^\[features\]$' "$CONFIG")" != "1" ]]; then
  echo "expected exactly one [features] section" >&2
  exit 1
fi

if [[ "$(grep -c '^\[agents\.web_researcher\]$' "$CONFIG")" != "1" ]]; then
  echo "expected exactly one [agents.web_researcher] section" >&2
  exit 1
fi

if awk '
  /^\[features\]$/ { in_features=1; next }
  /^\[/ { in_features=0 }
  in_features && /suppress_unstable_features_warning/
' "$CONFIG" | grep -q .; then
  echo "did not expect suppress_unstable_features_warning inside [features]" >&2
  exit 1
fi

echo "install-codex test passed"
