---
name: research-report
user-invocable: true
description: Render the deep-research result JSONs into one markdown report, covering every defined field and skipping uncertain values. Requires the result JSONs that /research-deep writes.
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

### Step 3: Generate the Report
Run the shipped generator:

```
python ~/.claude/skills/research/generate_report.py \
  -f {topic}/fields.yaml -r {output_dir} -o {topic}/report.md \
  --toc-fields {selected_fields}
```

- `{selected_fields}`: the Step 2 choices, comma-separated
- It reads the field structure through the same parser as `validate_json.py`, handles flat
  and category-nested result JSONs, skips uncertain and empty values, renders the
  access-blocked section ahead of the per-item detail, and annotates every affected field
  with where its value actually came from
- The report is rebuilt from the JSONs on every run, so re-running it after
  `/research-fill-blocked` picks up the repaired values

Report what it printed. A non-zero exit means no result JSON was found - check output_dir
against `execution.output_dir` in outline.yaml.

## Output
- `{topic}/report.md` - Summary report
