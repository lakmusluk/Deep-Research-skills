#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import sys
from collections import defaultdict
from pathlib import Path

import yaml

_SKIP_KEYS = {"_source_file", "uncertain", "access_blocked"}
# Arrays every result JSON must carry, even when empty.
_REQUIRED_ARRAYS = ("uncertain", "access_blocked")
# Top-level fields.yaml keys that are config, not field groups.
_RESERVED_TOP_KEYS = {"topic", "items", "execution", "uncertain", "access_blocked", "field_categories"}


def _iter_fields(fields):
    """Yield (field_name, required) from one category's field list."""
    for field in fields or []:
        if isinstance(field, dict) and "name" in field:
            yield field["name"], bool(field.get("required", False))


def load_fields_yaml(fields_path):
    with fields_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    items = []  # (field_name, category, required)
    categories = data.get("field_categories")
    if isinstance(categories, list):
        # Shape A: field_categories: [{category: ..., fields: [...]}]
        for category in categories:
            if isinstance(category, dict):
                name = category.get("category", "Unknown")
                items += [(f, name, req) for f, req in _iter_fields(category.get("fields", []))]
    else:
        # Shape B: top-level group keys, each holding its own field list
        for name, group in data.items():
            if name not in _RESERVED_TOP_KEYS:
                items += [(f, name, req) for f, req in _iter_fields(group)]
    if not items:
        print(f"[ERROR] No field definitions found in {fields_path} - check its structure")
        sys.exit(1)
    all_fields = {name for name, _, _ in items}
    required_fields = {name for name, _, required in items if required}
    field_categories = {name: category for name, category, _ in items}
    return all_fields, required_fields, field_categories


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


def validate_json(json_path, all_fields, required_fields, field_categories):
    with json_path.open(encoding="utf-8") as f:
        data = json.load(f)
    missing_arrays = [k for k in _REQUIRED_ARRAYS if not isinstance(data.get(k), list)]
    json_fields = extract_json_fields(data, all_fields)
    covered = all_fields & json_fields
    missing = all_fields - json_fields
    extra = json_fields - all_fields
    missing_required = missing & required_fields
    missing_by_category = defaultdict(list)
    for field in missing:
        missing_by_category[field_categories.get(field, "Unknown")].append(field)
    return {
        "file": json_path.name,
        "total_defined": len(all_fields),
        "covered": len(covered),
        "missing": len(missing),
        "extra": len(extra),
        "coverage_rate": len(covered) / len(all_fields) * 100,
        "missing_required": sorted(missing_required),
        "missing_optional": sorted(missing - required_fields),
        "missing_by_category": {k: sorted(v) for k, v in missing_by_category.items()},
        "extra_fields": sorted(extra),
        "missing_arrays": missing_arrays,
        "valid": len(missing_required) == 0 and not missing_arrays,
    }


def print_result(result, verbose=True):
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
    if verbose and result["missing_optional"]:
        missing_required = set(result["missing_required"])
        print(f"\n[WARN] Missing optional fields ({len(result['missing_optional'])}):")
        for cat in sorted(result["missing_by_category"]):
            optional = [f for f in result["missing_by_category"][cat] if f not in missing_required]
            if optional:
                print(f"  [{cat}]: {', '.join(optional)}")
    if verbose and result["extra_fields"]:
        extra = result["extra_fields"]
        print(f"\n[INFO] Extra fields ({len(extra)}):")
        print(f"  {', '.join(extra[:10])}")
        if len(extra) > 10:
            print(f"  ... and {len(extra) - 10} more")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Validate whether JSON files cover all fields defined in fields.yaml")
    parser.add_argument("--fields", "-f", type=str, help="Path to fields.yaml", default="fields.yaml")
    parser.add_argument("--json", "-j", type=str, nargs="*", help="JSON file paths to validate")
    parser.add_argument("--dir", "-d", type=str, help="Directory containing JSON files", default="results")
    parser.add_argument("--quiet", "-q", action="store_true", help="Show summary only")
    args = parser.parse_args()
    fields_path = Path(args.fields)
    if not fields_path.exists():
        print(f"[ERROR] fields.yaml not found: {fields_path}")
        sys.exit(1)
    print(f"Field definition file: {fields_path}")
    all_fields, required_fields, field_categories = load_fields_yaml(fields_path)
    print(f"Total fields: {len(all_fields)} (required: {len(required_fields)}, optional: {len(all_fields) - len(required_fields)})")
    json_files = (
        [Path(p) for p in args.json]
        if args.json
        else sorted(Path(args.dir).glob("*.json")) if Path(args.dir).exists() else []
    )
    if not json_files:
        print("[WARN] No JSON files found")
        sys.exit(0)
    results = []
    for json_path in json_files:
        if not json_path.exists():
            print(f"[WARN] File not found: {json_path}")
            continue
        result = validate_json(json_path, all_fields, required_fields, field_categories)
        results.append(result)
        print_result(result, verbose=not args.quiet)
    line = "=" * 60
    print(f"\n{line}")
    print("Summary")
    print(line)
    passed = sum(1 for r in results if r["valid"])
    avg_coverage = sum(r["coverage_rate"] for r in results) / len(results) if results else 0
    print(f"Validation passed: {passed}/{len(results)}")
    print(f"Average coverage: {avg_coverage:.1f}%")
    if passed < len(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
