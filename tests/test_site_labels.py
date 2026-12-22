"""Reader-facing framework labels and order leave the public records intact."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from test_site import SEARCH, digest, make_release

from rrsite.build import build
from rrsite.catalog import node_label, read_json


class TestFrameworkViews(unittest.TestCase):
    title = "Develop robust, agent-specific evaluations"
    name = f"ASD AA future-risks.2 ({title})"

    def build_site(self, extra_fit="out_of_scope", *, reviewed=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        release = Path(tmp.name) / "input"
        site = Path(tmp.name) / "site"
        make_release(release)
        edition = read_json(release / "crosswalks/owasp_llm_2025/edition.json")
        edition.update(id="asd_aa", name="ASD", axis="control")
        node = edition["nodes"][0]
        node.update(
            id="future-risks.2",
            name=self.name,
            fit="full",
            axis="control",
            shape="control",
        )
        claim = node["claims"][0]
        node["claims"] = [
            {**claim, "id": "description", "reason": "Opening description."},
            {**claim, "id": "adversarial-suffix", "reason": "Suffix scenario."},
            {**claim, "id": "example.10", "reason": "Tenth example."},
            {
                **claim,
                "id": "example.2",
                "reason": "Second example.",
                "rule": "Rule 1",
                "role": "control-failure",
            },
        ]
        link = node["mappings"][0]
        link["claims"] = ["adversarial-suffix"]
        link["regions"]["shared"][0]["situation"] = "adversarial-suffix"
        link["regions"]["upstream_only"][0]["situation"] = "example.10"
        edition["nodes"].insert(
            0,
            {
                **node,
                "id": "future-risks.10",
                "name": "Another node",
                "fit": extra_fit,
                "mappings": [],
                "claims": [{**claim, "kind": "excluded"}] if reviewed else [],
                "shape": "leaf",
            },
        )
        path = release / "crosswalks/asd_aa/edition.json"
        path.parent.mkdir()
        path.write_text(json.dumps(edition))
        manifest = release / "manifest.json"
        data = read_json(manifest)
        data["editions"].append(edition["id"])
        data["files"][path.relative_to(release).as_posix()] = digest(path)
        manifest.write_text(json.dumps(data))
        build(
            SimpleNamespace(
                release=release,
                search_dir=SEARCH,
                manifest_sha256=digest(manifest),
                output=site,
                history=None,
                origin="https://rr.example",
                api_origin="https://api.example",
            )
        )
        return site

    def test_review_count_requires_decisions_for_every_item(self):
        for reviewed in (False, True):
            site = self.build_site(reviewed=reviewed)
            for page in ("frameworks/index.html", "frameworks.md"):
                body = (site / page).read_text()
                self.assertEqual(
                    "We reviewed all 3 items across 2 framework editions" in body,
                    reviewed,
                )
            edition = (site / "frameworks/asd_aa/index.html").read_text()
            self.assertEqual(
                "All situations within scope have a matching registry risk" in edition,
                reviewed,
            )

    def test_only_matching_title_wrappers_are_removed(self):
        node = {"id": "risks.1", "name": "ASD AA risks.1 (Design)"}
        self.assertEqual(node_label("other", node), node["name"])
        self.assertEqual(node_label("asd_aa", {**node, "id": "risks.2"}), node["name"])
        for uid, label in [("A.2.2", "Control A.2.2"), ("clause_4.1", "Clause 4.1")]:
            node = {"id": uid, "name": f"ISO/IEC 42001:2023, {label} (Title)"}
            self.assertEqual(node_label("iso_42001", node), "Title")

    def test_asd_label_displays_the_identifier_once_and_preserves_source_name(self):
        site = self.build_site()
        for view in (site, site / "releases/202612.0"):
            framework = view / "frameworks/asd_aa"
            node = framework / "future-risks.2"
            for page in (
                framework / "index.html",
                node / "R-1110.001.html",
                view / "R-1110.001.html",
            ):
                self.assertIn(f"future-risks.2</span> {self.title}", page.read_text())
            self.assertIn(f"<h1>{self.title}</h1>", (node / "index.html").read_text())
            self.assertEqual(
                read_json(framework / "future-risks.2.json")["name"], self.name
            )
            rows = read_json(view / "search-index.json")["records"]
            entry = next(row for row in rows if row["id"] == "future-risks.2")
            self.assertEqual(entry["name"], self.title)
            self.assertIn(self.name, entry["text"])

    def test_nodes_sort_naturally_but_parts_and_links_follow_release_order(self):
        site = self.build_site()
        for prefix in ("", "/releases/202612.0"):
            view = site / prefix.lstrip("/")
            edition = view / "frameworks/asd_aa"
            node = edition / "future-risks.2"
            route = prefix + "/frameworks/asd_aa/future-risks.2/"
            for listing in (edition / "index.html", view / "frameworks/asd_aa.md"):
                body = listing.read_text()
                self.assertLess(
                    body.index("future-risks.2"), body.index("future-risks.10")
                )
            for page in (node / "index.html", edition / "future-risks.2.md"):
                body = page.read_text()
                self.assertIn("Control · 1 link", body)
                self.assertNotIn("Control · Control", body)
                self.assertIn("Control failure", body)
                self.assertNotIn("example.10", body)
                expected = [
                    "Part 1",
                    "Opening description.",
                    "Part 2",
                    "Suffix scenario.",
                    "Part 3",
                    "Tenth example.",
                    "Part 4",
                    "Second example.",
                ]
                positions = [body.index(label) for label in expected]
                self.assertEqual(positions, sorted(positions), page)
            link = (node / "R-1110.001.html").read_text()
            self.assertNotIn("example.10", link)
            self.assertEqual(link.count(f'href="{route}#claim-2">Part 2</a>'), 2)
            self.assertIn(f'href="{route}#claim-3">Part 3</a>', link)
            markdown = (node / "R-1110.001.md").read_text()
            self.assertEqual(
                markdown.count(f"[Part 2](https://rr.example{route}#claim-2)"), 2
            )
            self.assertIn(f"[Part 3](https://rr.example{route}#claim-3)", markdown)
            self.assertIn('id="claim-2"', (node / "index.html").read_text())
            href = f"{prefix}/spec#rule-1"
            for page in (node / "index.html", view / "methodology.html"):
                self.assertIn(f'href="{href}">Rule 1</a>', page.read_text())
            self.assertIn(
                f"[Rule 1](https://rr.example{href})",
                (edition / "future-risks.2.md").read_text(),
            )
            self.assertNotIn(
                "· Leaf", (edition / "future-risks.10/index.html").read_text()
            )
            self.assertEqual(
                read_json(view / "frameworks/asd_aa.json")["nodes"][0]["id"],
                "future-risks.10",
            )
            self.assertEqual(
                read_json(edition / "future-risks.2.json")["claims"][0]["id"],
                "description",
            )

    def test_faq_explains_all_labels_even_when_none_is_absent_from_the_table(self):
        site = self.build_site()
        for view in (site, site / "releases/202612.0"):
            self.assertNotIn(
                "<th>None</th>", (view / "frameworks/index.html").read_text()
            )
            page = (view / "use/faq.html").read_text()
            markdown = (view / "use/faq.md").read_text()
            for label in ("Full", "Partial", "None", "Out of scope"):
                self.assertIn(f'<th scope="row">{label}</th>', page)
                self.assertIn(f"| {label} |", markdown)
            for document in (page, markdown):
                self.assertIn("identifies a gap in the registry", document)
                self.assertIn("reflects a deliberate boundary", document)
                self.assertIn("Does Partial mean the review is unfinished?", document)
                self.assertIn("Overlaps", document)
            self.assertIn("use/walkthrough", page)
            api = (view / "data.md").read_text()
            self.assertIn("`related`", api)
            self.assertIn("Overlaps", api)

    def test_counts_legend_and_filters_only_use_present_categories(self):
        for fit, shown, hidden in (
            ("out_of_scope", "Out of scope", "None"),
            ("none", "None", "Out of scope"),
        ):
            with self.subTest(fit=fit):
                site = self.build_site(fit)
                index = (site / "frameworks/index.html").read_text()
                note = "Registry risks cover some in-scope situations."
                self.assertEqual(index.count("Reading the table"), 1)
                self.assertNotIn(
                    "some, but not all, of the situations within scope", index
                )
                self.assertLess(
                    index.index(note), index.index('<table class="counts">')
                )
                self.assertIn(f"<th>{shown}</th>", index)
                self.assertIn(f"<dt>{shown}</dt>", index)
                self.assertNotIn(f"<th>{hidden}</th>", index)
                self.assertNotIn(f"<dt>{hidden}</dt>", index)
                table = (site / "frameworks.md").read_text()
                self.assertIn(
                    f"| Nodes | Full | Partial | {shown} | Risks linked |", table
                )
                self.assertLess(table.index(note), table.index("| Nodes |"))
                self.assertIn("| 2 | 1 | 0 | 1 | 1 |", table)
                self.assertIn("| 1 | 0 | 1 | 0 | 1 |", table)
                edition = (site / "frameworks/asd_aa/index.html").read_text()
                self.assertIn(f'<option value="{fit}">{shown}</option>', edition)
                self.assertNotIn('<option value="partial">', edition)
                self.assertNotIn("Partial", edition)
                self.assertEqual("View coverage gaps" in edition, fit == "none")
                self.assertNotIn(hidden, edition)
