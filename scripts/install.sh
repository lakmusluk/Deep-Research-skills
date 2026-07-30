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

install_validator() {  # $1 = target skills dir
  # One validator for every language: only agents read its output.
  cp "$ROOT/skills/validate_json.py" "$1/research/"
}

case "$PLATFORM" in
  claude)
    mkdir -p ~/.claude/skills ~/.claude/agents
    cp -r "$SKILLS_SRC"/* ~/.claude/skills/
    install_validator ~/.claude/skills
    render_agent "$ROOT/agents/platforms/claude.md" '~/.claude/agents/web-search-modules/' \
      > ~/.claude/agents/web-search-agent.md
    install_modules ~/.claude/agents/web-search-modules
    ;;
  opencode)
    # OpenCode reads the skills from the Claude skills directory.
    mkdir -p ~/.claude/skills ~/.config/opencode/agents
    cp -r "$SKILLS_SRC"/* ~/.claude/skills/
    install_validator ~/.claude/skills
    render_agent "$ROOT/agents/platforms/opencode.md" '~/.config/opencode/agents/web-search-modules/' \
      > ~/.config/opencode/agents/web-search.md
    install_modules ~/.config/opencode/agents/web-search-modules
    ;;
  codex)
    mkdir -p ~/.codex/skills ~/.codex/agents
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
    install_validator ~/.codex/skills
    render_agent "$ROOT/agents/platforms/codex.toml" '~/.codex/agents/web-search-modules/' \
      > ~/.codex/agents/web-researcher.toml
    install_modules ~/.codex/agents/web-search-modules
    bash "$ROOT/scripts/install-codex.sh"
    ;;
  *)
    echo "usage: $0 <claude|opencode|codex> [en|de]" >&2
    exit 1
    ;;
esac

echo "Installed research-$LANG_CODE skills and the web-search agent for $PLATFORM"
