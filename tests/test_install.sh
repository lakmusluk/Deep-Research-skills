#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_HOME="$(mktemp -d)"
trap 'rm -rf "$TMP_HOME"' EXIT

assert_file() {
  [[ -f "$1" ]] || { echo "expected $1 to exist" >&2; exit 1; }
}

assert_grep() {  # file, pattern
  grep -qF "$2" "$1" || { echo "expected '$2' in $1" >&2; exit 1; }
}

refute_grep() {  # file, pattern
  if grep -qF "$2" "$1"; then echo "did not expect '$2' in $1" >&2; exit 1; fi
}

assert_dir() {
  [[ -d "$1" ]] || { echo "expected $1 to exist" >&2; exit 1; }
}

refute_path() {
  if [[ -e "$1" ]]; then echo "expected $1 to be gone" >&2; exit 1; fi
}

# --force is accepted anywhere in the args, and the WSL guard must not fire on a
# checkout outside /mnt - otherwise every install inside a real Linux distro is blocked.
WSL_DISTRO_NAME=Ubuntu HOME="$TMP_HOME" bash "$ROOT_DIR/scripts/install.sh" claude en
WSL_DISTRO_NAME=Ubuntu HOME="$TMP_HOME" bash "$ROOT_DIR/scripts/install.sh" --force claude en

# A skill this installer wrote once and the repo no longer has, plus one the user owns.
# The next run must delete the first and leave the second alone.
mkdir -p "$TMP_HOME/.claude/skills/research-gone" "$TMP_HOME/.claude/skills/not-ours"
echo "research-gone" >> "$TMP_HOME/.claude/skills/.deep-research-manifest"

HOME="$TMP_HOME" bash "$ROOT_DIR/scripts/install.sh" opencode en

# A config the user already tuned: their own [features] flag and their own section.
# Registering the agent must not cost them either one.
mkdir -p "$TMP_HOME/.codex"
cat > "$TMP_HOME/.codex/config.toml" <<'TOML'
[features]
multi_agent = false
my_own_flag = "keep me"

[model_providers.mine]
name = "mine"
TOML

HOME="$TMP_HOME" bash "$ROOT_DIR/scripts/install.sh" codex de
# Twice, so the config patch has to be idempotent.
HOME="$TMP_HOME" bash "$ROOT_DIR/scripts/install.sh" codex de

refute_path "$TMP_HOME/.claude/skills/research-gone"
assert_dir "$TMP_HOME/.claude/skills/not-ours"

AGENTS=(
  "$TMP_HOME/.claude/agents/web-search-agent.md"
  "$TMP_HOME/.config/opencode/agents/web-search.md"
  "$TMP_HOME/.codex/agents/web-researcher.toml"
)
for agent in "${AGENTS[@]}"; do
  assert_file "$agent"
  refute_grep "$agent" "{{BODY}}"
  refute_grep "$agent" "{{MODULES_DIR}}"
  assert_grep "$agent" "elite internet researcher"
  assert_grep "$agent" "german-tech.md"
done

assert_grep "${AGENTS[0]}" "name: web-search-agent"
assert_grep "${AGENTS[0]}" "~/.claude/agents/web-search-modules/"
assert_grep "${AGENTS[1]}" "mode: subagent"
assert_grep "${AGENTS[1]}" "~/.config/opencode/agents/web-search-modules/"
assert_grep "${AGENTS[2]}" "DONT USE ANY SKILLS."
assert_grep "${AGENTS[2]}" "~/.codex/agents/web-search-modules/"

for dir in "$TMP_HOME/.claude/agents" "$TMP_HOME/.config/opencode/agents" "$TMP_HOME/.codex/agents"; do
  assert_file "$dir/web-search-modules/german-tech.md"
done

# Claude skills install verbatim; the OpenCode run shares that directory.
assert_file "$TMP_HOME/.claude/skills/research/validate_json.py"
assert_file "$TMP_HOME/.claude/skills/research/generate_report.py"
assert_grep "$TMP_HOME/.claude/skills/research/SKILL.md" "allowed-tools:"
assert_grep "$TMP_HOME/.claude/skills/research/SKILL.md" "AskUserQuestion"

# Codex skills are the same sources with the platform differences applied.
CODEX_SKILL="$TMP_HOME/.codex/skills/research/SKILL.md"
assert_file "$CODEX_SKILL"
assert_file "$TMP_HOME/.codex/skills/research/validate_json.py"
assert_file "$TMP_HOME/.codex/skills/research/generate_report.py"
assert_grep "$TMP_HOME/.codex/skills/research-report/SKILL.md" "~/.codex/skills/research/generate_report.py"
refute_grep "$CODEX_SKILL" "allowed-tools:"
refute_grep "$CODEX_SKILL" "user-invocable:"
refute_grep "$CODEX_SKILL" "AskUserQuestion"
assert_grep "$CODEX_SKILL" "request_user_input"
assert_grep "$TMP_HOME/.codex/skills/research-deep/SKILL.md" "~/.codex/skills/research/validate_json.py"
assert_grep "$CODEX_SKILL" "Vorrecherche"   # the de set was requested

# A Windows python writes CRLF, which breaks the line-anchored checks below.
CONFIG="$TMP_HOME/config.normalized.toml"
tr -d '\r' < "$TMP_HOME/.codex/config.toml" > "$CONFIG"
assert_grep "$CONFIG" "multi_agent = true"
assert_grep "$CONFIG" "default_mode_request_user_input = true"
assert_grep "$CONFIG" 'config_file = "agents/web-researcher.toml"'
# The user's own key inside [features], and their own section, both survive the patch.
assert_grep "$CONFIG" 'my_own_flag = "keep me"'
assert_grep "$CONFIG" "[model_providers.mine]"
refute_grep "$CONFIG" "multi_agent = false"
assert_file "$TMP_HOME/.codex/config.toml.bak"
for once in '^\[features\]$' '^\[agents\.web_researcher\]$' '^suppress_unstable_features_warning'; do
  [[ "$(grep -c "$once" "$CONFIG")" == 1 ]] || { echo "expected exactly one '$once' in $CONFIG" >&2; exit 1; }
done
# Codex only honours the switch outside every section, so it has to stay on line 1.
[[ "$(head -n 1 "$CONFIG")" == "suppress_unstable_features_warning = true" ]] \
  || { echo "expected the unstable-features switch on line 1 of $CONFIG" >&2; exit 1; }

echo "install test passed"
