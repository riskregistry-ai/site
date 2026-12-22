"""Crosswalk leads name both sides and respect the published coverage decision."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from test_site import SEARCH, make_release

from rrsite.build import build
from rrsite.content import SiteCopy
from rrsite.frameworks import link_summary, node_reference, node_summary


class TestSummaries(unittest.TestCase):
    def setUp(self):
        self.text = SiteCopy(
            (Path(__file__).parents[1] / "content.md").read_text()
        ).text
        self.edition = {"id": "owasp_llm_2025"}
        self.name = "OWASP LLM Top 10 (2025)"
        self.node = {"id": "LLM01", "name": "Prompt Injection", "axis": "threat"}

    def test_coverage_and_relationships_have_independent_sources(self):
        def mapping(relation, basis="direct", secondary=False):
            return {"relation": relation, "basis": basis, "secondary": secondary}

        def describe(fit, links):
            return node_summary(
                self.text,
                self.name,
                self.edition,
                dict(self.node, fit=fit, mappings=links),
            )

        links = [mapping("subset_of")] * 14 + [mapping("related")] * 5
        full = describe("full", links)
        self.assertIn("covers all in-scope situations", full)
        self.assertIn("OWASP LLM01:2025 (Prompt Injection)", full)
        self.assertIn(
            "19 risks, including 14 with a narrower scope and 5 that overlap in part",
            full,
        )
        self.assertIn("leaves others uncovered", describe("partial", links))
        self.assertIn("falls outside the scope", describe("out_of_scope", []))
        self.assertIn("no direct coverage", describe("none", []))

        mixed = describe(
            "partial",
            [
                mapping("superset_of"),
                mapping("equivalent"),
                mapping("related", secondary=True),
                mapping("related", "companion"),
                mapping("superset_of", "evidence", secondary=True),
            ],
        )
        self.assertIn("1 with a broader scope", mixed)
        self.assertIn("1 with the same scope", mixed)
        self.assertIn("1 attack the control helps prevent", mixed)
        self.assertIn("1 companion risk included for context", mixed)
        self.assertIn("1 linked through evidence", mixed)
        self.assertNotIn("2 with a broader scope", mixed)

    def test_mapping_direction_and_scope(self):
        def describe(relation, basis="direct", axis="threat"):
            return link_summary(
                self.text,
                self.name,
                self.edition,
                dict(self.node, axis=axis),
                {"basis": basis, "relation": relation},
                {"id": "R-1110.001", "name": "Direct Instruction Manipulation"},
            )

        self.assertEqual(
            describe("subset_of"),
            "Direct Instruction Manipulation (R-1110.001) covers a subset of the "
            "situations described by OWASP LLM01:2025 (Prompt Injection).",
        )
        self.assertIn("covers a superset of", describe("superset_of"))
        self.assertIn("describe the same situations", describe("equivalent"))
        self.assertIn("seeks to prevent", describe("equivalent", axis="control"))
        self.assertIn("overlaps with", describe("related"))
        self.assertIn("companion link", describe("related", basis="companion"))

    def test_source_labels(self):
        for edition, uid, name, expected, short in [
            (
                "nist_rmf",
                "nist-confabulation",
                "Confabulation",
                "NIST Generative AI Profile Confabulation",
                None,
            ),
            (
                "nist_rmf",
                "PLAYBOOK-MAP-1.2",
                "MAP 1.2",
                "Source Playbook MAP 1.2",
                None,
            ),
            (
                "ibm",
                "atlas-hallucination",
                "Hallucination",
                "Source Hallucination",
                None,
            ),
            (
                "owasp_llm_2025",
                "LLM01",
                "Prompt Injection",
                "OWASP LLM01:2025 (Prompt Injection)",
                "OWASP LLM01:2025",
            ),
            (
                "iso_42001",
                "clause_4.1",
                "ISO/IEC 42001:2023, Clause 4.1 (Title)",
                "Source Clause 4.1 (Title)",
                "Source Clause 4.1",
            ),
        ]:
            with self.subTest(uid=uid):
                args = "Source", {"id": edition}, {"id": uid, "name": name}, self.text
                self.assertEqual(node_reference(*args), expected)
                self.assertEqual(
                    node_reference(*args, include_label=False), short or expected
                )

    def test_current_and_pinned_pages_in_both_formats(self):
        with tempfile.TemporaryDirectory() as folder:
            release = Path(folder) / "release"
            site = Path(folder) / "site"
            build(
                SimpleNamespace(
                    release=release,
                    search_dir=SEARCH,
                    manifest_sha256=make_release(release, secondary=True),
                    output=site,
                    history=None,
                    origin="https://rr.example",
                    api_origin="https://api.example",
                )
            )
            for view in (site, site / "releases/202612.0"):
                for suffix in ("/index.html", ".md"):

                    def document(path, view=view):
                        return (view / ("frameworks/owasp_llm_2025" + path)).read_text()

                    self.assertIn(
                        "examines 2 nodes and links to 1 risk.", document(suffix)
                    )
                    node = document("/E01" + suffix)
                    self.assertIn(
                        "through the requirements this evidence supports", node
                    )
                    self.assertLess(
                        node.index("What the registry covers"),
                        node.index("What the node contains"),
                    )
                    ext = ".md" if suffix == ".md" else ".html"
                    direct = document("/LLM01/R-1110.001" + ext)
                    evidence = document("/E01/R-1110.001" + ext)
                    self.assertIn(
                        "OWASP LLM01:2025 (Example node) seeks to prevent", direct
                    )
                    self.assertIn(
                        "The evidence link between Example instruction override",
                        evidence,
                    )
                    self.assertIn(
                        "E01:2025 (Sample evidence) provides context", evidence
                    )
                    self.assertIn("no direct coverage", evidence)
                    self.assertIn("This secondary link", evidence)
