---
name: research-report
user-invocable: true
description: Summarize deep research results into markdown report, cover all fields, skip uncertain values.
allowed-tools: Read, Write, Glob, Bash, AskUserQuestion
---

# Research Report - Summary Report

## Trigger
`/research-report`

## Workflow

### Step 1: Locate Results Directory
Find `*/outline.yaml` in current working directory, read topic and output_dir config.

### Step 2: Scan Optional Summary Fields
Read all JSON results, extract fields suitable for TOC display (numeric, short metrics), e.g.:
- github_stars
- google_scholar_cites
- swe_bench_score
- user_scale
- valuation
- release_date

Use AskUserQuestion to ask user:
- Which fields to display in TOC besides item name?
- Provide dynamic options list (based on actual fields in JSON)

### Step 3: Generate Python Conversion Script
Generate `generate_report.py` in `{topic}/` directory, script requirements:
- Read all JSON from output_dir
- Read fields.yaml to get field structure
- Cover all field values from each JSON
- Skip fields with values containing [uncertain]
- Skip fields listed in uncertain array
- Union the access_blocked arrays of every JSON and group the entries by work rather than
  by url: the same DOI, or the same publisher record reached through a mirror host, is one
  work with several urls, and listing it four times reads as four inaccessible sources.
  Generate an "Access-blocked sources" section before the per-item detail: grouped by
  reason, each work with all its urls, what_was_visible, the items and fields it affected,
  and the copy read instead when read_instead is set. When the union is empty, state "No
  blocked sources - every source identified as relevant was read in full". Add one line
  noting the list is self-reported: an agent that never noticed it read only an abstract
  does not appear here
- Annotate every field named in an access_blocked entry's fields_affected with a short
  inline note where the value is shown: reason, what was visible, and where the value
  actually came from - read_instead when the agent used another copy of the work,
  resolved_from when the user supplied one, otherwise the blocked url itself. The section
  and these notes are never skipped by the uncertain rules below
- Generate markdown report format: Table of contents (with anchor links + user-selected summary fields) + Detailed content (by field category)
- Save to `{topic}/report.md`

**TOC Format Requirements**:
- Must include every item
- Each item displays: number, name (anchor link), user-selected summary fields
- Example: `1. [GitHub Copilot](#github-copilot) - Stars: 10k | Score: 85%`

#### Script Technical Requirements (Must Follow)

**1. JSON Structure Compatibility**
Support two JSON structures:
- Flat structure: Fields directly at top level `{"name": "xxx", "release_date": "xxx"}`
- Nested structure: Fields in category sub-dict `{"basic_info": {"name": "xxx"}, "technical_features": {...}}`

Field lookup order: Top level -> category group key -> Traverse all nested dicts

**2. Category Resolution (No Hardcoded Mapping)**
Never hardcode a category mapping table. Group names differ per topic (e.g. `id_mapping`, `yocto_correctness`, `cicd`), so a fixed table silently drops every field nested under a name it does not know. Derive them at runtime, same rule as `validate_json.py`:
```python
# Category names and their fields come from fields.yaml, never from a literal table.
all_fields = {field["name"] for category in categories for field in category["fields"]}

def is_category_group(key, value):
    """A dict value is a category group unless its key is a defined field."""
    return isinstance(value, dict) and key not in all_fields
```
Match a fields.yaml category name against JSON keys case-insensitively and ignoring spaces/underscores, so a translated category label still finds its snake_case JSON key.

**3. Complex Value Formatting**
- list of dicts (e.g., key_events, funding_history): Format each dict as one line, separate kv with ` | `
- Normal list: Short lists joined with comma, long lists displayed with line breaks
- Nested dict: Recursive formatting, display with semicolon or line breaks
- Long text strings (over 100 chars): Add line breaks `<br>` or use blockquote format for readability

**4. Extra Fields Collection**
Collect fields that exist in JSON but not defined in fields.yaml, put in "Other Info" category. Note to filter:
- Internal fields: `_source_file`, `uncertain`, `access_blocked`
- Nested structure top-level keys: the category group names read from fields.yaml, whatever they are for this topic
- `uncertain` array: Display each field name on separate line, don't compress into one line

**5. Uncertain Value Skipping**
Skip conditions:
- Field value contains `[uncertain]` string
- Field name is in `uncertain` array
- Field value is None or empty string

### Step 4: Execute Script
Run `python {topic}/generate_report.py`

## Output
- `{topic}/generate_report.py` - Conversion script
- `{topic}/report.md` - Summary report
