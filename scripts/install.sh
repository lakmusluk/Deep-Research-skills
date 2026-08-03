#!/usr/bin/env bash

# Install the research skills and the web-search agent for one platform.
#   scripts/install.sh <claude|opencode|codex> [en|de] [--force]
#
# The Codex skill set and the three agent flavors are rendered here rather than
# kept as copies in the repo, so there is one source per skill and one agent body.

set -euo pipefail

FORCE=0
POSITIONAL=()
while (($#)); do
  if [[ $1 == --force ]]; then FORCE=1; else POSITIONAL+=("$1"); fi
  shift
done

PLATFORM="${POSITIONAL[0]:-}"
LANG_CODE="${POSITIONAL[1]:-en}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_SRC="$ROOT/skills/research-$LANG_CODE"

if [[ ! -d "$SKILLS_SRC" ]]; then
  echo "unknown language '$LANG_CODE' (expected en or de)" >&2
  exit 1
fi

# WSL bash on a Windows checkout is nearly always an accident: in PowerShell `bash`
# resolves to the WSL launcher in System32, so the skills land in the distro's home
# where a Windows Claude Code never looks - and the install reports success. Running
# inside WSL is correct when Claude Code runs there too, hence --force rather than a
# flat refusal.
# ponytail: the negative direction is tested; faking a /mnt checkout to test the
# positive one costs more than the six lines it would cover.
if [[ -n ${WSL_DISTRO_NAME:-} && $ROOT == /mnt/* && $FORCE == 0 ]]; then
  cat >&2 <<MSG
Refusing to install: this is WSL bash ($WSL_DISTRO_NAME) on a Windows checkout.
  repository:          $ROOT
  would install into:  $HOME/.claude  (inside $WSL_DISTRO_NAME)
Claude Code for Windows reads %USERPROFILE%\.claude and will not see that. Run the
installer from a Git Bash prompt instead - in PowerShell, 'bash' is the WSL launcher.
If Claude Code runs inside $WSL_DISTRO_NAME, this path is correct: re-run with --force.
MSG
  exit 1
fi

# The SKILL.md files tell the agent to run `python`, so prefer that name and fall back to
# python3 where it is the only one. Whichever wins is the interpreter this script patches
# the skills to use and then verifies - one interpreter, not two that can drift apart.
for candidate in python python3; do
  if command -v "$candidate" >/dev/null 2>&1 \
     && "$candidate" -c 'import sys; sys.exit(sys.version_info[0] < 3)' 2>/dev/null; then
    PY="$candidate"
    break
  fi
done
if [[ -z ${PY:-} ]]; then
  echo "no python 3 found on PATH (looked for 'python' and 'python3')" >&2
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

retarget_python() {  # $1 = target skills dir
  # Point the `python ~/...` calls in the installed skills at the interpreter resolved
  # above, so the agents run the one this script verified rather than a name that may
  # not exist on this machine.
  if [[ $PY != python ]]; then
    find "$1" -name SKILL.md -exec sed -i "s#python ~/#$PY ~/#g" {} +
  fi
}

verify_install() {  # $1 = target skills dir
  # generate_report.py imports the validator, which imports yaml, so one run proves all
  # three: both scripts landed, they sit next to each other, and pyyaml is installed for
  # the interpreter the agents will use. Otherwise a missing dependency first surfaces
  # inside a background research agent, mid-batch, as a failure it cannot fix.
  if ! "$PY" "$1/research/generate_report.py" --help >/dev/null 2>&1; then
    echo "install incomplete: '$PY' cannot run $1/research/generate_report.py" >&2
    echo "missing dependency? $PY -m pip install pyyaml" >&2
    exit 1
  fi
}

case "$PLATFORM" in
  claude)
    mkdir -p ~/.claude/skills ~/.claude/agents
    prune_previous ~/.claude/skills
    cp -r "$SKILLS_SRC"/* ~/.claude/skills/
    install_scripts ~/.claude/skills
    write_manifest ~/.claude/skills
    retarget_python ~/.claude/skills
    verify_install ~/.claude/skills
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
    retarget_python ~/.claude/skills
    verify_install ~/.claude/skills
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
    retarget_python ~/.codex/skills
    verify_install ~/.codex/skills
    render_agent "$ROOT/agents/platforms/codex.toml" '~/.codex/agents/web-search-modules/' \
      > ~/.codex/agents/web-researcher.toml
    install_modules ~/.codex/agents/web-search-modules
    # Codex finds the agent through config.toml, so register it there. Setting the keys
    # in place keeps a re-run idempotent without touching the user's own settings.
    config=~/.codex/config.toml
    "$PY" - "$config" <<'PYEOF'
import re
import shutil
import sys
from pathlib import Path

config_path = Path(sys.argv[1])
text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
if text:
    # This is the user's config, not ours. Leave a copy before rewriting it.
    shutil.copyfile(config_path, config_path.with_suffix(".toml.bak"))

sections = {
    "features": {
        "multi_agent": "true",
        "default_mode_request_user_input": "true",
    },
    "agents.web_researcher": {
        "description": '"Use this agent when you need to research information on the internet, particularly for debugging issues, finding solutions to technical problems, or gathering comprehensive information from multiple sources. This agent excels at finding relevant discussions. Use when you need creative search strategies, thorough investigation, or compilation of findings from multiple sources."',
        "config_file": '"agents/web-researcher.toml"',
    },
}


def set_keys(body, keys):
    """Set each key in one section body, leaving every other line of that section alone.

    Replacing the whole block was silently deleting settings: a [features] section
    holding the user's own flags came back with only the two keys this installer sets.
    """
    lines = body.strip("\n").splitlines()
    for key, value in keys.items():
        assignment = re.compile(rf"^\s*{re.escape(key)}\s*=")
        for i, line in enumerate(lines):
            if assignment.match(line):
                lines[i] = f"{key} = {value}"
                break
        else:
            lines.append(f"{key} = {value}")
    return "\n".join(lines) + "\n"


for section, keys in sections.items():
    header = f"[{section}]"
    match = re.search(rf"(?ms)^{re.escape(header)}\n(.*?)(?=^\[|\Z)", text)
    body = set_keys(match.group(1) if match else "", keys)
    if match:
        text = text[: match.start()] + header + "\n" + body + text[match.end() :]
    else:
        text = text.rstrip() + ("\n\n" if text.strip() else "") + header + "\n" + body

# Codex only honours this switch outside every section, so it goes back on line 1.
text = re.sub(r"(?m)^suppress_unstable_features_warning\s*=.*\n?", "", text).strip()
text = 'suppress_unstable_features_warning = true\n\n' + text

# One blank line before every section header, however the edits above left it.
# ponytail: a '[' opening a multi-line array value would match too - codex config.toml
# has none. Parse the TOML if one ever shows up.
text = re.sub(r"(?m)^\[", "\n[", text)
text = re.sub(r"\n{3,}", "\n\n", text)

config_path.write_text(text.strip() + "\n", encoding="utf-8")
PYEOF
    echo "Updated Codex config at $config"
    ;;
  *)
    echo "usage: $0 <claude|opencode|codex> [en|de] [--force]" >&2
    exit 1
    ;;
esac

echo "Installed research-$LANG_CODE skills and the web-search agent for $PLATFORM"
