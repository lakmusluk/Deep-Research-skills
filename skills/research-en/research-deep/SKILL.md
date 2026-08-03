---
name: research-deep
user-invocable: true
description: Research every item of an existing outline with one background agent per item, batched, gated and resumable. Requires the outline.yaml and fields.yaml that /research writes.
allowed-tools: Bash, Read, Write, Glob, Task
---

# Research Deep - Deep Research

## Trigger
`/research-deep`

## Workflow

### Step 1: Auto-locate Outline
Find `*/outline.yaml` file in current working directory, read items list, execution config (including items_per_agent).

### Step 2: Resume Check
- If output_dir holds no JSON yet, go straight to Step 3
- Otherwise validate what is already there:
  `python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {output_dir}/*.json`
- Skip the items whose file passed. Re-queue every item whose file failed or is absent -
  a file that exists is not a file that is complete, and an agent that died mid-write
  leaves one behind that skipping on existence alone would leave broken forever

### Step 3: Batch Execution
- Batch by batch_size (need user approval before next batch)
- Each agent handles items_per_agent items
- Launch web-search-agent (background parallel, disable task output)

**Parameter Retrieval**:
- `{topic}`: topic field from outline.yaml
- `{time_range}`: time_range field from outline.yaml (`unlimited` when the file has none)
- `{item_name}`: item's name field
- `{item_related_info}`: item's complete yaml content (name + category + description etc.)
- `{output_dir}`: execution.output_dir from outline.yaml (default: ./results)
- `{fields_path}`: absolute path to {topic}/fields.yaml
- `{output_path}`: absolute path to {output_dir}/{item_name_slug}.json (slugify item_name: replace spaces with _, remove special chars)

**Hard Constraint**: Reproduce the following prompt verbatim, substituting only the variables
named above. Braces that are not in that list - the access_blocked entry in requirement 5 -
are literal JSON.

**Prompt Template**:
```text
## Task
Research {item_related_info}, output structured JSON to {output_path}

## Scope
Time range: {time_range}. Prefer sources from within it, and give the date of any value
you can only establish from outside it.

## Field Definitions
Read {fields_path} to get all field definitions

## Output Requirements
1. Output JSON according to fields defined in fields.yaml
2. Match each field's depth to its detail_level: brief = one line, moderate = a short
   paragraph, detailed = every relevant specific you can establish
3. Mark uncertain field values with [uncertain]
4. Add uncertain array at the end of JSON, listing all uncertain field names
5. Add access_blocked array at the end of JSON. For every source you identified as
   relevant but could not read in full, add one entry:
   {"url": "...",
    "reason": "paywall | 403 | robots | login_required | fetch_failed | pdf_unreadable | rate_limited | geo_blocked | js_required, or a short phrase if none fit",
    "what_was_visible": "nothing | title_only | abstract_only | partial",
    "fields_affected": ["field_name", ...],
    "read_instead": "url or path of the copy you actually read, omit when there was none"}
   If a field value rests only on an abstract, summary, citation, or secondary coverage
   of a source you could not read in full, list that field in fields_affected even if
   you are confident in the value.
   If you established those fields from another copy of the same work - a preprint, a
   mirror, an author-hosted PDF - name that copy in read_instead, so the record shows
   which text the value actually rests on.
   Output an empty array when nothing was blocked.
6. All field values must be in English

## Output Path
{output_path}

## Validation
After completing JSON output, run validation script to ensure complete field coverage:
python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {output_path}
Task is complete only after validation passes.
```

Substitute the {xxx} variables with their retrieved values and reproduce the rest verbatim.

### Step 4: Wait and Monitor
Wait for the current batch to finish, then clear all four rungs before the next one starts:

1. **Validate this batch's files yourself.** An agent reporting success is not evidence the
   file on disk is complete:
   `python ~/.claude/skills/research/validate_json.py -f {fields_path} -j {output_dir}/*.json`
   It exits non-zero when a file misses a required field, misses the uncertain or
   access_blocked array, or was never written at all. Report what failed and get it fixed -
   an unfixed FAIL blocks the next batch.
2. **Report what was blocked.** Read the access_blocked array of every JSON the batch wrote
   and list the entries grouped by reason, each with url, what_was_visible, fields_affected
   and read_instead when set. State in one line when the batch blocked nothing. This is a
   report, not a gate - do not wait for the user to supply anything.
   The only usable answers are pasted text or a file path, and `/research-fill-blocked` is
   the command that consumes them. Never ask for credentials, a login or an institutional
   account, and never offer to authenticate.
3. **Get the user's approval**, showing progress so far.
4. **Launch the next batch.**

### Step 5: Summary Report
After all complete, output:
- Completion count
- Failed/uncertain marked items
- Output directory
- Access-blocked sources: union every result JSON's access_blocked and group the entries
  by work rather than by url - the same DOI, or the same publisher record reached through
  a mirror host, is one work with several urls. Present them grouped by reason, each work
  with all its urls, the items and fields it affected, and the copy read instead when one
  was used. Say so explicitly when the union is empty - "no blocked sources" is a result,
  silence is ambiguous.

## Agent Config
- Background execution: Yes
- Task Output: Disabled (agent has explicit output file when complete)
- Resume support: Yes
