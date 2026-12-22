"""Discovery documents describe the selected public release."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import tinyhtml5
from test_site import CLAIM_QUOTE, LINK_QUOTE, SEARCH, make_release

from rrsite.build import build


class TestDiscovery(unittest.TestCase):
    def render(self, version, **options):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        site = Path(work.name) / "site"
        release = site.parent / "input"
        build(
            SimpleNamespace(
                release=release,
                search_dir=SEARCH,
                manifest_sha256=make_release(release, version, **options),
                output=site,
                history=None,
                origin="https://rr.example",
                api_origin="https://api.example",
            )
        )
        return site

    def test_page_identity_in_current_and_versioned_views(self):
        version = "202701.1-beta.02"
        site = self.render(version, quotes=True, permissions="# Additional permissions")

        def metadata(path):
            page = tinyhtml5.parse(path.read_text(), namespace_html_elements=False)
            head = page.find("head")
            data = json.loads(head.find('script[@type="application/ld+json"]').text)
            return head.findtext("title"), data

        home_title, home = metadata(site / "index.html")
        self.assertIn("Taxonomy", home_title)
        self.assertEqual(home["isPartOf"]["@type"], "WebSite")
        self.assertEqual(home["isPartOf"]["publisher"]["@type"], "Organization")
        self.assertEqual(home["mainEntity"]["@type"], "DefinedTermSet")
        for prefix in ("", "/releases/" + version.split("-beta.")[0]):
            view = site / prefix.lstrip("/")
            base = "https://rr.example" + prefix
            title, risk = metadata(view / "R-1110.001.html")
            self.assertIn("Example instruction override (R-1110.001)", title)
            self.assertEqual(version in title, bool(prefix))
            term = risk["mainEntity"]
            self.assertEqual(term["@type"], "DefinedTerm")
            self.assertEqual(term["termCode"], "R-1110.001")
            self.assertEqual(term["description"], "Example description.")
            self.assertEqual(term["url"], base + "/R-1110.001")
            self.assertEqual(term["inDefinedTermSet"], base + "/#taxonomy")
            self.assertEqual(
                [step["item"] for step in risk["breadcrumb"]["itemListElement"]],
                [
                    base + "/" + name
                    for name in ("browse", "R-1000", "R-1100", "R-1110", "R-1110.001")
                ],
            )
            self.assertEqual(
                metadata(view / "R-4000.html")[1]["mainEntity"]["termCode"], "R-4000"
            )
            for name, pair in (
                ("R-1110.001", "Input control"),
                ("R-4110.001", "Example law"),
            ):
                body = (view / (name + ".html")).read_text().split("<main")[1]
                md = (view / (name + ".md")).read_text()
                for document in (body, md):
                    self.assertLess(
                        document.index("Example description."), document.index(pair)
                    )
                self.assertNotIn("schema.org", md)
            edition = view / "frameworks/owasp_llm_2025"
            self.assertIn("Crosswalk", metadata(edition / "index.html")[0])
            node_title, _ = metadata(edition / "LLM01/index.html")
            link_title, mapping = metadata(edition / "LLM01/R-1110.001.html")
            for title in (node_title, link_title):
                self.assertIn("LLM01", title)
                self.assertIn("2025", title)
            self.assertIn("R-1110.001", link_title)
            self.assertIn("R-1110.001", mapping["description"])
            self.assertNotIn("literal", mapping["description"])
            about = metadata(view / "about/index.html")[1]
            self.assertEqual(about["@type"], "AboutPage")
            self.assertEqual(about["mainEntity"]["founder"]["name"], "Van Lindberg")
            dataset = metadata(view / "data/index.html")[1]["mainEntity"]
            self.assertEqual(dataset["@type"], "Dataset")
            author, contributors = dataset["creator"]
            self.assertEqual(author, about["mainEntity"]["founder"])
            self.assertEqual(contributors["@type"], "Organization")
            self.assertEqual(contributors["name"], "AI Risk Registry Contributors")
            self.assertEqual(dataset["version"], version)
            self.assertEqual(
                dataset["license"], "https://creativecommons.org/licenses/by-nc/4.0/"
            )
            self.assertEqual(dataset["usageInfo"], base + "/use/licensing")
            downloads = {
                d["contentUrl"]: d["encodingFormat"] for d in dataset["distribution"]
            }
            root = f"https://rr.example/data/{version}/"
            for name in (
                "risks.csv",
                "relationships.csv",
                "crosswalks/owasp_llm_2025/mappings.csv",
            ):
                self.assertEqual(downloads[root + name], "text/csv")
            for url in downloads:
                self.assertTrue(
                    (site / url.removeprefix("https://rr.example/")).is_file(), url
                )
        current = (site / "llms.txt").read_text()
        self.assertIn("Unversioned", current)
        self.assertIn("beta", current)
        self.assertIn("latest beta", current)

    def test_core_only_dataset_does_not_claim_missing_license_or_crosswalks(self):
        site = self.render("202612.0", include_edition=False)
        head = tinyhtml5.parse(
            (site / "data/index.html").read_text(), namespace_html_elements=False
        )
        dataset = json.loads(head.find('.//script[@type="application/ld+json"]').text)[
            "mainEntity"
        ]
        self.assertNotIn("license", dataset)
        self.assertNotIn("crosswalks/", str(dataset["distribution"]))

    def test_beta_is_identified_by_its_version_on_pages_and_by_date_in_the_manifest(
        self,
    ):
        version = "202701.1-beta.01"
        site = self.render(version)
        self.assertIn(
            "2026-12-14", (site / f"data/{version}/manifest.json").read_text()
        )
        for view in (site, site / "releases" / version.split("-beta.")[0]):
            for name in ("index", "R-1110.001"):
                for ext in ("html", "md"):
                    path = view / f"{name}.{ext}"
                    body = path.read_text()
                    self.assertIn(version, body, path)
                    self.assertNotIn("2026-12-14", body, path)

    def test_robots_advertises_the_site_sitemap_and_limits_operational_routes(self):
        site = self.render("202701.1-beta.02")
        self.assertEqual(
            (site / "robots.txt").read_text().splitlines(),
            [
                "User-agent: *",
                "Allow: /",
                "Disallow: /auth/",
                "Disallow: /api/auth/",
                "Disallow: /account/",
                "Disallow: /accounts/",
                "Disallow: /mcp$",
                "",
                "Sitemap: https://rr.example/sitemap.xml",
            ],
        )

    def test_index_links_to_current_and_pinned_markdown_and_services(self):
        version = "202701.1-beta.03"
        site = self.render(version, include_edition=False)
        index = (site / "llms.txt").read_text()
        self.assertTrue(index.startswith("# AI Risk Registry\n\n> "))
        self.assertIn("riskregistry:R-1110.001@202701.1", index)
        self.assertIn("/releases/202701.1/", index)
        self.assertIn("https://api.example/openapi.json", index)
        self.assertIn(f"release={version}", index)
        self.assertIn("https://rr.example/mcp", index)
        self.assertIn("[WebMCP](https://rr.example/data/#webmcp)", index)
        for prefix in ("", "/releases/" + version.split("-beta.")[0]):
            view = site / prefix.lstrip("/")
            footer = (view / "index.html").read_text().split("<footer>")[1]
            self.assertIn(f'href="{prefix}/data/#webmcp">WebMCP</a>', footer)
            self.assertIn('id="webmcp"', (view / "data/index.html").read_text())
            docs = (view / "data.md").read_text().split("## WebMCP")[1]
            for tool in (
                "search_risks",
                "get_record",
                "relationships",
                "editions",
                "get_node",
            ):
                self.assertIn(f"`{tool}`", docs)
        paths = set(re.findall(r"\]\(https://rr\.example/([^)]*)\)", index))
        for path in (
            "index.md",
            "browse.md",
            "frameworks.md",
            "spec.md",
            "methodology.md",
            "boundaries.md",
            "decisions.md",
            "data.md",
            "use.md",
            "use/walkthrough.md",
            "use/faq.md",
            "use/licensing.md",
            "releases.md",
            "R-1000.md",
            "R-4000.md",
            "R-1110.001.md",
            "releases/202701.1/R-1110.001.md",
            f"data/{version}/registry.md",
            f"data/{version}/risks.csv",
            f"data/{version}/relationships.csv",
            f"data/{version}/manifest.json",
            "llms-full.txt",
        ):
            self.assertIn(path, paths)
        for path in paths - {"mcp", "data/#webmcp"}:
            self.assertTrue((site / path).is_file(), path)

    def test_full_text_includes_guidance_and_registry_once_with_crosswalk_links(self):
        site = self.render("202703.1", quotes=True)
        full = (site / "llms-full.txt").read_text()
        self.assertIn("https://rr.example/releases/202703.1/browse.md", full)
        self.assertIn("https://rr.example/releases/202703.1/frameworks.md", full)
        for passage in (
            "Review independently.",
            "Classify the risk.",
            "Separate distinct subjects.",
        ):
            self.assertEqual(full.count(passage), 1)
        self.assertTrue(full.endswith((site / "data/202703.1/registry.md").read_text()))
        for passage in (
            CLAIM_QUOTE,
            LINK_QUOTE,
            "<script>",
            "](javascript:",
            "registry/releases/tag/v",
        ):
            self.assertNotIn(passage, full)
