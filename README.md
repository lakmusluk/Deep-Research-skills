# Deep Research Skill for Claude Code / OpenCode / Codex

[English](README.md) | [Deutsch](README.de.md)

> If you find this project helpful, please give it a star! :star:

> Inspired by [RhinoInsight: Improving Deep Research through Control Mechanisms for Model Behavior and Context](https://arxiv.org/abs/2511.18743)

A structured research workflow skill for Claude Code, OpenCode, and Codex, supporting two-phase research: outline generation (extensible) and deep investigation. Human-in-the-loop design ensures precise control at every stage.

![Deep Research Skills Workflow](workflow.png)

## Use Cases

- **Academic Research**: Paper surveys, benchmark reviews, literature analysis
- **Technical Research**: Technology comparison, framework evaluation, tool selection
- **Market Research**: Competitor analysis, industry trends, product comparison
- **Due Diligence**: Company research, investment analysis, risk assessment

## Installation

### Prerequisites

- **Python 3 with `pyyaml`** — `pip install pyyaml`. Both shipped scripts import it. The installer runs them once at the end and stops with the exact `pip` line if the import fails, so a missing dependency surfaces here rather than inside a research agent halfway through a batch.
- **Windows**: run the installer from a **Git Bash** prompt. Not from PowerShell — there `bash` resolves to `C:\Windows\System32\bash.exe`, the WSL launcher, and the skills would land in your Linux distro's home where Claude Code for Windows never looks. The installer detects that case and stops rather than reporting a success you cannot use. If Claude Code itself runs inside WSL, that path is the right one: pass `--force`.

```bash
git clone https://github.com/Weizhena/deep-research-skills.git
cd deep-research-skills
```

### Claude Code
```bash
bash scripts/install.sh claude en    # or: de
```

Installs:

- `skills/research-<lang>` into `~/.claude/skills/`
- `validate_json.py` and `generate_report.py` into `~/.claude/skills/research/` — the skills call them by that path, and the report generator imports the validator, so they have to stay together
- the web-search agent and its strategy modules into `~/.claude/agents/`

`en` and `de` share the same skill directory names, so you get one language at a time. Re-running with the other code switches the whole set.

### OpenCode (default: gpt-5.4)
```bash
bash scripts/install.sh opencode en    # or: de

# Required: Enable web search for current shell
export OPENCODE_ENABLE_EXA=1

# Optional: make it permanent
echo 'export OPENCODE_ENABLE_EXA=1' >> ~/.bashrc
source ~/.bashrc
```

> **Important**: In OpenCode, ANY model's websearch requires `OPENCODE_ENABLE_EXA=1`. A plain `export` only affects the current shell; writing it to `~/.bashrc` makes it persistent. Without it, you only get `web fetch`, which is weaker for the deep research phase.

### Codex
```bash
bash scripts/install.sh codex en    # or: de
```

This also registers the agent in `~/.codex/config.toml`. It sets only its own keys, leaves everything else in the file untouched, and copies the original to `~/.codex/config.toml.bak` first. To edit it by hand instead:

```toml
suppress_unstable_features_warning = true

[features]
multi_agent = true
default_mode_request_user_input = true

[agents.web_researcher]
description = "Use this agent when you need to research information on the internet, particularly for debugging issues, finding solutions to technical problems, or gathering comprehensive information from multiple sources. This agent excels at finding relevant discussions. Use when you need creative search strategies, thorough investigation, or compilation of findings from multiple sources."
config_file = "agents/web-researcher.toml"
```

The Codex skills and all three agent flavors are rendered from a single source at install time: `skills/research-<lang>` plus `agents/web-search-agent.body.md` and the frontmatter templates in `agents/platforms/`.

### Updating and uninstalling

Re-run the same command after a `git pull`. Each run records what it installed in `.deep-research-manifest` inside the skills directory and deletes exactly those directories before copying the new set, so a skill renamed or dropped upstream does not linger and stay triggerable. Nothing outside the manifest is touched.

To uninstall, delete the skill directories named in the manifest, the manifest itself, and the agent files:

```bash
cd ~/.claude/skills && xargs rm -rf < .deep-research-manifest && rm .deep-research-manifest
rm -rf ~/.claude/agents/web-search-agent.md ~/.claude/agents/web-search-modules
```

## Commands

> **Claude Code 2.1.0+**: Direct `/skill-name` trigger is now supported!
>
> **Older versions**: Use `run /skill-name` format instead.
>
> **Codex**: You can trigger these skills from `/skills` -> `List Skills`, or ask naturally, for example `Use the research skill to build an outline for AI Agent Demo 2025`.

| Command (2.1.0+) | Description |
|------------------|-------------|
| `/research` | Generate research outline with items and fields |
| `/research-add` | Add more research items or field definitions to existing outline |
| `/research-deep` | Deep research each item with parallel agents |
| `/research-report` | Generate markdown report from JSON results |
| `/research-fill-blocked` | Re-establish fields whose sources were unreadable, from text or files you supply |

## Workflow & Example

> **Example**: Researching "AI Agent Demo 2025"

### Phase 1: Generate Outline
```
/research AI Agent Demo 2025
```
💡 **What will happen**: Tell it your topic → It creates a research list for you

**You get**: A list of 17 AI Agents to research (ChatGPT Agent, Claude Computer Use, Cursor, etc.) + what info to collect for each

### (Optional) Not satisfied? Add more
```
/research-add
```
💡 **What will happen**: Add more research items or field definitions

### Phase 2: Deep Research
```
/research-deep
```
💡 **What will happen**: AI automatically searches the web for each item, one by one

**You get**: Detailed info for each Agent (company, release date, pricing, tech specs, reviews...)

### Phase 3: Generate Report
```
/research-report
```
💡 **What will happen**: All data → One organized report

**You get**: `report.md` - A complete markdown report with table of contents, ready to read or share

### (Optional) Sources it couldn't read
```
/research-fill-blocked
```
💡 **What will happen**: Every agent records the sources it identified as relevant but could not read in full - paywalls, 403s, logins, PDFs that wouldn't parse - in an `access_blocked` array, and the report lists them with the fields they affected. This command walks that list and asks you per source for a file path or pasted text, then re-establishes only the affected fields from what you supplied.

**Never**: no credentials, no logins, no authenticating on your behalf. Drop the PDF in `{project}/sources/` or paste the text; that is the whole interface.

## Need Help?

If you have questions, ask Claude Code, OpenCode, or Codex to explain this project:
```
Help me understand this project: https://github.com/Weizhena/deep-research-skills
```

## References

- RhinoInsight: Improving Deep Research through Control Mechanisms for Model Behavior and Context

## License

MIT
