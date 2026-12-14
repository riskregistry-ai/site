"""Black-box tests of the public generator. No private repository or service required."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_release(root, version="202612.0", *, include_edition=True):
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
        "classes": [{"id":"1","name":"Threats"}, {"id":"4","name":"Harms"}],
        "domains": [{"id":"R-1100","class_id":"1","name":"Interface"}, {"id":"R-4100","class_id":"4","name":"Safety"}],
        "patterns": [{"id":"R-1110","domain_id":"R-1100","name":"Injection"}, {"id":"R-4110","domain_id":"R-4100","name":"Injury"}],
        "risks": [
          {"id":"R-1110.001","name":"Example instruction override","pattern_id":"R-1110","control":"Input control","object_of_control":"Instruction channel"},
          {"id":"R-4110.001","name":"Example injury","pattern_id":"R-4110","protective_regime":"Example law","protected_subject":"Physical safety"},
        ],
        "relationships":[{"source":"R-1110.001","target":"R-4110.001","relationship_type":"causes","note":"A possible sequence."}],
    }
    for kind in ["classes","domains","patterns","risks"]:
        for item in core[kind]:
            item.update(description="Example description.",status="active",slug=item["id"].lower())
            if kind=="risks":
                item.update(concern="Example concern.",introduced_in="202601.0",deprecated_in=None)
    (root / "core.json").write_text(json.dumps(core))
    editions = []
    if include_edition:
        key = "owasp_llm_2025"
        editions.append(key)
        edition = {
            "id":key,"name":"Sample framework","revision":"1","core":version,
            "url":"https://example.org/","axis":"risk","terms":"Example terms","methodology":"Includes an example.",
            "nodes":[{"id":"LLM01","name":"Example node","url":"https://example.org/LLM01",
                "shape":"composite","axis":"risk","fit":"partial",
                "claims":[{"id":"sample","kind":"covered","reason":"Example purpose","control":"Example obligation","object":"Illustration"}],
                "mappings":[{"risk_id":"R-1110.001","relation":"subset_of","basis":"direct","claims":["sample"],"secondary":False,
                  "rationale":"Substantive link <evidence>.","named_example":True,
                  "regions":{"shared":[{"situation":"sample","extent":"part","text":"Shared case."}],
                             "registry_only":[],"upstream_only":[{"situation":"other","extent":"part","text":"Only here.","covered_by":["R-4110.001"]}]} }],
                "dropped":[{"risk_id":"R-4110.001","rationale":"Different protected subject."}]}],
        }
        directory = root / "crosswalks" / key
        directory.mkdir(parents=True)
        (directory / "edition.json").write_text(json.dumps(edition))
    with zipfile.ZipFile(root/"registry.zip","w") as bundle:
        bundle.write(root/"core.json","core.json")
    manifest = {
        "release":version,"date":"2026-12-14","core":version,"editions":editions,
        "notes":"Local example.","files":{p.relative_to(root).as_posix():digest(p) for p in root.rglob("*") if p.is_file()},
    }
    (root/"manifest.json").write_text(json.dumps(manifest))
    return digest(root/"manifest.json")


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = []
    def handle_starttag(self,tag,attrs):
        for name,value in attrs:
            if name in {"href","src","action"} and value:
                self.links.append(urlsplit(value))
            if name=="id":
                self.ids.append(value)


class TestSite(unittest.TestCase):
    maxDiff = 1500
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.release = self.root / "release"
        self.site = self.root / "site"

    def build(self, pin, *args, ok=True):
        proc = subprocess.run(
            [sys.executable,"-m","rrsite","build","--release",str(self.release),
             "--output",str(self.site),"--origin","https://rr.example","--api-origin","https://api.example","--manifest-sha256",pin,*map(str,args)],
            capture_output=True,text=True,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"},check=False,
        )
        if ok:
            self.assertEqual(proc.returncode,0,proc.stderr)
        else:
            self.assertNotEqual(proc.returncode,0)
            self.assertNotIn("Traceback",proc.stderr)
            self.assertFalse(self.site.exists())
        return proc

    def page(self,route):
        stem = self.site / route.lstrip("/")
        for p in (stem/"index.html", Path(f"{stem}.html")):
            if p.is_file():
                return p.read_text()
        self.fail(f"Missing {route}")

    def test_public_bundle(self):
        pin = make_release(self.release)
        (self.release / "internal.txt").write_text("private")
        self.build(pin)
        self.assertIn("Sample framework",self.page("/"))
        risk = self.page("/R-1110.001")
        for word in ["Input control","Instruction channel","Example description.","Example concern.","LLM01",
                     "A possible sequence.","https://rr.example/releases/202612.0/R-1110.001","riskregistry:R-1110.001@202612.0"]:
            self.assertIn(word,risk)
        harm = self.page("/R-4110.001")
        for word in ("Example law","Protected subject","Physical safety","A possible sequence."):
            self.assertIn(word,harm)
        self.assertIn("R-1110.001",self.page("/R-1110"))
        self.assertIn("R-1100",self.page("/R-1000"))
        self.assertIn("Substantive link &lt;evidence&gt;",self.page("/frameworks/owasp_llm_2025/LLM01/R-1110.001"))
        self.assertIn("Different protected subject.",self.page("/frameworks/owasp_llm_2025/LLM01"))
        self.assertIn("Shared case.",self.page("/frameworks/owasp_llm_2025/LLM01/R-1110.001"))
        self.assertIn("/releases/202612.0/frameworks/owasp_llm_2025/LLM01",self.page("/releases/202612.0/R-1110.001"))
        self.assertIn("https://api.example/openapi.json",self.page("/data"))
        self.assertIn("https://rr.example/mcp",self.page("/data"))
        rules = self.page("/spec")
        self.assertNotIn("<script>alert(1)",rules)
        self.assertNotIn('href="javascript:',rules)
        self.assertEqual(json.loads((self.site/"R-1110.001.json").read_text())["id"],"R-1110.001")
        self.assertTrue((self.site/"data/202612.0/registry.pdf").read_bytes().startswith(b"%PDF"))
        self.assertIn("Example concern.",(self.site/"data/202612.0/registry.md").read_text())
        self.assertFalse(list(self.site.rglob("internal.txt")))
        self.assertIn("R-1110.001",(self.site/"search-index.json").read_text())
        for url in ("/browse","/use","/use/faq","/use/licensing","/spec","/boundaries","/methodology","/decisions","/releases","/releases/202612.0","/frameworks","/404"):
            self.assertIn("<h1",self.page(url))
        for path in self.site.rglob("*.html"):
            parser=References()
            parser.feed(path.read_text())
            self.assertEqual(len(parser.ids),len(set(parser.ids)),path)
            for url in parser.links:
                if url.netloc or not url.path:
                    continue
                self.assertTrue(url.path.startswith("/"),(path,url))
                local = self.site/unquote(url.path.lstrip("/"))
                self.assertTrue(local.is_file() or (local/"index.html").is_file() or Path(f"{local}.html").is_file(),(path,url.path))

    def test_core_only_and_retained_releases(self):
        pin = make_release(self.release,"202612.1",include_edition=False)
        history = self.root/"old"
        (history/"data").mkdir(parents=True)
        make_release(history/"data"/"202612.0")
        self.build(pin,"--history",history)
        self.assertIn("202612.0",self.page("/releases"))
        self.assertFalse((self.site/"frameworks"/"owasp_llm_2025").exists())
        for p in self.site.rglob("*.html"):
            self.assertNotIn("LLM01",p.read_text())
            self.assertNotIn("Sample framework",p.read_text())
        self.assertIn("Example law",self.page("/R-4110.001"))

    def test_bad_pin_and_malformed_release(self):
        pin=make_release(self.release)
        self.assertIn("manifest",self.build("0"*64,ok=False).stderr.lower())
        (self.release/"core.json").write_text("{")
        self.assertIn("core.json",self.build(pin,ok=False).stderr)
        manifest=json.loads((self.release/"manifest.json").read_text())
        manifest["files"]["core.json"]=digest(self.release/"core.json")
        (self.release/"manifest.json").write_text(json.dumps(manifest))
        self.assertIn("core.json",self.build(digest(self.release/"manifest.json"),ok=False).stderr)
        manifest["files"]["../outside"]="0"*64
        (self.release/"manifest.json").write_text(json.dumps(manifest))
        self.assertIn("outside",self.build(digest(self.release/"manifest.json"),ok=False).stderr)
