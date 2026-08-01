#!/usr/bin/env bash

# Install the research skills and the web-search agent for one platform.
#   scripts/install.sh <claude|opencode|codex> [en|de]
#
# The Codex skill set and the three agent flavors are rendered here rather than
# kept as copies in the repo, so there is one source per skill and one agent body.

set -euo pipefail

PLATFORM="${1:-}"
LANG_CODE="${2:-en}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_SRC="$ROOT/skills/research-$LANG_CODE"

if [[ ! -d "$SKILLS_SRC" ]]; then
  echo "unknown language '$LANG_CODE' (expected en or de)" >&2
  exit 1
fi

render_agent() {  # $1 = platform template, $2 = modules dir as the agent should see it
  local body
  body="$(sed "s#{{MODULES_DIR}}#$2#g" "$ROOT/agents/web-search-agent.body.md")"
  awk -v body="$body" '$0 == "{{BODY}}" { print body; next } { print }' "$1"
}

install_modules() {  # $1 = target dir
  mkdir -p "$1"
  cp "$ROOT"/agents/web-search-modules/*.md "$1"
}

install_scripts() {  # $1 = target skills dir
  # One copy for every language: only agents read their output. They sit in the same
  # directory because generate_report.py imports the fields.yaml parser from the validator.
  cp "$ROOT/skills/validate_json.py" "$ROOT/skills/generate_report.py" "$1/research/"
}

MANIFEST_NAME=.deep-research-manifest

prune_previous() {  # $1 = target skills dir
  # Copying over the top never removes anything, so a skill renamed or dropped upstream
  # stays installed and triggerable forever. Delete exactly what the last run of this
  # installer wrote - nothing else in a directory that also holds the user's own skills.
  local manifest="$1/$MANIFEST_NAME" name
  [[ -f $manifest ]] || return 0
  while IFS= read -r name; do
    # A name with a slash is not something we wrote; refuse it rather than rm -rf it.
    [[ -n $name && $name != */* && $name != .* ]] || continue
    rm -rf "${1:?}/$name"
  done < "$manifest"
}

write_manifest() {  # $1 = target skills dir
  basename -a "$SKILLS_SRC"/*/ > "$1/$MANIFEST_NAME"
}

case "$PLATFORM" in
  claude)
    mkdir -p ~/.claude/skills ~/.claude/agents
    prune_previous ~/.claude/skills
    cp -r "$SKILLS_SRC"/* ~/.claude/skills/
    install_scripts ~/.claude/skills
    write_manifest ~/.claude/skills
    render_agent "$ROOT/agents/platforms/claude.md" '~/.claude/agents/web-search-modules/' \
      > ~/.claude/agents/web-search-agent.md
    install_modules ~/.claude/agents/web-search-modules
    ;;
  opencode)
    # OpenCode reads the skills from the Claude skills directory.
    mkdir -p ~/.claude/skills ~/.config/opencode/agents
    prune_previous ~/.claude/skills
    cp -r "$SKILLS_SRC"/* ~/.claude/skills/
    install_scripts ~/.claude/skills
    write_manifest ~/.claude/skills
    render_agent "$ROOT/agents/platforms/opencode.md" '~/.config/opencode/agents/web-search-modules/' \
      > ~/.config/opencode/agents/web-search.md
    install_modules ~/.config/opencode/agents/web-search-modules
    ;;
  codex)
    mkdir -p ~/.codex/skills ~/.codex/agents
    prune_previous ~/.codex/skills
    for skill in "$SKILLS_SRC"/*/; do
      name="$(basename "$skill")"
      mkdir -p ~/.codex/skills/"$name"
      # Codex has no frontmatter tool declarations, asks via request_user_input,
      # and installs the skills under ~/.codex.
      sed -e '/^user-invocable: true$/d' \
          -e '/^allowed-tools:/d' \
          -e 's/AskUserQuestion/request_user_input/g' \
          -e 's#~/\.claude/skills#~/.codex/skills#g' \
          "$skill/SKILL.md" > ~/.codex/skills/"$name"/SKILL.md
    done
    install_scripts ~/.codex/skills
    write_manifest ~/.codex/skills
    render_agent "$ROOT/agents/platforms/codex.toml" '~/.codex/agents/web-search-modules/' \
      > ~/.codex/agents/web-researcher.toml
    install_modules ~/.codex/agents/web-search-modules
    # Codex finds the agent through config.toml, so register it there. Rewriting the
    # two blocks in place keeps a re-run idempotent.
    config=~/.codex/config.toml
    python3 - "$config" <<'PY'
import re
import sys
from pathlib import Path

config_path = Path(sys.argv[1])
text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""

blocks = {
    "features": """[features]
multi_agent = true
default_mode_request_user_input = true
""",
    "agents.web_researcher": """[agents.web_researcher]
description = "Use this agent when you need to research information on the internet, particularly for debugging issues, finding solutions to technical problems, or gathering comprehensive information from multiple sources. This agent excels at finding relevant discussions. Use when you need creative search strategies, thorough investigation, or compilation of findings from multiple sources."
config_file = "agents/web-researcher.toml"
""",
}

for section, block in blocks.items():
    pattern = rf"(?ms)^\[{re.escape(section)}\]\n.*?(?=^\[|\Z)"
    if re.search(pattern, text):
        text = re.sub(pattern, block, text)
    else:
        text = text.rstrip() + ("\n\n" if text.strip() else "") + block

# Codex only honours this switch outside every section, so it goes back on line 1.
text = re.sub(r"(?m)^suppress_unstable_features_warning\s*=.*\n?", "", text).strip()
text = 'suppress_unstable_features_warning = true\n\n' + text

config_path.write_text(text.rstrip() + "\n", encoding="utf-8")
PY
    echo "Updated Codex config at $config"
    ;;
  *)
    echo "usage: $0 <claude|opencode|codex> [en|de]" >&2
    exit 1
    ;;
esac

echo "Installed research-$LANG_CODE skills and the web-search agent for $PLATFORM"
