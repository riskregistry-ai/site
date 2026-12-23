"""Site copy belongs to the build, separate from the published definitions."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_site import SEARCH, References, make_release

from rrsite.content import SiteCopy


class TestCopy(unittest.TestCase):
    @unittest.skipUnless(
        os.environ.get("RR_SITE_ROOT"), "Requires an assembled registry"
    )
    def test_every_editorial_entry_has_a_destination(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        src = Path(__file__).resolve().parents[1]
        copy = SiteCopy((src / "content.md").read_text())
        index = json.loads((root / "search-index.json").read_bytes())
        home = (root / "index.md").read_text()
        full = (root / "llms-full.txt").read_text()
        destinations = {
            json.loads(f.read_text())["pattern"]: f"topics/{f.stem}"
            for f in (src / "topics").glob("*.json")
        }
        for key, body in copy.entries.items():
            if not key.startswith(("topic.", "question.")):
                continue
            uid = "R-" + key.split(".")[1][1:].upper()
            if key.startswith("topic."):
                self.assertIn(f"[{body}](", home)
                self.assertIn(f"/{destinations.get(uid, uid)}.md)", home)
                continue
            question = body.splitlines()[0]
            self.assertTrue(question in full, f"Missing {key} in llms-full.txt")
            for view in (root, root / "releases" / index["release"].split("-beta.")[0]):
                self.assertIn(question, (view / f"{uid}.md").read_text(), key)

    @unittest.skipUnless(
        os.environ.get("RR_SITE_ROOT"), "Requires an assembled registry"
    )
    def test_walkthrough_uses_direct_mappings_from_the_opening_paragraph(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        version = json.loads((root / "search-index.json").read_bytes())["release"]
        node = "frameworks/nist_rmf/PLAYBOOK-MANAGE-4.1"
        if not (root / node).exists():
            self.skipTest("This release does not include the NIST Playbook")
        for view in (root, root / "releases" / version.split("-beta.")[0]):
            page = (view / "use/walkthrough.md").read_text()
            self.assertIn(f"{node}/#claim-1", page)
            for risk in ("R-3320.006", "R-3190.002", "R-3310.007"):
                self.assertIn(f"{node}/{risk}.md", page)
                mapping = (view / node / f"{risk}.md").read_text()
                self.assertIn("#claim-1)", mapping)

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
            path = root / "search/R-1100/R-1110.json"
            entries = json.loads(path.read_text())
            entries["R-1110.001"]["aliases"] = ["Direct prompt injection", "DPI"]
            path.write_text(json.dumps(entries))
            source = (src / "content.md").read_text(encoding="utf-8")
            source += "\n## question.r1110.example\n\nWhich risk applies?\n\nSee R-1110.001.\n"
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
            if shutil.which("node"):
                subprocess.run(
                    [
                        "node",
                        src / "tests/webmcp.cjs",
                        site / "releases/202612.0/assets/registry.js",
                    ],
                    check=True,
                )
            self.assertIn("Citation copied!", script)
            self.assertNotIn("/* site messages */", script)
            self.assertIn("Compare sources", (site / "index.html").read_text())
            self.assertIn("Compare sources", (site / "index.md").read_text())
            home = (site / "index.html").read_text()
            self.assertIn("vendor-neutral taxonomy", home)
            self.assertNotIn('href="/compare/', home)
            self.assertNotIn('href="/compare/', (site / "use/faq.html").read_text())
            self.assertIn("Search by risk, identifier or incident description", home)
            self.assertIn('href="/R-1110">Prompt injection</a>', home)
            self.assertNotIn('href="/R-1120"', home)
            full = (site / "llms-full.txt").read_text()
            self.assertIn("DPI", full)
            self.assertIn("Which risk applies?", full)
            for uid in ("R-1000", "R-1100", "R-1110", "R-1110.001"):
                self.assertEqual(full.count(f"# {uid} · "), 1, uid)
            for view in (site, site / "releases/202612.0"):
                prefix = "" if view == site else "/releases/202612.0"
                risk = (view / "R-1110.001.html").read_text()
                self.assertIn(
                    "Example instruction override (Direct Prompt Injection) · R-1110.001",
                    risk,
                )
                self.assertIn("<h1>Example instruction override</h1>", risk)
                parser = References()
                parser.feed(risk)
                term = parser.schema["mainEntity"]
                self.assertEqual(term["name"], "Example instruction override")
                self.assertEqual(
                    term["alternateName"], entries["R-1110.001"]["aliases"]
                )
                self.assertNotIn("instruction hijacking", risk)
                self.assertNotIn("bogus orders", risk)
                self.assertNotIn("DPI", (view / "R-1110.001.json").read_text())
                self.assertIn("DPI", (view / "R-1110.001.md").read_text())
                self.assertNotIn("Also known as", (view / "R-4110.001.md").read_text())
                pattern = (view / "R-1110.html").read_text()
                self.assertIn("Which risk applies?", pattern)
                self.assertIn(
                    f'See <a class="mono" href="{prefix}/R-1110.001"', pattern
                )
                self.assertIn(
                    f"See [R-1110.001](https://rr.example{prefix}/R-1110.001.md)",
                    (view / "R-1110.md").read_text(),
                )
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
