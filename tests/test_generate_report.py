#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-check for generate_report.py.

    python tests/test_generate_report.py
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "generate_report.py"

FIELDS = """\
topic: Docker vs Podman
id_mapping:
  - name: item_id
  - name: canonical_name
yocto_correctness:
  - name: check_userns
  - name: sanity_bbclass
  - name: key_events
"""

# Nested groups, a value the paywalled paper stands on, and both skip routes.
DOCKER = {
    "id_mapping": {"item_id": "1", "canonical_name": "Docker"},
    "yocto_correctness": {
        "check_userns": "yes",
        "sanity_bbclass": "[uncertain] probably present",
        "key_events": [{"year": "2013", "what": "released"}],
    },
    "uncertain": ["sanity_bbclass"],
    "access_blocked": [
        {
            "url": "https://ieeexplore.ieee.org/document/10.1109/tse.2024.123",
            "reason": "paywall",
            "what_was_visible": "abstract_only",
            "fields_affected": ["check_userns"],
            "read_instead": "https://example.org/~author/preprint.pdf",
        }
    ],
}

# Flat shape, and the same work reached through a mirror host - one blocked source, not two.
PODMAN = {
    "item_id": "2",
    "canonical_name": "Podman",
    "check_userns": "yes",
    "sanity_bbclass": "",
    "key_events": [],
    "uncertain": [],
    "access_blocked": [
        {
            "url": "https://sci-hub.example/10.1109/TSE.2024.123",
            "reason": "paywall",
            "what_was_visible": "nothing",
            "fields_affected": ["check_userns"],
        }
    ],
}


def main():
    with tempfile.TemporaryDirectory() as tmp:
        topic = Path(tmp) / "docker-vs-podman"
        results = topic / "results"
        results.mkdir(parents=True)
        (topic / "fields.yaml").write_text(FIELDS, encoding="utf-8")
        (results / "Docker.json").write_text(json.dumps(DOCKER), encoding="utf-8")
        (results / "Podman.json").write_text(json.dumps(PODMAN), encoding="utf-8")

        done = subprocess.run(
            [sys.executable, str(SCRIPT),
             "-f", str(topic / "fields.yaml"), "-r", str(results),
             "-o", str(topic / "report.md"), "--toc-fields", "canonical_name,sanity_bbclass"],
            capture_output=True, text=True,
        )
        assert done.returncode == 0, done.stderr
        report = (topic / "report.md").read_text(encoding="utf-8")

        assert report.startswith("# docker-vs-podman"), report[:80]
        # Every item in the contents, anchored, with the requested summary fields.
        assert "1. [Docker](#docker) - canonical_name: Docker" in report, report
        assert "2. [Podman](#podman) - canonical_name: Podman" in report, report
        # sanity_bbclass was asked for in the TOC but is uncertain for both items.
        assert "sanity_bbclass" not in report, report

        # Values are found in both the nested and the flat shape, under their group heading.
        assert "### yocto_correctness" in report, report
        assert "- **check_userns**: yes" in report, report
        # A list of dicts is readable, not a python repr.
        assert "- year: 2013 | what: released" in report, report
        # Podman's empty string and empty list are skipped, not rendered blank.
        podman = report.split("## Podman", 1)[1]
        assert "key_events" not in podman, podman

        # The blocked field carries its provenance where the value is shown.
        assert "_(blocked: paywall, abstract_only; value from https://example.org/~author/preprint.pdf)_" in report, report
        # One work, both urls, both items - the mirror did not become a second source.
        assert report.count("### paywall") == 1, report
        assert "https://ieeexplore.ieee.org/document/10.1109/tse.2024.123, https://sci-hub.example/10.1109/TSE.2024.123" in report, report
        assert "- items: Docker, Podman" in report, report

    print("generate_report test passed")


if __name__ == "__main__":
    sys.exit(main())
