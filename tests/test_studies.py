"""Corpus studies validate structure before gating and keep third-party tables out of core Dataset metadata."""

import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from test_site import SEARCH, References, make_release

from rrsite.studies import RR_ID, load_studies

SAMPLE_STUDY_MD = """# Sample study

## slug

sample-study

## title

Sample Corpus Study

## short_title

Sample Study

## published

2026-12-21

## baseline_release

202611.0

## evaluated_release

202611.1

## license_url

https://creativecommons.org/licenses/by/4.0/

## license_label

CC BY 4.0

## expected_totals

risks=10 mitigations=6 combinations=18 adjudications=2 sources=1

## required_records

R-1110.001

## source_links

Sample Risks | https://example.org/risks
Sample Mitigations | https://example.org/mitigations

## intro

A concise summary of the sample corpus study.

## why_study

Explains why a literature observatory is evaluated separately from a single standard.

## methodology

Describes the multi-family discovery screen and primary-source verification.

## screening_intro

Summary of the discovery screen.

## screening_rows

Covered in discovery screen | 7 | 4 | Matched existing leaves.
Outside registry scope | 3 | 2 | Macro-policy items outside Rule 3.

## screening_caveat

Discovery screen counts are not row-adjudicated crosswalk claims.

## highlight.first

Independent extracts can expose the same boundary.

## case.first

When do two records converge on one control?

Both point to the instruction boundary in `R-1110.001`.

## records.first

R-1110.001
R-4110.001

## bridging

Compares category joins with causal edges.

## correspondence_rows

Shared risk | 1

## adjudications_intro

Summary of dispositions.

## subdomains_intro

Summary of subdomain counts.

## sources_intro

Summary of shared publications.

## attribution

Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
"""

SAMPLE_ADJUDICATIONS = (
    "case_id,outcome,risk_id,mit_risk_ids,mit_mitigation_ids,primary_sources,summary\n"
    "A,minted,R-1110.001,01.01,A0001_Sample2025,Sample et al. (2025),Separates instruction channel from R-4110.001.\n"
    "R1,held,,,A0002_Sample2025,Sample et al. (2025),Held pending stronger operational evidence.\n"
)

SAMPLE_SUBDOMAINS = (
    "code,risk_label,mitigation_label,risks,mitigations,combinations\n"
    ",,,0,2,\n"
    "1.1,Sample risk subdomain,Sample mitigation subdomain,6,3,18\n"
    "7.5,Welfare,,4,0,0\n"
    "1.X,Residual,Residual,0,1,\n"
)

SAMPLE_SOURCES = (
    "mitigation_ref,risk_ref,status,basis,mitigation_title,risk_title\n"
    "Sample2025,Sample2025,shared,title+doi,Sample Framework,Sample Framework\n"
)


def write_sample_study(directory: Path):
    folder = directory / "sample-study"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "study.md").write_text(SAMPLE_STUDY_MD, encoding="utf-8")
    (folder / "adjudications.csv").write_text(SAMPLE_ADJUDICATIONS, encoding="utf-8")
    (folder / "subdomains.csv").write_text(SAMPLE_SUBDOMAINS, encoding="utf-8")
    (folder / "sources.csv").write_text(SAMPLE_SOURCES, encoding="utf-8")
    return folder


