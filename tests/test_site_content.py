"""Site copy belongs to the build, separate from the published definitions."""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_site import SEARCH, make_release

from rrsite.content import SiteCopy


class TestCopy(unittest.TestCase):
    def test_substitutes_data_as_text_after_markdown(self):
        copy = SiteCopy(
            "# Home\n\n## home.intro\n\n**{{ name }}** [Browse]({{ url }})\n\n"
            "## home.steps\n\n1. Read\n2. Compare\n"
        )
        self.assertEqual(
            copy.inline("home.intro", name="*A* <B>", url="/browse?a=b&c=d"),
            '<strong>*A* &lt;B&gt;</strong> <a href="/browse?a=b&amp;c=d">Browse</a>',
        )
        self.assertIn("<li>Compare</li>", copy.block("home.steps"))
        with self.assertRaisesRegex(ValueError, "home.steps"):
            copy.inline("home.steps")
        with self.assertRaisesRegex(ValueError, "url"):
            copy.inline("home.intro", name="A", url="javascript:alert(1)")

    def test_build_errors_identify_the_entry(self):
        with self.assertRaisesRegex(ValueError, "home.lead"):
            SiteCopy("## home.lead\nOne\n## home.lead\nTwo")
        with self.assertRaisesRegex(ValueError, "blank"):
            SiteCopy("## blank\n")
        with self.assertRaisesRegex(ValueError, "invalid"):
            SiteCopy("## invalid\n{{ item.name }}")
        copy = SiteCopy("## heading\nRelease {{ version }}")
        with self.assertRaisesRegex(ValueError, "missing"):
            copy.text("missing")
        with self.assertRaisesRegex(ValueError, "version"):
            copy.text("heading")

    def test_editing_one_file_updates_both_views_without_changing_the_release(self):
        src = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(src / "rrsite", root / "rrsite")
            shutil.copytree(SEARCH, root / "search")
            source = (src / "content.md").read_text(encoding="utf-8")
            for key, value in {
                "nav.frameworks": "Sources & mappings",
                "home.frameworks.link": "Compare sources",
                "js.copied": "Citation copied!",
                "spec.expansion": "An **editorial** note.",
                "record.concern": "Why it matters",
            }.items():
                source, n = re.subn(
                    rf"(?ms)^## {re.escape(key)}\n.*?(?=^#|\Z)",
                    f"## {key}\n\n{value}\n\n",
                    source,
                )
                self.assertEqual(n, 1, key)
            (root / "content.md").write_text(source, encoding="utf-8")
            pin = make_release(root / "input")
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "rrsite",
                    "build",
                    "--release",
                    "input",
                    "--manifest-sha256",
                    pin,
                    "--origin",
                    "https://rr.example",
                    "--api-origin",
                    "https://api.example",
                    "--output",
                    "www",
                ],
                cwd=root,
                check=True,
                stdout=subprocess.PIPE,
            )
            site = root / "www"
            script = (site / "releases/202612.0/assets/registry.js").read_text()
            self.assertIn("Citation copied!", script)
            self.assertNotIn("/* site messages */", script)
            self.assertIn("Compare sources", (site / "index.html").read_text())
            self.assertIn("Compare sources", (site / "index.md").read_text())
            for view in (site, site / "releases/202612.0"):
                markup = (view / "frameworks/index.html").read_text()
                self.assertIn('aria-current="page"', markup)
                self.assertIn("Sources &amp; mappings", markup)
                self.assertIn("1 framework edition.", markup)
                self.assertIn(
                    "An <strong>editorial</strong> note.",
                    (view / "spec.html").read_text(),
                )
                self.assertIn("Why it matters", (view / "R-1110.001.html").read_text())
                self.assertIn("An **editorial** note.", (view / "spec.md").read_text())
                self.assertIn(
                    "**Why it matters**", (view / "R-1110.001.md").read_text()
                )
            for name in (
                "guidance/rules.md",
                "core.json",
                "crosswalks/owasp_llm_2025/edition.json",
            ):
                self.assertEqual(
                    (root / "input" / name).read_bytes(),
                    (site / "data/202612.0" / name).read_bytes(),
                )
            self.assertFalse(list(site.rglob("content.md")))
