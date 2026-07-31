#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-check for validate_json.py.

    python tests/test_validate_json.py
"""

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATOR = ROOT / "skills" / "validate_json.py"

# Domain-specific group names, i.e. what a real topic looks like - not the example domain.
FIELDS_TOP_LEVEL = """\
topic: Docker vs Podman
execution:
  batch_size: 3
uncertain: []
id_mapping:
  - name: item_id
    required: true
  - name: canonical_name
yocto_correctness:
  - name: check_userns
    required: true
  - name: sanity_bbclass
"""

FIELDS_CATEGORIES = """\
field_categories:
  - category: id_mapping
    fields:
      - name: item_id
        required: true
      - name: canonical_name
  - category: yocto_correctness
    fields:
      - name: check_userns
        required: true
      - name: sanity_bbclass
"""

NESTED_JSON = {
    "id_mapping": {"item_id": "1", "canonical_name": "Docker"},
    "yocto_correctness": {"check_userns": "yes", "sanity_bbclass": "[uncertain]"},
    "uncertain": ["sanity_bbclass"],
    "access_blocked": [],
}

FLAT_JSON = {
    "item_id": "1",
    "canonical_name": "Docker",
    "check_userns": "yes",
    "sanity_bbclass": "no",
    "_source_file": "x.json",
    "uncertain": [],
    "access_blocked": [
        {
            "url": "https://ieeexplore.ieee.org/document/123",
            "reason": "paywall",
            "what_was_visible": "abstract_only",
            "fields_affected": ["check_userns"],
            "read_instead": "https://example.org/~author/preprint.pdf",
        }
    ],
}

INCOMPLETE_JSON = {"id_mapping": {"canonical_name": "Docker"}, "uncertain": [], "access_blocked": []}


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(module, tmp):
    def write(name, text):
        p = tmp / name
        p.write_text(text, encoding="utf-8")
        return p

    def result(fields_text, payload):
        fields_path = write("fields.yaml", fields_text)
        json_path = tmp / "result.json"
        json_path.write_text(json.dumps(payload), encoding="utf-8")
        return module.validate_json(json_path, *module.load_fields_yaml(fields_path))

    # Bug 1: top-level group keys used to parse as zero fields -> vacuous 100% PASS.
    r = result(FIELDS_TOP_LEVEL, NESTED_JSON)
    assert r["total_defined"] == 4, r
    assert r["coverage_rate"] == 100.0, r
    assert r["valid"], r
    assert r["extra_fields"] == [], r

    # Bug 2: domain-specific group names used to be reported as fields, their contents unseen.
    r = result(FIELDS_CATEGORIES, NESTED_JSON)
    assert r["coverage_rate"] == 100.0, r
    assert r["extra_fields"] == [], r

    # Real, non-100% number on a deliberately incomplete file. Every defined field is
    # required unless it says otherwise, so all three absent ones fail the gate.
    r = result(FIELDS_CATEGORIES, INCOMPLETE_JSON)
    assert r["covered"] == 1 and r["total_defined"] == 4, r
    assert r["missing_required"] == ["check_userns", "item_id", "sanity_bbclass"], r
    assert r["missing_optional"] == [], r
    assert not r["valid"], r

    # required: false is the opt-out, and it is the only thing that lands in optional.
    r = result(
        "id_mapping:\n  - name: item_id\n  - name: canonical_name\n    required: false\n",
        {"uncertain": [], "access_blocked": []},
    )
    assert r["missing_required"] == ["item_id"], r
    assert r["missing_optional"] == ["canonical_name"], r

    # Flat results still validate, internal keys stay out of the field set.
    r = result(FIELDS_CATEGORIES, FLAT_JSON)
    assert r["coverage_rate"] == 100.0, r
    assert r["extra_fields"] == [], r

    # A defined field holding a dict is a value, not a group: don't descend into it.
    assert module.extract_json_fields({"pricing": {"free": 0}}, {"pricing"}) == {"pricing"}

    # A populated access_blocked is metadata, never a field or an extra field.
    r = result(FIELDS_CATEGORIES, FLAT_JSON)
    assert r["extra_fields"] == [], r

    # Both arrays must be present, even when empty; either one missing fails the gate.
    for dropped in ("uncertain", "access_blocked"):
        payload = {k: v for k, v in NESTED_JSON.items() if k != dropped}
        r = result(FIELDS_TOP_LEVEL, payload)
        assert r["missing_arrays"] == [dropped], r
        assert not r["valid"], r
    # A non-list value does not satisfy the requirement either.
    r = result(FIELDS_TOP_LEVEL, {**NESTED_JSON, "access_blocked": None})
    assert r["missing_arrays"] == ["access_blocked"], r

    # A group that parses to nothing must fail loudly too, even next to a group that
    # parsed fine - otherwise its fields go unchecked and coverage reads 100%.
    for broken in (
        "id_mapping:\n  - name: item_id\nyocto_correctness:\n  - check_userns\n",  # string entries
        "id_mapping:\n  - name: item_id\nyocto_correctness:\n  nested:\n    - name: x\n",  # too deep
        "field_categories:\n  - category: id_mapping\n    fields: []\n",  # empty shape A group
    ):
        try:
            module.load_fields_yaml(write("broken.yaml", broken))
        except SystemExit as exc:
            assert exc.code == 1, exc.code
        else:
            raise AssertionError(f"expected SystemExit on a group that parses to nothing:\n{broken}")

    # A scalar top-level key is config, not a broken group.
    r = result("version: 2\n" + FIELDS_TOP_LEVEL, NESTED_JSON)
    assert r["total_defined"] == 4, r

    # No field definitions at all must fail loudly instead of passing vacuously.
    try:
        module.load_fields_yaml(write("empty.yaml", "topic: x\nexecution:\n  batch_size: 3\n"))
    except SystemExit as exc:
        assert exc.code == 1, exc.code
    else:
        raise AssertionError("expected SystemExit on a fields.yaml with no field definitions")


def check_cli(tmp):
    """A JSON path that does not exist must fail the run, not pass it silently."""
    (tmp / "fields.yaml").write_text(FIELDS_CATEGORIES, encoding="utf-8")
    done = subprocess.run(
        [sys.executable, str(VALIDATOR), "-f", str(tmp / "fields.yaml"), "-j", str(tmp / "nope.json")],
        capture_output=True, text=True,
    )
    assert done.returncode == 1, f"expected exit 1, got {done.returncode}\n{done.stdout}"
    assert "File not found" in done.stdout, done.stdout


def main():
    with tempfile.TemporaryDirectory() as tmp:
        check(load_module(VALIDATOR), Path(tmp))
        check_cli(Path(tmp))
    print("validate_json test passed")


if __name__ == "__main__":
    sys.exit(main())