class StudyLoaderTests(unittest.TestCase):
    def test_published_mit_study_loads_and_validates_totals_and_records(self):
        repo_studies = Path(__file__).resolve().parents[1] / "studies"
        referenced = set()
        for path in (repo_studies / "mit-ai-risk-initiative").iterdir():
            referenced.update(RR_ID.findall(path.read_text(encoding="utf-8")))
        stub_rr = SimpleNamespace(
            records={uid: {"name": f"Title for {uid}"} for uid in referenced}
        )
        (study,) = load_studies(repo_studies, stub_rr)
        self.assertEqual(study["slug"], "mit-ai-risk-initiative")
        self.assertEqual(study["baseline_release"], "202701.1-beta.02")
        self.assertEqual(study["evaluated_release"], "202701.1-beta.03")
        self.assertEqual(study["license_label"], "CC BY 4.0")
        self.assertEqual(
            study["totals"],
            {
                "risks": 3400,
                "mitigations": 2206,
                "combinations": 318052,
                "adjudications": 18,
                "sources": 15,
            },
        )
        self.assertEqual(
            study["counts"],
            {"minted": 10, "revised": 5, "held": 2, "closed": 1},
        )
        self.assertEqual(len(study["subdomains"]), 33)
        pairs = [row["pairs"] for row in study["correspondence_rows"]]
        self.assertEqual(sum(pairs[:-1]), pairs[-1])
        self.assertEqual(pairs[-1], 7327)
        for decision in study["adjudications"]:
            for ref in decision["references"]:
                self.assertTrue(ref["url"].startswith("https://"))
        self.assertEqual(
            sum(1 for row in study["sources"] if row["status"] == "shared"), 12
        )

    def test_omits_study_when_directory_or_required_records_are_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(
                load_studies(root / "missing", SimpleNamespace(records={})), []
            )
            write_sample_study(root / "studies")
            self.assertEqual(
                load_studies(
                    root / "studies",
                    SimpleNamespace(records={"R-4110.001": {"name": "Only harm"}}),
                ),
                [],
            )

    def test_structural_errors_fail_before_release_gate_and_unknown_ids_fail_after_gate(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            studies = Path(tmp) / "studies"
            folder = write_sample_study(studies)
            empty_rr = SimpleNamespace(records={})

            # Even when required_records are absent from rr.records, malformed CSV totals fail immediately.
            (folder / "subdomains.csv").write_text(
                SAMPLE_SUBDOMAINS.replace(",6,3,18", ",99,3,18"), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "subdomains.csv sums"):
                load_studies(studies, empty_rr)

            # Restore subdomains.csv and add two unknown post-gate IDs to verify both are reported together.
            (folder / "subdomains.csv").write_text(SAMPLE_SUBDOMAINS, encoding="utf-8")
            (folder / "study.md").write_text(
                SAMPLE_STUDY_MD + "\nSee R-9999.001 and R-8888.002.\n",
                encoding="utf-8",
            )
            partial_rr = SimpleNamespace(
                records={
                    "R-1110.001": {"name": "Example instruction override"},
                    "R-4110.001": {"name": "Example injury"},
                }
            )
            with self.assertRaisesRegex(ValueError, "R-8888.002, R-9999.001"):
                load_studies(studies, partial_rr)

    def test_cli_build_renders_study_pages_subnav_downloads_and_metadata(self):
        src = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(src / "rrsite", root / "rrsite")
            shutil.copytree(SEARCH, root / "search")
            shutil.copyfile(src / "content.md", root / "content.md")
            write_sample_study(root / "studies")
            pin = make_release(
                root / "input",
                permissions="# Additional permissions\n\nCommercial grant.\n",
            )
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
            version = "202612.0"
            data_dir = site / "data" / version / "studies/sample-study"
            self.assertTrue(
                (data_dir / "sample-study.pdf").read_bytes().startswith(b"%PDF")
            )
            for name in ("adjudications.csv", "subdomains.csv", "sources.csv"):
                raw = (data_dir / name).read_bytes()
                self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), name)
            with (data_dir / "adjudications.csv").open(
                encoding="utf-8-sig", newline=""
            ) as handle:
                adj_rows = list(csv.DictReader(handle))
            self.assertEqual(adj_rows[0]["evaluated_release"], "202611.1")
            self.assertEqual(adj_rows[0]["site_release"], version)
            self.assertEqual(adj_rows[0]["url"], "https://rr.example/R-1110.001")
            self.assertEqual(adj_rows[1]["url"], "")

            # Core Dataset JSON-LD must NOT absorb CC BY 4.0 study files under CC BY-NC 4.0.
            data_parser = References()
            data_parser.feed((site / "data/index.html").read_text())
            dist_urls = [
                item["contentUrl"]
                for item in data_parser.schema["mainEntity"]["distribution"]
            ]
            self.assertFalse(any("studies/" in url for url in dist_urls))

            for prefix in ("", "/releases/" + version.split("-beta.")[0]):
                view = site / prefix.lstrip("/")
                fw_html = (view / "frameworks/index.html").read_text()
                self.assertIn(
                    f'aria-current="page" href="{prefix}/frameworks/">Crosswalks</a>',
                    fw_html,
                )
                self.assertNotIn(
                    f'aria-current="page" href="{prefix}/studies/">Studies</a>',
                    fw_html,
                )
                ed_html = (view / "frameworks/owasp_llm_2025/index.html").read_text()
                self.assertIn(
                    f'aria-current="page" href="{prefix}/frameworks/">Crosswalks</a>',
                    ed_html,
                )
                idx_html = (view / "studies/index.html").read_text()
                self.assertIn(
                    f'aria-current="page" href="{prefix}/studies/">Studies</a>',
                    idx_html,
                )
                study_html = (view / "studies/sample-study/index.html").read_text()
                self.assertIn(
                    f'aria-current="page" href="{prefix}/studies/">Studies</a>',
                    study_html,
                )
                self.assertIn(f'href="{prefix}/R-4110.001">R-4110.001</a>', study_html)
                self.assertIn('download="sample-study.pdf"', study_html)
                study_parser = References()
                study_parser.feed(study_html)
                entity = study_parser.schema["mainEntity"]
                self.assertEqual(entity["@type"], "ScholarlyArticle")
                self.assertEqual(
                    entity["license"],
                    "https://creativecommons.org/licenses/by/4.0/",
                )
                self.assertEqual(len(entity["isBasedOn"]), 2)
                study_md = (view / "studies/sample-study.md").read_text()
                self.assertIn(
                    "### When do two records converge on one control?", study_md
                )
                data_html = (view / "data/index.html").read_text()
                report = "/studies/sample-study/sample-study.pdf"
                self.assertEqual(
                    (site / report[1:]).read_bytes(),
                    (data_dir / "sample-study.pdf").read_bytes(),
                )
                links = json.loads((view / "studies/sample-study.json").read_bytes())[
                    "downloads"
                ]
                self.assertEqual(links["pdf"], report)
                for key in ("adjudications", "sources", "subdomains"):
                    self.assertEqual(
                        links[key],
                        f"https://raw.githubusercontent.com/riskregistry-ai/site/main/studies/sample-study/{key}.csv",
                    )
                for url in links.values():
                    for page in (idx_html, study_html, data_html):
                        self.assertIn(f'href="{url}"', page)
                    self.assertIn(url, study_md)

            llms = (site / "llms.txt").read_text()
            self.assertIn("https://rr.example/studies.md", llms)
            self.assertIn("https://rr.example/studies/sample-study.md", llms)
            full = (site / "llms-full.txt").read_text()
            self.assertEqual(full.count("# Sample Corpus Study"), 1)
            self.assertTrue(
                full.endswith((site / f"data/{version}/registry.md").read_text())
            )


