"""Comparison totals come from direct decisions. Editorial examples cite those decisions."""

import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from rrsite.comparisons import load_comparisons

SOURCE = """## title
One and Two
## intro
An introduction.
## left
One
## right
Two
## scope
Selected cases.
## example.first
A shared risk

The cases overlap.
## decisions.first
A2 R-1110.001 B1
A2 R-1110.002 -
## use
Use both references.
"""


def node(key, *ids, basis="direct", secondary=False):
    return {
        "id": key,
        "name": key,
        "mappings": [
            {
                "risk_id": f"R-1110.{num:03d}",
                "basis": basis,
                "secondary": secondary,
                "relation": "related",
            }
            for num in ids
        ],
    }


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.file = self.directory / "one--two.md"
        self.file.write_text(SOURCE)
        self.rr = SimpleNamespace(
            editions={
                "one": {
                    "id": "one",
                    "name": "One",
                    "nodes": [
                        node("A10", 1),
                        node("A2", 1, 2, 3),
                        node("A3", 4, basis="companion"),
                    ],
                },
                "two": {
                    "name": "Two",
                    "nodes": [
                        node("B1", 1, 3, 4),
                        node("B2", 1),
                        node("B3", 2, secondary=True),
                        node("B4", 2, basis="evidence"),
                    ],
                },
            },
            records={f"R-1110.{n:03d}": {"name": str(n)} for n in range(1, 5)},
        )

    def test_counts_distinct_primary_direct_decisions_only(self):
        (article,) = load_comparisons(self.directory, self.rr)
        self.assertEqual(article["shared"], 2)
        self.assertEqual([row["id"] for row in article["rows"]], ["A2", "A3", "A10"])
        self.assertEqual(
            [(row["risks"], row["shared"], row["entries"]) for row in article["rows"]],
            [(3, 2, 2), (0, 0, 0), (1, 1, 2)],
        )
        first, second = article["examples"][0]["decisions"]
        self.assertEqual(first["right"]["relation"], "related")
        self.assertIsNone(second["right"])

    def test_omit_article_if_an_edition_is_missing(self):
        del self.rr.editions["two"]
        self.assertEqual(load_comparisons(self.directory, self.rr), [])

    def test_featured_example_uses_its_own_question_and_point(self):
        self.file.write_text(
            SOURCE + "\n## highlight.first\nOne name can cover two risks.\n"
        )
        (article,) = load_comparisons(self.directory, self.rr)
        example = article["examples"][0]
        self.assertEqual(example["title"], "A shared risk")
        self.assertEqual(example["highlight"], "One name can cover two risks.")

    def test_missing_or_secondary_decision_cannot_support_an_example(self):
        for key in ("B3", "B9"):
            self.file.write_text(SOURCE.replace("002 -", "002 " + key))
            with self.assertRaisesRegex(ValueError, f"{key}.*R-1110.002"):
                load_comparisons(self.directory, self.rr)

    def test_reverse_file_does_not_create_another_comparison(self):
        (self.directory / "two--one.md").write_text(SOURCE)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            load_comparisons(self.directory, self.rr)


@unittest.skipUnless(os.environ.get("RR_SITE_ROOT"), "Requires an assembled registry")
class PublishedComparisonTests(unittest.TestCase):
    def test_guidance_leads_to_worked_examples(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        version = json.loads((root / "search-index.json").read_bytes())["release"]
        home = (root / "index.html").read_text()
        self.assertLess(home.index('href="/compare/"'), home.index('role="search"'))
        self.assertIn("/compare.md)", (root / "index.md").read_text())
        self.assertIn("Why use a common risk registry?", home)
        for prefix in ("", "/releases/" + version.split("-beta.")[0]):
            view = root / prefix.lstrip("/")
            faq = (view / "use/faq.md").read_text()
            self.assertIn("if I already use another framework?", faq)
            self.assertIn(f"{prefix}/compare.md)", faq)
            self.assertIn(f"{prefix}/compare/#articles)", faq)
            page = (view / "compare.md").read_text()
            self.assertIn("Why a common registry?", page)
            self.assertIn("What difference does it make?", page)
            self.assertIn("two professionals examining the same circumstances", page)
            for slug in ("injection", "poisoning", "obfuscation"):
                self.assertIn(
                    f"{prefix}/compare/owasp_llm_2026/mitre/#{slug})",
                    page.split("## Published comparisons")[0],
                )
            if prefix:
                self.assertTrue(page.strip() in (root / "llms-full.txt").read_text())

    def test_current_and_pinned_comparisons(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        version = json.loads((root / "search-index.json").read_bytes())["release"]
        route = "/compare/owasp_llm_2026/mitre"
        self.assertIn(route + ".md)", (root / "llms.txt").read_text())
        self.assertIn(route + "</loc>", (root / "sitemap.xml").read_text())
        for prefix in ("", "/releases/" + version.split("-beta.")[0]):
            view = root / prefix.lstrip("/")
            for path in (
                "frameworks",
                "frameworks/owasp_llm_2026",
                "frameworks/mitre",
                "compare",
            ):
                page = (view / path / "index.html").read_text()
                self.assertIn(f'href="{prefix}{route}/"', page)
            article = view / route.lstrip("/")
            data = json.loads(article.with_suffix(".json").read_bytes())
            self.assertEqual(data["release"], version)
            self.assertEqual(data["path"], prefix + route)
            index = json.loads((view / "compare.json").read_bytes())
            self.assertIn(data["path"], [item["path"] for item in index["comparisons"]])
            self.assertEqual(
                [row["id"] for row in data["rows"]],
                [f"LLM{i:02}" for i in range(1, 11)],
            )
            if version == "202701.1-beta.02":
                self.assertEqual(data["shared"], 59)
                self.assertEqual(data["rows"][0]["shared"], 19)
                self.assertEqual(data["rows"][0]["entries"], 21)
            examples = {example["id"]: example for example in data["examples"]}
            self.assertEqual(
                set(examples), {"injection", "poisoning", "supply_chain", "obfuscation"}
            )
            poison = examples["poisoning"]["decisions"][0]
            self.assertEqual(poison["left"]["relation"], "subset_of")
            self.assertEqual(poison["right"]["relation"], "superset_of")
            html = (article / "index.html").read_text()
            markdown = article.with_suffix(".md").read_text()
            for example in examples.values():
                self.assertIn("### " + example["title"], markdown)
                for row in example["decisions"]:
                    for side in ("left", "right"):
                        if row[side]:
                            url = f"{prefix}/frameworks/{data[side]['id']}/{row[side]['node']}/{row['risk']}"
                            self.assertIn(f'href="{url}"', html)
                            self.assertIn(url + ".md)", markdown)
            if prefix:
                self.assertTrue(
                    markdown.strip() in (root / "llms-full.txt").read_text()
                )
