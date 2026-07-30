---
name: research-add
user-invocable: true
description: Add items (research objects) or field definitions to an existing research outline.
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
- Avoid duplicates against what the file already holds

### Step 5: Save Update
Append the confirmed entries to outline.yaml or fields.yaml, save the file.

## Output
Updated `{topic}/outline.yaml` and/or `{topic}/fields.yaml` (in-place modification, requires user confirmation)