@unittest.skipUnless(os.environ.get("RR_SITE_ROOT"), "Requires an assembled registry")
class PublishedStudyTests(unittest.TestCase):
    def test_mit_study_pages_metadata_and_downloads(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        version = json.loads((root / "search-index.json").read_bytes())["release"]
        route = "/studies/mit-ai-risk-initiative"
        self.assertIn(route + ".md)", (root / "llms.txt").read_text())
        self.assertIn(route + "</loc>", (root / "sitemap.xml").read_text())
        study_data_dir = root / "data" / version / "studies/mit-ai-risk-initiative"
        self.assertTrue(
            (study_data_dir / "mit-ai-risk-initiative.pdf")
            .read_bytes()
            .startswith(b"%PDF")
        )
        for name, expected_rows in (
            ("adjudications.csv", 18),
            ("subdomains.csv", 33),
            ("sources.csv", 15),
        ):
            with (study_data_dir / name).open(
                encoding="utf-8-sig", newline=""
            ) as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), expected_rows, name)
            if name == "adjudications.csv":
                citations = {url for row in rows for url in row["source_urls"].split()}
                self.assertTrue(all(row["source_urls"] for row in rows))

        for prefix in ("", "/releases/" + version.split("-beta.")[0]):
            view = root / prefix.lstrip("/")
            html = (view / "studies/mit-ai-risk-initiative/index.html").read_text()
            md = (view / "studies/mit-ai-risk-initiative.md").read_text()
            payload = json.loads(
                (view / "studies/mit-ai-risk-initiative.json").read_bytes()
            )
            links = payload["downloads"]
            self.assertEqual(links["pdf"], route + "/mit-ai-risk-initiative.pdf")
            self.assertEqual(
                (root / links["pdf"][1:]).read_bytes(),
                (study_data_dir / "mit-ai-risk-initiative.pdf").read_bytes(),
            )
            for key in ("adjudications", "sources", "subdomains"):
                self.assertRegex(
                    links[key],
                    r"^https://raw\.githubusercontent\.com/riskregistry-ai/site/(?:main|[a-f0-9]{40})/studies/mit-ai-risk-initiative/"
                    + key
                    + r"\.csv$",
                )
            for document in (html, md):
                for count in ("387", "172", "7,327", "2,871", "3,332"):
                    self.assertIn(count, document)
                for citation in citations:
                    self.assertIn(citation, document)
            self.assertEqual(payload["evaluated_release"], "202701.1-beta.03")
            self.assertEqual(payload["license_label"], "CC BY 4.0")
            self.assertIn(
                "cf9a31c937841197dd1514fd4a3edd87bad14513bfd90c7a0bf4aa4edab36874",
                html,
            )
            self.assertIn(
                "6185b0edb0d60451040728d825241f4825a4fbc0e46fd7853e46dc72bfbb170f",
                html,
            )
            for rid in ("R-2120.003", "R-2110.008", "R-3210.019", "R-2150.003"):
                self.assertIn(f'href="{prefix}/{rid}"', html)
                self.assertIn(f"{prefix}/{rid}.md)", md)
            if prefix:
                self.assertIn(md.strip(), (root / "llms-full.txt").read_text())
