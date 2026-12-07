"""Verify matching semantics via the installed concert catalog command."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipapp


ROOT = Path(__file__).resolve().parents[1]


class CatalogTests(unittest.TestCase):
    """Check normalized matching, ambiguity, and invalid catalog IDs."""

    def setUp(self):
        """Install the zipapp away from the source directory."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.app = self.directory / "concert-catalog-match"
        zipapp.create_archive(ROOT / "src", self.app, interpreter="/usr/bin/env python3.12")

    def invoke(self, path):
        """Run the installed command against a JSON input file."""
        return subprocess.run(
            [self.app, path], cwd=self.directory, capture_output=True, text=True, timeout=5,
        )

    def reconcile(self, catalog, program):
        """Write and evaluate a synthetic catalog and program."""
        path = self.directory / "concert.json"
        path.write_text(json.dumps({"catalog": catalog, "program": program}), encoding="utf-8")
        return self.invoke(path)

    def test_demo_covers_reordering_typo_missing_space_and_word_reuse(self):
        """Match three variants and leave a repeated word input unmatched."""
        response = self.invoke(ROOT / "examples/program.json")
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertEqual(response.stdout, (ROOT / "examples/expected.json").read_text())

    def test_ambiguity_and_exact_priority_survive_catalog_reordering(self):
        """Select all tied best IDs and give exact titles priority over typos."""
        catalog = [
            {"id": "z", "title": "River Bend"},
            {"id": "near", "title": "River Band"},
            {"id": "a", "title": "Bend River"},
        ]
        for order in [catalog, list(reversed(catalog))]:
            with self.subTest(order=order):
                result = self.reconcile(order, ["rIVER  bend", "River Bond", "River Band", "River River"])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), [
                    {"title": "rIVER  bend", "status": "review", "candidates": ["a", "z"]},
                    {"title": "River Bond", "status": "review", "candidates": ["a", "near", "z"]},
                    {"title": "River Band", "status": "matched", "candidates": ["near"]},
                    {"title": "River River", "status": "unmatched", "candidates": []},
                ])

    def test_multiple_word_occurrences_can_match_independently(self):
        """Allow genuine repetition and charge only the edited occurrence."""
        result = self.reconcile([{"id": "repeat", "title": "Echo Echo"}], ["Echo Eho", "Echo Ecoo", "Eco Eco"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([row["candidates"] for row in json.loads(result.stdout)], [["repeat"], ["repeat"], []])

    def test_duplicate_catalog_id_fails(self):
        """Reject two records whose identifiers would otherwise overwrite each other."""
        result = self.reconcile([{"id": "a", "title": "Three"}] * 2, ["Thre"])
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate catalog ID: a", result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
