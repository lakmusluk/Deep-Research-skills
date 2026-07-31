#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the deep-research result JSONs into one markdown report.

    python generate_report.py -f topic/fields.yaml -r topic/results -o topic/report.md
                              [--toc-fields github_stars,valuation]

Shipped as code rather than written per run from a prose spec: an agent re-deriving the
same program every time produced a different report, and different bugs, every time.
"""

import argparse
import json
import re
import sys
from pathlib import Path

# Installed next to this file, so it is importable without any path juggling.
from validate_json import load_field_groups

_SKIP_KEYS = {"_source_file", "uncertain", "access_blocked"}
_DOI = re.compile(r"10\.\d{4,9}/[^\s\"'<>]+")


def find_value(data, name):
    """Field value from a flat or category-nested result JSON, top level first."""
    queue = [data]
    while queue:
        obj = queue.pop(0)
        if name in obj:
            return obj[name]
        queue += [v for k, v in obj.items() if isinstance(v, dict) and k not in _SKIP_KEYS]
    return None


def fmt(value):
    """One markdown line - or an indented list - for whatever the agent put in the field."""
    if isinstance(value, list):
        if value and all(isinstance(row, dict) for row in value):
            return "".join(
                "\n    - " + " | ".join(f"{k}: {fmt(v)}" for k, v in row.items()) for row in value
            )
        return ", ".join(fmt(v) for v in value)
    if isinstance(value, dict):
        return "; ".join(f"{k}: {fmt(v)}" for k, v in value.items())
    return str(value)


def skipped(name, value, uncertain):
    """Uncertain and empty values stay out of the report."""
    if value is None or name in uncertain:
        return True
    text = fmt(value)
    return not text.strip() or "[uncertain]" in text


def work_key(url):
    """The same DOI reached through a mirror is one work, not two blocked sources."""
    # ponytail: DOI, else the exact url. Two mirrors of the same DOI-less publisher record
    # read as two works - merging those needs judgement a regex does not have.
    doi = _DOI.search(url or "")
    return doi.group(0).rstrip(".").lower() if doi else (url or "?")


def anchor(title):
    return re.sub(r"[^a-z0-9 -]", "", title.lower()).replace(" ", "-")


def collect_blocked(items):
    """One record per blocked work, merged across every item that hit it."""
    works = {}
    for title, data in items:
        for entry in data.get("access_blocked") or []:
            if not isinstance(entry, dict):
                continue
            work = works.setdefault(
                work_key(entry.get("url")),
                {"urls": [], "reason": entry.get("reason", "?"), "visible": set(),
                 "items": [], "fields": set(), "read_instead": set(), "resolved_from": set()},
            )
            url = entry.get("url")
            if url and url not in work["urls"]:
                work["urls"].append(url)
            if title not in work["items"]:
                work["items"].append(title)
            work["visible"].add(entry.get("what_was_visible") or "?")
            work["fields"].update(entry.get("fields_affected") or [])
            for key in ("read_instead", "resolved_from"):
                if entry.get(key):
                    work[key].add(entry[key])
    return works


def blocked_notes(data):
    """{field_name: note} for the fields this item's blocked sources stand on."""
    notes = {}
    for entry in data.get("access_blocked") or []:
        if not isinstance(entry, dict):
            continue
        source = entry.get("resolved_from") or entry.get("read_instead") or entry.get("url")
        note = f"blocked: {entry.get('reason', '?')}, {entry.get('what_was_visible') or '?'}; value from {source}"
        for field in entry.get("fields_affected") or []:
            notes[field] = note
    return notes


def render_blocked(works):
    lines = ["## Access-blocked sources", ""]
    if not works:
        lines += ["No blocked sources - every source identified as relevant was read in full.", ""]
        return lines
    lines += [
        "Self-reported: an agent that never noticed it read only an abstract does not appear here.",
        "",
    ]
    for reason in sorted({work["reason"] for work in works.values()}):
        lines += [f"### {reason}", ""]
        for work in (w for w in works.values() if w["reason"] == reason):
            lines.append(f"- {', '.join(work['urls'])}")
            lines.append(f"  - visible: {', '.join(sorted(work['visible']))}")
            lines.append(f"  - items: {', '.join(work['items'])}")
            if work["fields"]:
                lines.append(f"  - fields: {', '.join(sorted(work['fields']))}")
            for key, label in (("read_instead", "read instead"), ("resolved_from", "resolved from")):
                if work[key]:
                    lines.append(f"  - {label}: {', '.join(sorted(work[key]))}")
        lines.append("")
    return lines


def render(groups, items, toc_fields, title):
    lines = [f"# {title}", ""]
    lines += render_blocked(collect_blocked(items))
    lines += ["## Contents", ""]
    for number, (item_title, data) in enumerate(items, 1):
        uncertain = set(data.get("uncertain") or [])
        summary = [
            f"{name}: {fmt(find_value(data, name))}"
            for name in toc_fields
            if not skipped(name, find_value(data, name), uncertain)
        ]
        suffix = " - " + " | ".join(summary) if summary else ""
        lines.append(f"{number}. [{item_title}](#{anchor(item_title)}){suffix}")
    lines.append("")
    for item_title, data in items:
        uncertain = set(data.get("uncertain") or [])
        notes = blocked_notes(data)
        lines += [f"## {item_title}", ""]
        for label, fields in groups:
            shown = [
                (name, find_value(data, name))
                for name, _ in fields
                if not skipped(name, find_value(data, name), uncertain)
            ]
            if not shown:
                continue
            lines += [f"### {label}", ""]
            for name, value in shown:
                note = f"  _({notes[name]})_" if name in notes else ""
                lines.append(f"- **{name}**: {fmt(value)}{note}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description="Render result JSONs into one markdown report")
    parser.add_argument("--fields", "-f", required=True, help="Path to fields.yaml")
    parser.add_argument("--results", "-r", required=True, help="Directory holding the result JSONs")
    parser.add_argument("--out", "-o", required=True, help="Report path to write")
    parser.add_argument("--toc-fields", default="", help="Comma-separated fields to show in the contents")
    parser.add_argument("--title", default="", help="Report heading (default: the output's parent directory)")
    args = parser.parse_args()

    results = sorted(Path(args.results).glob("*.json"))
    if not results:
        print(f"[ERROR] No result JSON in {args.results}")
        sys.exit(1)
    items = [(path.stem.replace("_", " "), json.loads(path.read_text(encoding="utf-8"))) for path in results]

    out = Path(args.out)
    report = render(
        load_field_groups(Path(args.fields)),
        items,
        [f.strip() for f in args.toc_fields.split(",") if f.strip()],
        args.title or out.resolve().parent.name,
    )
    out.write_text(report, encoding="utf-8")
    print(f"Wrote {out} ({len(items)} items)")


if __name__ == "__main__":
    main()
