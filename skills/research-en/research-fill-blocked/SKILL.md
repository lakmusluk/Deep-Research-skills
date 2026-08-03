---
name: research-fill-blocked
user-invocable: true
description: Re-establish fields whose sources were unreadable, from text or files the user supplies. Use when result JSONs from /research-deep carry access_blocked entries; never asks for credentials or a login.
allowed-tools: Bash, Read, Write, Glob, Task, AskUserQuestion
---

# Research Fill Blocked - Repair Blocked Sources

## Trigger
`/research-fill-blocked`

## Workflow

### Step 1: Collect Blocked Sources
- Find `*/outline.yaml` in current working directory, read topic and execution.output_dir
- Read every result JSON in output_dir and union their access_blocked arrays, grouping by work rather than by url: the same DOI, or the same publisher record reached through a mirror host, is one work with several urls. Asking about one paper four times is four chances for the user to give up
- Skip entries that already carry resolved_from - those were repaired in an earlier run
- Keep entries that carry read_instead, and name that copy when listing them: the value
  exists, it just does not rest on the canonical text
- If nothing is left, report "no unresolved blocked sources" and stop

### Step 2: Ask Per Entry
List the entries grouped by reason, each with all its urls, what_was_visible, read_instead when set, and the items and fields it affected. Then use AskUserQuestion per entry to ask how the user can supply it:
- **File path**: pre-fill any plausible match found in `{project_dir}/sources/` as the suggested answer
- **Pasted text**: write it to `{project_dir}/sources/{url_slug}.md` and use that path
- **Skip**: leave the entry unresolved

**Hard constraint**: never ask for credentials, a login, or an institutional account, and never offer to authenticate on the user's behalf. A local file path or pasted text are the only usable answers.

### Step 3: Patch Each Affected Item
For each supplied source, launch 1 web-search-agent per affected item (background, disable task output).

**Parameter Retrieval**:
- `{source_path}`: absolute path to the supplied file
- `{url}`: url of the access_blocked entry being resolved
- `{fields_affected}`: fields_affected list of that entry, restricted to fields this item defines
- `{item_json}`: absolute path to the affected item's result JSON
- `{fields_path}`: absolute path to {topic}/fields.yaml

**Hard Constraint**: The following prompt must be strictly reproduced, only replacing variables in {xxx}, do not modify structure or wording.

**Prompt Template**:
```text
## Task
Read {source_path} and re-establish exactly these fields in {item_json}: {fields_affected}

## Field Definitions
Read {fields_path} for the definition of each field listed above

## Output Requirements
1. Rewrite {item_json} with the listed fields re-established from {source_path}
2. Every other field, and every other access_blocked entry, must survive unchanged
3. Keep the access_blocked entry for {url}. Rewrite it with "resolved_from": "{source_path}",
   keeping its url, reason, what_was_visible and read_instead if present - the report
   needs to show the value came from a supplied copy rather than the canonical url
4. Remove from the uncertain array every field you established from {source_path}
5. If {source_path} does not settle a listed field, leave that field as it is and say so
   in your final message
6. All field values must be in English

## Validation
After rewriting the file, run:
python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {item_json}
Task is complete only after validation passes.
```

Substitute the {xxx} variables with their retrieved values and reproduce the rest verbatim - do not paraphrase.

### Step 4: Report
- Per patched item: which fields changed, and which supplied source they now rest on
- Fields the supplied source did not settle
- Entries the user skipped, still unresolved
- Note that resolved entries stay in the report as provenance, now naming resolved_from
- Re-run `/research-report` to regenerate report.md with the repaired values

## Agent Config
- Background execution: Yes
- Task Output: Disabled (agent has an explicit output file when complete)
- One agent per (source, item) pair
