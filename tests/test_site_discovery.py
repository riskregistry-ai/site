"""Discovery documents describe the selected public release."""

import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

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

    def test_beta_is_identified_by_its_version_on_pages_and_by_date_in_the_manifest(
        self,
    ):
        version = "202701.1-beta.01"
        site = self.render(version)
        self.assertIn(
            "2026-12-14", (site / f"data/{version}/manifest.json").read_text()
        )
        for view in (site, site / "releases" / version):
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
        self.assertIn(f"riskregistry:R-1110.001@{version}", index)
        self.assertIn(f"registry/releases/tag/v{version}", index)
        self.assertIn("https://api.example/openapi.json", index)
        self.assertIn(f"release={version}", index)
        self.assertIn("https://rr.example/mcp", index)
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
            "use/faq.md",
            "use/licensing.md",
            "releases.md",
            "R-1000.md",
            "R-4000.md",
            "R-1110.001.md",
            f"releases/{version}/R-1110.001.md",
            f"data/{version}/registry.md",
            f"data/{version}/manifest.json",
            "llms-full.txt",
        ):
            self.assertIn(path, paths)
        for path in paths - {"mcp"}:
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
