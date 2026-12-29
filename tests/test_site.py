"""Black-box tests of the public generator. No private repository or service required."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from rrquery.lookup import Lookup
from rrsite.catalog import Catalog, read_json
from rrsite.search import build_index

CLAIM_QUOTE = "Keep <script>literal</script> & R-1110.001 [...] **unchanged**."
LINK_QUOTE = "Keep <script>literal</script> & R-1110.001\n\nSecond paragraph."


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


SEARCH = Path(__file__).parent / "fixtures/search"


def make_index(release):
    catalog = Catalog(release, read_json(release / "manifest.json"))
    view = release.parents[1] / "releases" / catalog.version.split("-beta.")[0]
    view.mkdir(parents=True)
    (view / "search-index.json").write_text(json.dumps(build_index(catalog, SEARCH)))


def make_release(
    root,
    version="202612.0",
    *,
    include_edition=True,
    edition_keys=("owasp_llm_2025",),
    deprecated=False,
    secondary=False,
    quotes=False,
    permissions=None,
):
    """A small, independently authored example of the wire format."""
    root.mkdir()
    guidance = root / "guidance"
    guidance.mkdir()
    (guidance / "rules.md").write_text(
        "# Rules\n\n## Rule 1\n\nClassify the risk.\n\n### Worked boundary checks\n\nConsider R-1110.001."
        "\n\n<script>alert(1)</script>\n\n[x](javascript:alert(1))\n"
    )
    (guidance / "methodology.md").write_text("# Method\n\nReview independently.")
    (guidance / "decisions.md").write_text("# Decisions\n\nSeparate distinct subjects.")
    core = {
        "classes": [
            {"id": "1", "name": "Threats"},
            {"id": "2", "name": "Failure Modes"},
            {"id": "3", "name": "Governance Failures"},
            {"id": "4", "name": "Harms"},
        ],
        "domains": [
            {"id": "R-1100", "class_id": "1", "name": "Interface"},
            {"id": "R-4100", "class_id": "4", "name": "Safety"},
        ],
        "patterns": [
            {"id": "R-1110", "domain_id": "R-1100", "name": "Injection"},
            {"id": "R-4110", "domain_id": "R-4100", "name": "Injury"},
        ],
        "risks": [
            {
                "id": "R-1110.001",
                "name": "Example instruction override",
                "pattern_id": "R-1110",
                "control": "Input control",
                "object_of_control": "Instruction channel",
            },
            {
                "id": "R-4110.001",
                "name": "Example injury",
                "pattern_id": "R-4110",
                "protective_regime": "Example law",
                "protected_subject": "Physical safety",
            },
        ],
        "relationships": [
            {
                "source": "R-1110.001",
                "target": "R-4110.001",
                "relationship_type": "causes",
                "note": "A possible sequence.",
            }
        ],
    }
    for kind in ["classes", "domains", "patterns", "risks"]:
        for position, item in enumerate(core[kind], 1):
            item.update(
                description="Example description.",
                status="active",
                display_order=position,
                slug=item["id"].lower(),
            )
            if kind == "risks":
                item.update(
                    concern="Example concern.",
                    sequence=int(item["id"].split(".")[1]),
                    introduced_in="202701.1" if version >= "202701.1" else "202601.0",
                    deprecated_in=None,
                )
            else:
                item["code"] = int(
                    item["id"]
                    if kind == "classes"
                    else item["id"][3]
                    if kind == "domains"
                    else item["id"][-2:]
                )
    if deprecated:
        core["risks"].append(
            {
                **core["risks"][0],
                "id": "R-1110.002",
                "sequence": 2,
                "display_order": 3,
                "slug": "retired-example",
                "name": "Earlier instruction override",
                "status": "deprecated",
                "deprecated_in": version,
                "superseded_by": "R-1110.001",
            }
        )
    (root / "core.json").write_text(json.dumps(core))
    editions = []
    for key in edition_keys if include_edition else ():
        editions.append(key)
        edition = {
            "id": key,
            "name": "Sample framework",
            "revision": "1",
            "core": version,
            "url": "https://example.org/",
            "axis": "risk",
            "terms": "Example terms",
            "methodology": "Includes an example.",
            "nodes": [
                {
                    "id": "LLM01",
                    "name": "Example node",
                    "url": "https://example.org/LLM01",
                    "shape": "composite",
                    "axis": "risk",
                    "fit": "partial",
                    "claims": [
                        {
                            "id": "sample",
                            "kind": "covered",
                            "reason": "Example purpose",
                            "control": "Example obligation",
                            "object": "Illustration",
                        }
                    ],
                    "mappings": [
                        {
                            "risk_id": "R-1110.001",
                            "relation": "subset_of",
                            "basis": "direct",
                            "claims": ["sample"],
                            "secondary": False,
                            "rationale": "Substantive link <evidence>.",
                            "named_example": True,
                            "regions": {
                                "shared": [
                                    {
                                        "situation": "sample",
                                        "extent": "part",
                                        "text": "Shared case.",
                                    }
                                ],
                                "registry_only": [],
                                "upstream_only": [
                                    {
                                        "situation": "other",
                                        "extent": "part",
                                        "text": "Only here.",
                                        "covered_by": ["R-4110.001"],
                                    }
                                ],
                            },
                        }
                    ],
                    "dropped": [
                        {
                            "risk_id": "R-4110.001",
                            "rationale": "Different protected subject.",
                        }
                    ],
                }
            ],
        }
        if quotes:
            node = edition["nodes"][0]
            node["claims"][0].update(
                display_quote=CLAIM_QUOTE,
                sources=[
                    {"passage": "p1", "quote": span}
                    for span in CLAIM_QUOTE.split(" [...] ")
                ],
            )
            node["mappings"][0]["decision_card"] = {"display_quote": LINK_QUOTE}
        if secondary:
            direct = edition["nodes"][0]
            edition["axis"] = direct["axis"] = "control"
            mapping = direct["mappings"][0]
            mapping["secondary"] = True
            edition["nodes"].append(
                {
                    **direct,
                    "id": "E01",
                    "name": "Sample evidence",
                    "mappings": [
                        {
                            **mapping,
                            "basis": "evidence",
                            "evidences": {"parent": "LLM01", "situations": ["sample"]},
                            "relation": "related",
                            "regions": {
                                "registry_only": [],
                                "shared": [],
                                "upstream_only": [],
                            },
                        }
                    ],
                }
            )
        directory = root / "crosswalks" / key
        directory.mkdir(parents=True)
        (directory / "edition.json").write_text(json.dumps(edition))
    if permissions is not None:
        (root / "LICENSE.txt").write_text("Example licensing terms.")
        (root / "ADDITIONAL-PERMISSIONS.md").write_text(permissions)
    with zipfile.ZipFile(root / "registry.zip", "w") as bundle:
        bundle.write(root / "core.json", "core.json")
    manifest = {
        "release": version,
        "date": "2026-12-14",
        "core": version,
        "editions": editions,
        "notes": "Local example.",
        "files": {
            p.relative_to(root).as_posix(): digest(p)
            for p in root.rglob("*")
            if p.is_file()
        },
    }
    (root / "manifest.json").write_text(json.dumps(manifest))
    return digest(root / "manifest.json")


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = []
        self.h1 = 0
        self.site = None
        self.canonical = None
        self.twin = None
        self.markdown = None
        self.title = ""
        self.meta = {}
        self.schema = None
        self.reading = None

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.reading = tag
        if tag == "script" and dict(attrs).get("type") == "application/ld+json":
            self.reading = tag
        if tag == "meta":
            info = dict(attrs)
            self.meta[info.get("property") or info.get("name")] = info.get("content")
        if tag == "h1":
            self.h1 += 1
        if tag == "link":
            info = dict(attrs)
            if info.get("rel") == "canonical":
                self.canonical = info["href"]
                self.site = urlsplit(info["href"]).netloc
            if info.get("type") == "application/json":
                self.twin = info["href"]
            if info.get("rel") == "alternate" and info.get("type") == "text/markdown":
                self.markdown = info["href"]
        for name, value in attrs:
            if name in {"href", "src", "action"} and value:
                self.links.append((tag, urlsplit(value)))
            if name == "id":
                self.ids.append(value)

    def handle_data(self, data):
        if self.reading == "title":
            self.title += data
        if self.reading == "script":
            self.schema = json.loads(data)

    def handle_endtag(self, tag):
        if self.reading == tag:
            self.reading = None


class TestSite(unittest.TestCase):
    maxDiff = 1500

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.release = self.root / "release"
        self.site = self.root / "site"

    def build(self, pin, *args, ok=True, search=SEARCH):
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "rrsite",
                "build",
                "--release",
                str(self.release),
                "--search-dir",
                str(search),
                "--output",
                str(self.site),
                "--origin",
                "https://rr.example",
                "--api-origin",
                "https://api.example",
                "--manifest-sha256",
                pin,
                *map(str, args),
            ],
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            check=False,
        )
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        else:
            self.assertNotEqual(proc.returncode, 0)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertFalse(self.site.exists())
        return proc

    def page(self, route):
        stem = self.site / route.lstrip("/")
        for p in (stem / "index.html", Path(f"{stem}.html")):
            if p.is_file():
                return p.read_text()
        self.fail(f"Missing {route}")

    def test_nist_landing(self):
        self.build(make_release(self.release, edition_keys=("nist_rmf", "nist_aml")))
        for prefix in ("", "/releases/202612.0"):
            route = prefix + "/frameworks/nist"
            page = self.page(route)
            self.assertIn(f'href="{route}"', self.page(prefix + "/frameworks"))
            stem = self.site / route.lstrip("/")
            markdown = stem.with_suffix(".md").read_text()
            payload = read_json(stem.with_suffix(".json"))
            self.assertEqual(
                [item["url"] for item in payload["editions"]],
                [prefix + "/frameworks/nist_rmf", prefix + "/frameworks/nist_aml"],
            )
            for key in ("nist_rmf", "nist_aml"):
                self.assertIn(f'href="{prefix}/frameworks/{key}/"', page)
                self.assertIn(f"https://rr.example{prefix}/frameworks/{key}.md", markdown)
        self.assertIn(
            "https://rr.example/frameworks/nist<", (self.site / "sitemap.xml").read_text()
        )

    def test_public_bundle(self):
        pin = make_release(self.release)
        (self.release / "internal.txt").write_text("private")
        self.build(pin)
        self.assertIn("Sample framework", self.page("/"))
        self.assertIn('id="q" type="search" maxlength="200"', self.page("/browse"))
        edition_page = self.page("/frameworks/owasp_llm_2025")
        self.assertIn('maxlength="200" id="find-node"', edition_page)
        self.assertLess(
            edition_page.index("Includes an example."),
            edition_page.index('class="coverage"'),
        )
        risk = self.page("/R-1110.001")
        for word in [
            "Input control",
            "Instruction channel",
            "Example description.",
            "Example concern.",
            "LLM01",
            "A possible sequence.",
            "https://rr.example/releases/202612.0/R-1110.001",
            "riskregistry:R-1110.001@202612.0",
        ]:
            self.assertIn(word, risk)
        harm = self.page("/R-4110.001")
        for word in (
            "Example law",
            "Protected subject",
            "Physical safety",
            "A possible sequence.",
        ):
            self.assertIn(word, harm)
        self.assertNotIn('class="chip secondary"', risk)
        self.assertNotIn("direct, secondary", (self.site / "R-1110.001.md").read_text())
        self.assertIn("R-1110.001", self.page("/R-1110"))
        self.assertIn("R-1100", self.page("/R-1000"))
        self.assertIn(
            "Substantive link &lt;evidence&gt;",
            self.page("/frameworks/owasp_llm_2025/LLM01/R-1110.001"),
        )
        self.assertIn(
            "Different protected subject.",
            self.page("/frameworks/owasp_llm_2025/LLM01"),
        )
        self.assertIn(
            "Shared case.", self.page("/frameworks/owasp_llm_2025/LLM01/R-1110.001")
        )
        self.assertIn(
            "/releases/202612.0/frameworks/owasp_llm_2025/LLM01",
            self.page("/releases/202612.0/R-1110.001"),
        )
        for suffix in ("", "/R-1110.001"):
            page = self.page("/frameworks/owasp_llm_2025/LLM01" + suffix)
            self.assertNotIn("Publisher’s wording", page)
            self.assertNotIn("<blockquote", page)
        self.assertIn("https://api.example/openapi.json", self.page("/data"))
        self.assertIn("https://rr.example/mcp", self.page("/data"))
        rules = self.page("/spec")
        self.assertIn("hexadecimal", rules)
        self.assertNotIn("hexadecimal", self.page("/methodology"))
        self.assertIn('href="#rule-1"', rules)
        self.assertNotIn("<script>alert(1)", rules)
        self.assertNotIn('href="javascript:', rules)
        self.assertEqual(
            json.loads((self.site / "R-1110.001.json").read_text())["id"], "R-1110.001"
        )
        self.assertTrue(
            (self.site / "data/202612.0/registry.pdf").read_bytes().startswith(b"%PDF")
        )
        self.assertIn(
            "Example concern.", (self.site / "data/202612.0/registry.md").read_text()
        )
        self.assertFalse(list(self.site.rglob("internal.txt")))
        self.assertIn("R-1110.001", (self.site / "search-index.json").read_text())
        for url in (
            "/browse",
            "/use",
            "/use/walkthrough",
            "/use/faq",
            "/use/licensing",
            "/spec",
            "/boundaries",
            "/methodology",
            "/decisions",
            "/releases",
            "/releases/202612.0",
            "/frameworks",
            "/404",
        ):
            self.assertIn("<h1", self.page(url))
        self.check_documents(self.site)
        if real := os.environ.get("RR_SITE_ROOT"):
            self.check_documents(Path(real))

    def test_preview_asset_version_tracks_search_edits(self):
        pin = make_release(self.release)
        search = self.root / "search"
        shutil.copytree(SEARCH, search)

        def asset_version(name):
            self.site = self.root / name
            self.build(pin, search=search)
            parser = References()
            parser.feed(self.page("/browse"))
            script = next(url for tag, url in parser.links if tag == "script")
            return parse_qs(script.query)["v"]

        before = asset_version("before")
        self.assertEqual(before, asset_version("unchanged"))
        hints = search / "R-1100/R-1110.json"
        data = read_json(hints)
        data["R-1110"]["synonyms"].append("prompt hijacking")
        hints.write_text(json.dumps(data))
        self.assertNotEqual(before, asset_version("edited"))

    def check_documents(self, root):
        """Inspect HTML, JSON, fragments and search targets in the assembled site."""
        paths = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
        self.assertIn("index.html", paths)
        self.assertIn("search-index.json", paths)

        def target(url):
            name = unquote(url).strip("/")
            options = (
                name,
                name + ".html",
                name + "/index.html" if name else "index.html",
            )
            for candidate in options:
                if candidate in paths:
                    return candidate
            self.fail(f"Missing static target {url}")

        index = read_json(root / "search-index.json")
        active = index["release"]
        lookup = Lookup(root, active, "https://riskregistry.ai")
        items = {item["id"]: item for item in index["records"]}
        data = root / "data" / active
        manifest = read_json(data / "manifest.json")
        self.assertEqual(manifest["release"], active)
        for name, expected in manifest["files"].items():
            self.assertEqual(digest(data / name), expected, name)
        self.assertTrue((data / "registry.md").stat().st_size)
        self.assertTrue((data / "registry.pdf").stat().st_size)
        for risk in read_json(data / "core.json")["risks"]:
            uid = risk["id"]
            page = read_json(root / f"{uid}.json")
            record = lookup.get_record(uid)
            self.assertEqual(page["release"], active)
            self.assertEqual(record["release"], active)
            for key in ("name", "description"):
                self.assertEqual(page[key], risk[key], uid)
                self.assertEqual(record[key], risk[key], uid)
                self.assertEqual(items[uid][key], risk[key], uid)

        anchors = {}
        fragments = {}
        current = []
        titles = {}
        for name in sorted(paths):
            if name.endswith(".json"):
                record = json.loads((root / name).read_bytes())
                if name.endswith("search-index.json"):
                    base = name.removesuffix("search-index.json")
                    for item in record["records"]:
                        target(base + item["url"].lstrip("/"))
                if isinstance(record, dict):
                    for link in record.get("links", []):
                        target(link["url"])
            elif name.endswith(".html"):
                parser = References()
                parser.feed((root / name).read_text())
                if name == "releases/index.html" or (
                    name != "404.html" and not name.startswith("releases/")
                ):
                    self.assertIsNotNone(parser.canonical, name)
                    current.append(parser.canonical)
                    title = parser.title.casefold()
                    self.assertNotIn(title, titles, (name, titles.get(title)))
                    titles[title] = name
                    self.assertTrue(parser.title.strip(), name)
                    self.assertTrue(parser.meta["description"].strip(), name)
                    self.assertEqual(parser.schema["url"], parser.canonical, name)
                    self.assertEqual(parser.meta["og:url"], parser.canonical, name)
                    self.assertEqual(parser.schema["name"], parser.title, name)
                    self.assertEqual(
                        parser.schema["description"], parser.meta["description"], name
                    )
                    for prefix in ("og:", "twitter:"):
                        self.assertEqual(
                            parser.meta[prefix + "title"], parser.title, name
                        )
                        self.assertEqual(
                            parser.meta[prefix + "description"],
                            parser.meta["description"],
                            name,
                        )
                        image = urlsplit(parser.meta[prefix + "image"])
                        self.assertEqual(image.netloc, parser.site, name)
                        target(image.path)
                self.assertEqual(parser.h1, 1, name)
                self.assertIsNotNone(parser.twin, name)
                self.assertTrue(target(parser.twin).endswith(".json"), name)
                if (
                    not name.startswith("releases/")
                    or name.startswith(f"releases/{active.split('-beta.')[0]}/")
                    or name == "releases/index.html"
                ):
                    self.assertIsNotNone(parser.markdown, name)
                    self.assertEqual(
                        target(parser.markdown),
                        target(parser.twin).removesuffix(".json") + ".md",
                    )
                self.assertEqual(len(parser.ids), len(set(parser.ids)), name)
                anchors[name] = set(parser.ids)
                for tag, url in parser.links:
                    if url.scheme == "mailto" or (
                        url.netloc and url.netloc != parser.site
                    ):
                        self.assertEqual(tag, "a", (name, url))
                        continue
                    self.assertTrue(
                        not url.path or url.path.startswith("/"), (name, url)
                    )
                    page = target(url.path) if url.path else name
                    if url.fragment:
                        fragments[(page, unquote(url.fragment))] = name
        for (page, anchor), source in fragments.items():
            self.assertIn(anchor, anchors.get(page, set()), (source, page, anchor))
        sitemap = ET.parse(root / "sitemap.xml").getroot()
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        self.assertEqual(sitemap.tag, ns + "urlset")
        locations = [node.text for node in sitemap.findall(f"{ns}url/{ns}loc")]
        self.assertEqual(locations, sorted(current))
        self.assertEqual(len(locations), len(set(locations)))

    def test_navigable_markdown_preserves_source_text_and_release(self):
        self.build(make_release(self.release, quotes=True, secondary=True))
        for prefix in ("", "/releases/202612.0"):
            base = "https://rr.example" + prefix
            view = self.site / prefix.lstrip("/")

            def document(path, view=view):
                return (view / (path + ".md")).read_text()

            risk = document("R-1110.001")
            node = "frameworks/owasp_llm_2025/LLM01"
            self.assertIn("riskregistry:R-1110.001@202612.0", risk)
            self.assertIn(f"({base}/R-1110.md)", risk)
            self.assertIn(f"({base}/R-4110.001.md)", risk)
            self.assertIn(f"({base}/R-1110.001.md)", document("R-1110"))
            self.assertIn(f"({base}/{node}.md)", risk)
            self.assertIn(f"({base}/{node}/R-1110.001.md)", risk)
            self.assertIn(f"({base}/{node}.md)", document("frameworks/owasp_llm_2025"))
            self.assertIn(f"({base}/{node}/R-1110.001.md)", document(node))
            self.assertIn(CLAIM_QUOTE, document(node))
            decision = document(node + "/R-1110.001")
            self.assertIn(LINK_QUOTE, decision)
            self.assertIn("Shared case.", decision)
            self.assertIn("Only here.", decision)
            self.assertIn(f"({base}/R-4110.001.md)", decision)
            self.assertIn("Review independently.", document("methodology"))
            self.assertIn("Consider R-1110.001.", document("boundaries"))
            self.assertIn(
                "Of the 2 patterns, 0 contain at least two risks.",
                document("boundaries"),
            )
            self.assertIn(f"({base}/R-1110.001.md)", document("browse"))
            self.assertIn("https://api.example/openapi.json", document("data"))
            self.assertNotIn("<button", document("browse"))
            self.assertIn("Example law", document("R-4110.001"))

    def test_public_beta_notes_counts_and_api_examples(self):
        version = "202701.1-beta.02"
        make_release(self.release, version)
        core = read_json(self.release / "core.json")
        core["domains"].append({**core["domains"][0], "id": "R-1900", "name": "Misc"})
        core["risks"][0]["introduced_in"] = "202601.0"
        (self.release / "core.json").write_text(json.dumps(core))
        path = self.release / "manifest.json"
        manifest = read_json(path)
        manifest["notes"] = "Local preview with revised crosswalk coverage."
        manifest["files"]["core.json"] = digest(self.release / "core.json")
        path.write_text(json.dumps(manifest))
        self.build(digest(path))
        archive = "/releases/" + version.split("-beta.")[0]
        for route in ("/", archive):
            self.assertIn("2 populated domains", self.page(route))
        self.assertIn("This beta revises crosswalk coverage", self.page(archive))
        self.assertNotIn(
            "Local preview",
            (
                self.site / "releases" / version.split("-beta.")[0] / "index.md"
            ).read_text(),
        )
        self.assertEqual(
            read_json(self.site / "data" / version / "manifest.json"), manifest
        )
        self.assertIn("Introduced", self.page("/R-4110.001"))
        self.assertNotIn("Introduced", self.page("/R-1110.001"))
        self.assertNotIn("202601.0", (self.site / "R-1110.001.md").read_text())
        for base in ("", archive):
            page = self.page(base + "/data")
            parser = References()
            parser.feed(page)
            requests = [url for _, url in parser.links if url.path.startswith("/v1/")]
            self.assertEqual(len(requests), 8)
            for url in requests:
                self.assertEqual(url.netloc, "api.example")
                self.assertIn(">" + escape(url.geturl()) + "</a>", page)

    def test_correction_form_carries_the_release_and_page_in_both_formats(self):
        version = "202701.1-beta.01"
        self.build(make_release(self.release, version))
        form = "https://github.com/riskregistry-ai/registry/issues/new"
        for prefix in ("", "/releases/" + version.split("-beta.")[0]):
            for route, record in (
                ("/use/licensing", None),
                ("/use/faq", None),
                ("/R-1000", "R-1000"),
                ("/R-1110.001", "R-1110.001"),
                ("/frameworks/owasp_llm_2025", "owasp_llm_2025"),
                ("/frameworks/owasp_llm_2025/LLM01", "owasp_llm_2025 / LLM01"),
                (
                    "/frameworks/owasp_llm_2025/LLM01/R-1110.001",
                    "owasp_llm_2025 / LLM01 / R-1110.001",
                ),
                ("/spec", "Identifier scheme and rules"),
            ):
                path = prefix + route
                parser = References()
                parser.feed(self.page(path))
                forms = [
                    url
                    for tag, url in parser.links
                    if tag == "a" and url.geturl().split("?")[0] == form
                ]
                self.assertTrue(forms, path)
                expected = {"template": ["correction.yml"], "release": [version]}
                if record:
                    expected["record"] = [record]
                for url in forms:
                    self.assertEqual(parse_qs(url.query), expected, path)
                    self.assertIn(
                        f"({url.geturl()})",
                        (self.site / (path.lstrip("/") + ".md")).read_text(),
                    )
            self.assertFalse((self.site / prefix.lstrip("/") / "proposal.md").exists())
            page = self.page(prefix + "/use/licensing")
            self.assertNotIn("Download proposal template", page)
            self.assertIn("https://creativecommons.org/publicdomain/zero/1.0/", page)

    def test_project_pages_and_proposal_forms(self):
        version = "202701.1-beta.02"
        self.build(make_release(self.release, version))
        for prefix in ("", "/releases/" + version.split("-beta.")[0]):
            root = self.site / prefix.lstrip("/")
            home = self.page(prefix + "/")
            for name in ("about", "governance", "help"):
                with self.subTest(prefix=prefix, name=name):
                    path = f"{prefix}/{name}"
                    page = self.page(path)
                    self.assertIn(f'href="{path}/"', home)
                    self.assertIn(f'aria-current="page" href="{path}/"', page)
                    self.assertIn(f"/{name}.md", (self.site / "llms.txt").read_text())
                    data = read_json(root / (name + ".json"))
                    self.assertEqual(data["release"], version)
                    md = (root / (name + ".md")).read_text()
                    self.assertIn(data["title"], md)
                    for part in data["sections"]:
                        self.assertIn(part["title"], md)
                        self.assertIn(f'id="{part["id"]}"', page)
            about = self.page(prefix + "/about")
            self.assertIn("Van Lindberg", about)
            self.assertIn("primary author", about)
            self.assertIn("https://modelmonster.ai/", about)
            self.assertIn("https://processmechanics.com/", about)
            self.assertIn("on the same terms", about)
            self.assertIn("CONTRIBUTORS.md", about)
            governance = (root / "governance.md").read_text()
            self.assertIn("Draft charter", governance)
            self.assertIn("is forming", governance)
            self.assertIn("three of five", governance)
            self.assertIn("nonvoting", governance)
            self.assertIn(f"{prefix}/governance/#charter", about)
            help_page = self.page(prefix + "/help")
            self.assertIn(
                "https://github.com/riskregistry-ai/site/issues/new", help_page
            )
            self.assertIn(
                "https://creativecommons.org/publicdomain/zero/1.0/", help_page
            )
            self.assertIn(f"{prefix}/help/", self.page(prefix + "/use/licensing"))
            parser = References()
            parser.feed(help_page)
            forms = [
                url
                for tag, url in parser.links
                if tag == "a" and url.path == "/riskregistry-ai/registry/issues/new"
            ]
            self.assertCountEqual(
                [parse_qs(url.query) for url in forms],
                [
                    {"template": [f"{name}.yml"], "release": [version]}
                    for name in ("correction", "proposal", "crosswalk")
                ],
            )
            md = (root / "help.md").read_text()
            for document in (help_page, md, (root / "help.json").read_text()):
                self.assertIn("van(at)riskregistry.ai", document)
                self.assertNotIn("van@riskregistry.ai", document)
                self.assertNotIn("mailto:van", document)
            for url in forms:
                self.assertIn(f"({url.geturl()})", md)
        self.check_documents(self.site)

    def test_licensing_uses_the_selected_distribution(self):
        grant = "# Additional permissions\n\n## 1. Terms\n\nUnique **test clause**.\n\n<script>bad()</script>"
        self.build(make_release(self.release, permissions=grant))
        download = "/data/202612.0/ADDITIONAL-PERMISSIONS.md"
        self.assertEqual((self.site / download.lstrip("/")).read_text(), grant)
        for prefix in ("", "/releases/202612.0"):
            page = self.page(prefix + "/use/licensing")
            self.assertIn("<h1>Licensing</h1>", page)
            self.assertIn('id="additional-permissions"', page)
            self.assertIn('id="contribute"', page)
            self.assertIn("Unique <strong>test clause</strong>.", page)
            self.assertNotIn("<script>bad()", page)
            self.assertIn('href="' + download + '"', page)
            self.assertIn('href="/data/202612.0/LICENSE.txt"', page)
            self.assertNotIn("Publication and redistribution terms are pending", page)
            self.assertIn("What you want to do", page)
            markdown = (
                self.site / (prefix + "/use/licensing.md").lstrip("/")
            ).read_text()
            authors = "Van Lindberg and the AI Risk Registry Contributors"
            self.assertIn(f"<blockquote>{authors}. ", page)
            self.assertIn(f"> {authors}. ", markdown)
            governance = read_json(
                self.site / (prefix + "/governance.json").lstrip("/")
            )
            handoff = governance["intro"]
            self.assertIn("Until all five founding members are seated", handoff)
            for tier, fee in (
                ("Under $1M", "Free"),
                ("$1M to under $10M", "$2,000"),
                ("$10M to under $100M", "$5,000"),
                ("$100M to under $1B", "$10,000"),
                ("$1B and above", "$25,000"),
            ):
                self.assertIn(f"<td>{tier}</td>\n<td>{fee}</td>", page)
                self.assertIn(f"| {tier} | {fee} |", markdown)
            for document in (page, markdown):
                self.assertIn(f"credit {authors}.", document)
                self.assertIn(handoff, document)
                self.assertLess(
                    document.index("an ad-supported service"),
                    document.index("Do I need a commercial license?"),
                )
                self.assertIn("Three-year price guarantee", document)
                self.assertIn("Annual self-attestation", document)
                self.assertIn("No usage reporting", document)
                self.assertIn("Model Monster", document)
                self.assertIn("Van Lindberg", document)
                self.assertIn(
                    "The Editorial Board has no role in setting prices", document
                )
                self.assertIn("licensing(at)riskregistry.ai", document)
                self.assertNotIn("licensing@riskregistry.ai", document)
                self.assertNotIn("mailto:licensing", document)
            self.assertEqual(page.count("<td>No</td>"), 10)
            self.assertEqual(page.count("<td><strong>Yes</strong></td>"), 2)
            self.assertIn(
                'href="' + prefix + '/use/licensing"', self.page(prefix + "/data")
            )
            twin = read_json(self.site / (prefix + "/use/licensing.json").lstrip("/"))
            self.assertEqual(twin["additional_permissions"], download)
        self.check_documents(self.site)

    def test_beta_02_notice_is_omitted_only_from_the_page(self):
        version = "202701.1-beta.02"
        grant = (
            "# Additional permissions\n\n*Version 1.0*\n\n"
            "© 2026 [AI Risk Registry Contributors]"
            "(https://github.com/riskregistry-ai/registry/blob/main/CONTRIBUTORS.md)\n\n"
            "## 1. Terms\n\nOriginal grant."
        )
        self.build(make_release(self.release, version, permissions=grant))
        download = self.site / "data" / version / "ADDITIONAL-PERMISSIONS.md"
        self.assertEqual(download.read_text(), grant)
        for root in (self.site, self.site / "releases" / version.split("-beta.")[0]):
            for extension in ("html", "md"):
                page = (root / "use" / f"licensing.{extension}").read_text()
                self.assertNotIn("© 2026", page)
                self.assertIn("Original grant.", page)
                self.assertIn(
                    "Van Lindberg and the AI Risk Registry Contributors", page
                )

    def test_partial_license_does_not_render(self):
        make_release(self.release, permissions="# Additional permissions")
        manifest = self.release / "manifest.json"
        content = read_json(manifest)
        del content["files"]["LICENSE.txt"]
        manifest.write_text(json.dumps(content))
        self.assertIn(
            "Incomplete licensing files", self.build(digest(manifest), ok=False).stderr
        )

    def test_older_release_does_not_acquire_new_terms(self):
        pin = make_release(self.release)
        (self.release / "ADDITIONAL-PERMISSIONS.md").write_text("Unpublished words.")
        self.build(pin)
        page = self.page("/use/licensing")
        self.assertIn("Publication and redistribution terms are pending", page)
        self.assertNotIn("Three-year price guarantee", page)
        self.assertNotIn("Unpublished words.", page)
        self.assertNotIn("ADDITIONAL-PERMISSIONS.md", page)

    def test_deprecated_successor_is_one_id(self):
        self.build(make_release(self.release, deprecated=True))
        for base in ("", "/releases/202612.0"):
            page = self.page(base + "/R-1110.002")
            history = page.split("<h3>History</h3>", 1)[1].split("</section>", 1)[0]
            self.assertIn("Superseded by", history)
            self.assertEqual(history.count('href="' + base + '/R-1110.001"'), 1)
        self.assertEqual(
            read_json(self.site / "R-1110.002.json")["superseded_by"], "R-1110.001"
        )

    def test_publisher_quotations_are_plain_text_in_current_and_pinned_views(self):
        self.build(make_release(self.release, quotes=True, secondary=True))
        for base in ("", "/releases/202612.0"):
            for node in ("LLM01", "E01"):
                path = base + "/frameworks/owasp_llm_2025/" + node
                for suffix, quote in (("", CLAIM_QUOTE), ("/R-1110.001", LINK_QUOTE)):
                    with self.subTest(page=path + suffix):
                        page = self.page(path + suffix)
                        self.assertIn("Publisher’s wording", page)
                        expected = escape(quote)
                        self.assertIn(f"<blockquote>{expected}</blockquote>", page)
                        self.assertNotIn("<script>literal</script>", page)
                        data = read_json(
                            self.site / (path + suffix + ".json").lstrip("/")
                        )
                        record = data["decision_card"] if suffix else data["claims"][0]
                        self.assertEqual(record["display_quote"], quote)

    def test_secondary_is_independent_of_mapping_basis(self):
        self.build(make_release(self.release, secondary=True))
        for base in ("", "/releases/202612.0"):
            rid = "R-1110.001"
            root = self.site / base.strip("/")
            with self.subTest(surface="risk", base=base):
                self.assertEqual(
                    self.page(base + "/" + rid).count('class="chip secondary"'), 2
                )
            with self.subTest(surface="reverse JSON", base=base):
                links = read_json(root / (rid + ".json"))["links"]
                self.assertEqual(
                    [(m["basis"], m.get("secondary")) for m in links],
                    [("direct", True), ("evidence", True)],
                )
            for nid, basis in (("LLM01", "direct"), ("E01", "evidence")):
                with self.subTest(surface="node", node=nid, base=base):
                    node = base + "/frameworks/owasp_llm_2025/" + nid
                    self.assertIn('class="chip secondary">Secondary', self.page(node))
                with self.subTest(surface="mapping", node=nid, base=base):
                    mapping = self.page(node + "/" + rid)
                    self.assertIn('class="chip secondary">Secondary', mapping)
                    self.assertIn('class="chip ' + basis + '"', mapping)
                for document in (
                    root / (rid + ".md"),
                    self.site / "data/202612.0/registry.md",
                ):
                    with self.subTest(surface="Markdown", node=nid, file=document):
                        self.assertIn(basis + ", secondary", document.read_text())

    def test_partial_coverage_shows_direct_gaps_and_only_referenced_parent_parts(self):
        make_release(self.release, secondary=True)
        path = self.release / "crosswalks/owasp_llm_2025/edition.json"
        edition = read_json(path)
        parent, evidence = edition["nodes"]
        parent["claims"].extend(
            [
                {
                    "id": "sample.2",
                    "control": "Encrypted storage",
                    "kind": "uncovered",
                    "reason": "No matching risk.",
                },
                {
                    "id": "sample.3",
                    "control": "Unrelated requirement",
                    "kind": "excluded",
                    "reason": "Ordinary practice.",
                },
            ]
        )
        direct = parent["mappings"][0]
        direct["secondary"] = False
        case = direct["regions"]["upstream_only"][0]
        case.update(situation="sample", covered_by=["R-4110.001", "uncovered"])
        evidence["claims"] = [
            {
                "id": "proof",
                "kind": "covered",
                "evidences": ["sample", "sample.2"],
                "reason": "Configuration evidence.",
            }
        ]
        evidence["mappings"][0]["claims"] = ["proof"]
        path.write_text(json.dumps(edition))
        manifest = self.release / "manifest.json"
        data = read_json(manifest)
        data["files"][path.relative_to(self.release).as_posix()] = digest(path)
        manifest.write_text(json.dumps(data))
        self.build(digest(manifest))
        for prefix in ("", "/releases/202612.0"):
            folder = prefix + "/frameworks/owasp_llm_2025/"
            root = self.site / folder.lstrip("/")
            for name in ("E01/index.html", "E01.md"):
                body = (root / name).read_text()
                self.assertIn(folder + "LLM01/#claim-1", body)
                self.assertIn(folder + "LLM01/#claim-2", body)
                self.assertIn("Encrypted storage", body)
                self.assertIn("Uncovered", body)
                self.assertNotIn("Unrelated requirement", body)
            for name in ("LLM01/index.html", "LLM01.md"):
                body = (root / name).read_text()
                self.assertIn("Only here.", body)
                self.assertIn("Examples with a coverage gap", body)
                self.assertIn("What the registry does not cover", body)
                self.assertLess(
                    body.index("Only here."), body.index("What the registry covers")
                )
                self.assertIn("#claim-1", body)
            self.assertIn(
                'Part 1</strong><span class="chip partial">Partial',
                self.page(folder + "E01"),
            )
            self.assertEqual(
                read_json(root / "E01.json")["claims"][0]["kind"], "covered"
            )
            comparison = self.page(folder + "LLM01/R-1110.001")
            self.assertIn("Part remains uncovered", comparison)
            self.assertNotIn(", uncovered", comparison)

    def test_public_guidance_section_is_shared(self):
        make_release(self.release)
        catalog = Catalog(self.release, read_json(self.release / "manifest.json"))
        self.assertIn("Consider R-1110.001.", catalog.guides["boundaries"])
        self.assertNotIn("Classify the risk.", catalog.guides["boundaries"])

    def test_core_only_and_retained_releases(self):
        pin = make_release(self.release, "202612.1", include_edition=False)
        history = self.root / "old"
        (history / "data").mkdir(parents=True)
        make_release(history / "data" / "202612.0")
        self.build(pin, "--history", history)
        listing = self.page("/releases")
        self.assertIn("202701.1", listing)
        self.assertIn("(pending)", listing)
        self.assertNotIn("202612.0", listing)
        self.assertNotIn("/releases/202701.1/", listing)
        self.assertNotIn("202612.1", listing.split("<main", 1)[1])
        self.assertEqual(
            read_json(self.site / "releases.json"),
            {"current": None, "previous": [], "pending": "202701.1"},
        )
        self.assertIn(
            "Open current registry", self.page("/releases/202612.1/R-1110.001")
        )
        self.assertFalse((self.site / "frameworks" / "owasp_llm_2025").exists())
        for p in self.site.rglob("*.html"):
            self.assertNotIn("LLM01", p.read_text())
            self.assertNotIn("Sample framework", p.read_text())
        self.assertIn("Example law", self.page("/R-4110.001"))

    def test_official_release_history_excludes_previews(self):
        history = self.root / "old"
        (history / "data").mkdir(parents=True)
        for version in ("202612.5", "202701.1"):
            make_release(history / "data" / version, version)
        self.build(make_release(self.release, "202702.1"), "--history", history)
        listing = self.page("/releases")
        self.assertIn('href="/releases/202702.1/"', listing)
        self.assertIn('href="/releases/202701.1/"', listing)
        self.assertNotIn("202612.5", listing)
        self.assertNotIn("(pending)", listing)
        self.assertNotIn("2026-12-14", listing)
        self.assertEqual(
            read_json(self.site / "releases.json")["previous"],
            [{"release": "202701.1", "date": "2026-12-14"}],
        )

    def test_bad_pin_and_malformed_release(self):
        pin = make_release(self.release)
        self.assertIn("manifest", self.build("0" * 64, ok=False).stderr.lower())
        (self.release / "core.json").write_text("{")
        self.assertIn("core.json", self.build(pin, ok=False).stderr)
        manifest = json.loads((self.release / "manifest.json").read_text())
        manifest["files"]["core.json"] = digest(self.release / "core.json")
        (self.release / "manifest.json").write_text(json.dumps(manifest))
        self.assertIn(
            "core.json",
            self.build(digest(self.release / "manifest.json"), ok=False).stderr,
        )
        manifest["files"]["../outside"] = "0" * 64
        (self.release / "manifest.json").write_text(json.dumps(manifest))
        self.assertIn(
            "outside",
            self.build(digest(self.release / "manifest.json"), ok=False).stderr,
        )

    def test_referenced_rules_link_to_release_spec_anchors(self):
        make_release(self.release)
        (self.release / "guidance/rules.md").write_text(
            "# Rules\n\n## Rule 1: Scope\n\nClassify the risk under Rule 3.\n\n"
            "## Rule 3: AI specificity\n\nKeep general IT out.\n"
        )
        (self.release / "guidance/methodology.md").write_text(
            "# Method\n\nApply Rules 1 and 3, not `Rule 3`, SEC Rule 10b-5, Rule 15 or Rule 3.1.\n"
        )
        ed_path = self.release / "crosswalks/owasp_llm_2025/edition.json"
        edition = json.loads(ed_path.read_text())
        edition["methodology"] = "Excluded under Rule 3; see Rules 1, 3."
        edition["nodes"][0]["dropped"][0]["rationale"] = (
            "Different subject under Rule 3 and Rules 1 and 3."
        )
        ed_path.write_text(json.dumps(edition))
        manifest = json.loads((self.release / "manifest.json").read_text())
        for rel in (
            "guidance/rules.md",
            "guidance/methodology.md",
            "crosswalks/owasp_llm_2025/edition.json",
        ):
            manifest["files"][rel] = digest(self.release / rel)
        (self.release / "manifest.json").write_text(json.dumps(manifest))
        self.build(digest(self.release / "manifest.json"))

        spec_page = self.page("/spec")
        self.assertIn('<h2 id="rule-3-ai-specificity">Rule 3: AI specificity</h2>', spec_page)
        self.assertIn('href="#rule-3-ai-specificity">Rule 3</a>', spec_page)

        for prefix in ("", "/releases/202612.0"):
            r1 = f"{prefix}/spec#rule-1-scope"
            r3 = f"{prefix}/spec#rule-3-ai-specificity"
            ed_html = self.page(f"{prefix}/frameworks/owasp_llm_2025")
            self.assertIn(f'href="{r3}">Rule 3</a>', ed_html)
            self.assertIn(
                f'Rules <a href="{r1}">1</a>, <a href="{r3}">3</a>.',
                ed_html,
            )
            node_html = self.page(f"{prefix}/frameworks/owasp_llm_2025/LLM01")
            self.assertIn(
                f'under <a href="{r3}">Rule 3</a> and Rules <a href="{r1}">1</a> and <a href="{r3}">3</a>.',
                node_html,
            )
            method_html = self.page(f"{prefix}/methodology")
            self.assertIn(
                f'Apply Rules <a href="{r1}">1</a> and <a href="{r3}">3</a>',
                method_html,
            )
            self.assertIn("<code>Rule 3</code>", method_html)
            self.assertIn("SEC Rule 10b-5, Rule 15 or Rule 3.1.", method_html)
            faq_html = self.page(f"{prefix}/use/faq")
            self.assertIn(f'href="{r3}">Rule 3</a>', faq_html)

        ed_md = (self.site / "frameworks/owasp_llm_2025.md").read_text()
        self.assertIn(
            "[Rule 3](https://rr.example/spec#rule-3-ai-specificity)",
            ed_md,
        )
