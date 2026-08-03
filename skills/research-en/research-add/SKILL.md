---
name: research-add
user-invocable: true
description: Add items or field definitions to an existing research outline. Use after /research, and only when an outline.yaml is already present in the working directory.
allowed-tools: Read, Write, Glob, WebSearch, Task, AskUserQuestion
---

# Research Add - Supplement Items or Fields

## Trigger
`/research-add`

## Workflow

### Step 1: Auto-locate Outline
Find `*/outline.yaml` and `*/fields.yaml` in current working directory, auto-read both.

### Step 2: Ask What to Add
Use AskUserQuestion: items (research objects, appended to outline.yaml) or fields (field definitions, appended to fields.yaml)? Both is a valid answer - then run the steps below once per choice.

### Step 3: Get Supplement Source
Ask user to choose:
- **A. User direct input**: user provides the item names, or the field names and descriptions
- **B. Web Search**: launch web-search-agent to search for further items, or for the fields common in this domain

### Step 4: Display and Confirm
- Display the suggested additions
- User confirms which ones to add
- For fields: user specifies field category and detail_level
- For fields: ask which of them are optional. Every field added here is required unless
  it carries `required: false`, so a field that applies to only some items has to say so -
  otherwise every later `/research-deep` batch fails validation on the items it does not
  apply to
- Avoid duplicates against what the file already holds

### Step 5: Save Update
Append the confirmed entries to outline.yaml or fields.yaml, save the file.

Fields go under an existing top-level group key or a new one - the same shape `/research`
writes, which is what `validate_json.py` and `generate_report.py` read:

```yaml
id_mapping:
  - name: item_id
    description: Stable identifier for the item
    detail_level: brief
  - name: canonical_name
    description: Official product name
    detail_level: brief
    required: false
```

A field nested any other way parses as an empty group, and validation then reports
`No fields parsed from '<group>'` instead of the field being checked.

## Output
Updated `{topic}/outline.yaml` and/or `{topic}/fields.yaml` (in-place modification, requires user confirmation)
