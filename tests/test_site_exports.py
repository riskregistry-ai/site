"""The site exposes the same versioned CSV downloads in both views."""

import csv
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from test_site import SEARCH, make_release

from rrsite.build import build


class TestExports(unittest.TestCase):
    def render(self, **options):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        release = root / "input"
        site = root / "www"
        version = "202701.1-beta.02"
        build(
            SimpleNamespace(
                release=release,
                search_dir=SEARCH,
                manifest_sha256=make_release(release, version, **options),
                output=site,
                origin="https://rr.example",
                api_origin="https://api.example",
                history=None,
            )
        )
        data = site / "data" / version
        for filename in ("registry.zip", "manifest.json"):
            self.assertEqual(
                (release / filename).read_bytes(), (data / filename).read_bytes()
            )
        for view in (site, site / "releases" / version.split("-beta.")[0]):
            html = (view / "data/index.html").read_text()
            markdown = (view / "data.md").read_text()
            for path in data.rglob("*.csv"):
                url = "/" + path.relative_to(site).as_posix()
                self.assertIn(f'href="{url}"', html)
                self.assertIn("https://rr.example" + url, markdown)
        return data

    def rows(self, path):
        with path.open(encoding="utf-8-sig", newline="") as source:
            return list(csv.DictReader(source))

    def test_core_csv_keeps_risk_pairs_distinct_and_relationships_directed(self):
        data = self.render(include_edition=False)
        self.assertFalse((data / "crosswalks").exists())
        risk, harm = self.rows(data / "risks.csv")
        self.assertEqual(risk["release"], data.name)
        self.assertEqual(risk["url"], "https://rr.example/R-1110.001")
        self.assertEqual(risk["class_id"], "R-1000")
        self.assertEqual(risk["domain_name"], "Interface")
        self.assertEqual(risk["pattern_id"], "R-1110")
        self.assertEqual(risk["description"], "Example description.")
        self.assertEqual(risk["concern"], "Example concern.")
        self.assertEqual(risk["control"], "Input control")
        self.assertEqual(risk["object_of_control"], "Instruction channel")
        self.assertEqual(risk["protected_subject"], "")
        self.assertEqual(harm["control"], "")
        self.assertEqual(harm["object_of_control"], "")
        self.assertEqual(harm["protective_regime"], "Example law")
        self.assertEqual(harm["protected_subject"], "Physical safety")
        (edge,) = self.rows(data / "relationships.csv")
        self.assertEqual(edge["source_id"], risk["risk_id"])
        self.assertEqual(edge["target_id"], harm["risk_id"])
        self.assertEqual(edge["source_url"], risk["url"])
        self.assertEqual(edge["target_url"], harm["url"])
        self.assertEqual(edge["relationship_type"], "causes")
        self.assertEqual(edge["note"], "A possible sequence.")

    def test_each_mapping_identifies_its_basis_coverage_and_decision(self):
        data = self.render(secondary=True, quotes=True)
        path = data / "crosswalks/owasp_llm_2025/mappings.csv"
        rows = {row["node_id"]: row for row in self.rows(path)}
        self.assertEqual(set(rows), {"LLM01", "E01"})
        direct = rows["LLM01"]
        self.assertEqual(direct["release"], data.name)
        self.assertEqual(direct["edition_id"], "owasp_llm_2025")
        self.assertEqual(direct["node_coverage"], "partial")
        self.assertEqual(direct["risk_id"], "R-1110.001")
        self.assertEqual(direct["basis"], "direct")
        self.assertEqual(direct["relation"], "subset_of")
        self.assertEqual(direct["secondary"], "True")
        self.assertEqual(direct["rationale"], "Substantive link <evidence>.")
        self.assertEqual(
            direct["url"],
            "https://rr.example/frameworks/owasp_llm_2025/LLM01/R-1110.001",
        )
        self.assertEqual(rows["E01"]["basis"], "evidence")
        self.assertNotIn("<script>", path.read_text())
