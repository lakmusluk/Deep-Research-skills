#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import sys
from pathlib import Path

import yaml

_SKIP_KEYS = {"_source_file", "uncertain", "access_blocked"}
# Arrays every result JSON must carry, even when empty.
_REQUIRED_ARRAYS = ("uncertain", "access_blocked")
# Top-level fields.yaml keys that are config, not field groups. Nothing writes uncertain or
# access_blocked into fields.yaml any more, but files that already carry them still parse.
_RESERVED_TOP_KEYS = {"topic", "items", "execution", "uncertain", "access_blocked", "field_categories"}


def _iter_fields(fields):
    """Yield (field_name, required) from one category's field list.

    Required by default: a defined field is one the result is supposed to cover, and a
    field the agent cannot establish has [uncertain] as its sanctioned answer. Optional
    by default made the whole gate vacuous instead - nothing generates 'required: true',
    so a file with 3 of 40 fields passed. Mark the genuinely optional ones required: false.
    """
    for field in fields or []:
        if isinstance(field, dict) and "name" in field:
            yield field["name"], bool(field.get("required", True))


def _group_fields(fields_path, label, group):
    """Fields of one group, or a hard error.

    A group that parses to nothing is the vacuous-pass bug in miniature: the fields
    exist in the file, the validator never checks them, and coverage reads 100%.
    """
    found = list(_iter_fields(group))
    if not found:
        print(f"[ERROR] No fields parsed from '{label}' in {fields_path}")
        print("        Each entry needs its own 'name' key, one level under the group")
        sys.exit(1)
    return found


def load_field_groups(fields_path):
    """Ordered [(group_label, [(field_name, required), ...])] from fields.yaml.

    Report generation needs the groups and their order, validation only needs the names,
    and both read the file through here - one parser for the format, not two.
    """
    with fields_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    groups = []
    categories = data.get("field_categories")
    if isinstance(categories, list):
        # Shape A: field_categories: [{category: ..., fields: [...]}]
        for category in categories:
            label = category.get("category", "?") if isinstance(category, dict) else str(category)
            fields = category.get("fields") if isinstance(category, dict) else None
            groups.append((label, _group_fields(fields_path, label, fields)))
    else:
        # Shape B: top-level group keys, each holding its own field list. A scalar value
        # is config (version, a path), never a group, so it is not a parse failure.
        for name, group in data.items():
            if name not in _RESERVED_TOP_KEYS and isinstance(group, (list, dict)):
                groups.append((name, _group_fields(fields_path, name, group)))
    if not groups:
        print(f"[ERROR] No field definitions found in {fields_path} - check its structure")
        sys.exit(1)
    return groups


def load_fields_yaml(fields_path):
    """(every defined field name, the required subset)."""
    items = [field for _, fields in load_field_groups(fields_path) for field in fields]
    return {name for name, _ in items}, {name for name, required in items if required}


def extract_json_fields(data, all_fields):
    """Collect the field names present in a result JSON.

    A dict value counts as a category group (descend into it) unless its key is a defined
    field name. That keeps group names out of the field set whatever the topic calls them.
    """
    fields = set()
    stack = [data]
    while stack:
        obj = stack.pop()
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k in _SKIP_KEYS:
                    continue
                if isinstance(v, dict) and k not in all_fields:
                    stack.append(v)
                    continue
                fields.add(k)
        elif isinstance(obj, list):
            stack.extend(item for item in obj if isinstance(item, dict))
    return fields


def validate_json(json_path, all_fields, required_fields):
    with json_path.open(encoding="utf-8") as f:
        data = json.load(f)
    missing_arrays = [k for k in _REQUIRED_ARRAYS if not isinstance(data.get(k), list)]
    json_fields = extract_json_fields(data, all_fields)
    covered = all_fields & json_fields
    missing = all_fields - json_fields
    extra = json_fields - all_fields
    missing_required = missing & required_fields
    return {
        "file": json_path.name,
        "total_defined": len(all_fields),
        "covered": len(covered),
        "coverage_rate": len(covered) / len(all_fields) * 100,
        "missing_required": sorted(missing_required),
        "missing_optional": sorted(missing - required_fields),
        "extra_fields": sorted(extra),
        "missing_arrays": missing_arrays,
        "valid": len(missing_required) == 0 and not missing_arrays,
    }


def print_result(result):
    status = "PASS" if result["valid"] else "FAIL"
    line = "=" * 60
    print(f"\n{line}")
    print(f"[{status}] {result['file']}")
    print(line)
    print(f"Coverage: {result['coverage_rate']:.1f}% ({result['covered']}/{result['total_defined']})")
    if result["missing_arrays"]:
        print(f"\n[ERROR] Missing required arrays ({len(result['missing_arrays'])}):")
        print("\n".join(f"  - {k}" for k in result["missing_arrays"]))
    if result["missing_required"]:
        print(f"\n[ERROR] Missing required fields ({len(result['missing_required'])}):")
        print("\n".join(f"  - {f}" for f in result["missing_required"]))
    if result["missing_optional"]:
        print(f"\n[WARN] Missing optional fields ({len(result['missing_optional'])}):")
        print(f"  {', '.join(result['missing_optional'])}")
    if result["extra_fields"]:
        print(f"\n[INFO] Extra fields ({len(result['extra_fields'])}):")
        print(f"  {', '.join(result['extra_fields'])}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Validate whether JSON files cover all fields defined in fields.yaml")
    parser.add_argument("--fields", "-f", type=str, help="Path to fields.yaml", default="fields.yaml")
    parser.add_argument("--json", "-j", type=str, nargs="+", required=True, help="JSON file paths to validate")
    args = parser.parse_args()
    fields_path = Path(args.fields)
    if not fields_path.exists():
        print(f"[ERROR] fields.yaml not found: {fields_path}")
        sys.exit(1)
    print(f"Field definition file: {fields_path}")
    all_fields, required_fields = load_fields_yaml(fields_path)
    print(f"Total fields: {len(all_fields)} (required: {len(required_fields)}, optional: {len(all_fields) - len(required_fields)})")
    results = []
    for json_path in (Path(p) for p in args.json):
        if not json_path.exists():
            # Skipping it would leave results empty and exit 0 - a typo would read as a pass.
            print(f"[ERROR] File not found: {json_path}")
            sys.exit(1)
        result = validate_json(json_path, all_fields, required_fields)
        results.append(result)
        print_result(result)
    line = "=" * 60
    print(f"\n{line}")
    print("Summary")
    print(line)
    passed = sum(1 for r in results if r["valid"])
    avg_coverage = sum(r["coverage_rate"] for r in results) / len(results)
    print(f"Validation passed: {passed}/{len(results)}")
    print(f"Average coverage: {avg_coverage:.1f}%")
    if passed < len(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
