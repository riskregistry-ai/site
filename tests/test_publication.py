"""Public release rehearsal. Only GitHub and Sigstore are replaced here."""

import json
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest.mock import patch

from test_site import SEARCH, References, digest, make_index, make_release

from rrquery.lookup import Lookup, Missing
from rrsite.catalog import read_json

BETA = "202701.1-beta.01"
GITHUB = "https://github.com/riskregistry-ai/registry/releases/tag/v" + BETA


class Publication(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.index = {}
        self.releases = []
        self.calls = []
        self.bad_signature = None
        self.run_command = subprocess.run
        self.output = self.root / "out"

    def data_release(self, version):
        """Small signed source with its own digest check, as for the real archive."""
        src = self.root / version
        make_release(src, version)
        verifier = src / "verify.py"
        verifier.write_text(
            "import hashlib,sys\nfrom pathlib import Path\n"
            "with Path(__file__).with_name('manifest.json').open('rb') as f:\n"
            "    assert hashlib.file_digest(f, 'sha256').hexdigest() == sys.argv[1]\n"
        )
        path = src / "manifest.json"
        info = read_json(path)
        info["files"]["verify.py"] = digest(verifier)
        path.write_text(json.dumps(info))
        self.index[version] = {"status": "available", "manifest_sha256": digest(path)}
        archive = self.root / f"registry-{version}.tar.gz"
        with tarfile.open(archive, "w:gz") as package:
            for child in src.iterdir():
                package.add(child, arcname=child.name)
        return archive

    def commands(self, cmd, **kwargs):
        """Exercise exact tag selection, filenames, issuer and signing identity."""
        args = list(map(str, cmd))
        self.calls.append(args)
        if args[:2] == ["gh", "api"]:
            if "--paginate" in args:
                self.assertIn("--slurp", args)
                self.assertIn("repos/riskregistry-ai/site/releases", args)
                value = [self.releases[:1], self.releases[1:]]
            else:
                self.assertIn(
                    "repos/riskregistry-ai/registry/contents/index.json?ref=main", args
                )
                self.assertIn("Accept: application/vnd.github.raw+json", args)
                value = {"releases": self.index}
            return subprocess.CompletedProcess(args, 0, json.dumps(value).encode())
        if args[:3] == ["gh", "release", "download"]:
            repo = args[args.index("--repo") + 1].split("/")[1]
            name = f"{repo}-{args[3][1:]}.tar.gz"
            self.assertIn(name, args)
            self.assertIn(name + ".sigstore.json", args)
            dest = Path(args[args.index("--dir") + 1])
            data = self.root / name
            (dest / name).write_bytes(data.read_bytes())
            (dest / (name + ".sigstore.json")).write_text(
                "wrong" if self.bad_signature == repo else digest(data)
            )
        elif args[:2] == ["cosign", "verify-blob"]:
            archive = Path(args[2])
            repo, version = archive.name.removesuffix(".tar.gz").split("-", 1)
            self.assertIn(
                f"https://github.com/riskregistry-ai/{repo}/.github/workflows/release.yml@refs/tags/v{version}",
                args,
            )
            self.assertIn("https://token.actions.githubusercontent.com", args)
            if Path(args[args.index("--bundle") + 1]).read_text() != digest(archive):
                raise subprocess.CalledProcessError(1, cmd)
        else:
            self.assertEqual(Path(args[2]).name, "verify.py")
            self.assertEqual(kwargs.get("env"), {})
            return self.run_command(cmd, **kwargs)
        return subprocess.CompletedProcess(args, 0)

    def build(self, version):
        from rrsite.release import package

        self.output = self.root / f"out-{version}"
        with (
            patch("subprocess.run", self.commands),
            patch("rrsite.build.SEARCH_DIR", SEARCH),
            patch("rrsite.embeddings.build_vectors"),
        ):
            package("v" + version, "a" * 40, self.output)
        archive = self.output / f"site-{version}.tar.gz"
        with tarfile.open(archive) as tar:
            self.assertEqual(
                {member.name.split("/")[0] for member in tar},
                {"bundle.json", "www", "service"},
            )
        archive.rename(self.root / archive.name)
        self.releases.append(
            {
                "tag_name": "v" + version,
                "draft": False,
                "prerelease": "-beta." in version,
            }
        )
        return self.output / "bundle" / "www"

    def test_beta_pending_and_citations(self):
        self.data_release(BETA)
        site = self.root / "site"
        self.run_command(
            [
                sys.executable,
                "-m",
                "rrsite",
                "build",
                "--release",
                self.root / BETA,
                "--search-dir",
                SEARCH,
                "--output",
                site,
                "--manifest-sha256",
                self.index[BETA]["manifest_sha256"],
                "--origin",
                "https://riskregistry.ai",
                "--api-origin",
                "https://api.riskregistry.ai",
            ],
            check=True,
            capture_output=True,
        )
        self.assertEqual(
            read_json(site / "releases.json"),
            {"current": BETA, "previous": [], "pending": "202701.1"},
        )
        listing = (site / "releases/index.html").read_text()
        self.assertIn('href="/releases/202701.1/"', listing)
        self.assertIn("Current beta", listing)
        self.assertIn("202701.1", listing)
        self.assertIn("(pending)", listing)
        self.assertIn("/releases/202701.1/", (site / "releases.md").read_text())
        self.assertNotIn("202601.0", (site / "R-1110.001.html").read_text())
        self.assertEqual(
            read_json(site / "R-1110.001.json")["introduced_in"], "202701.1"
        )
        for view in (site, site / "releases" / "202701.1"):
            node = view / "frameworks/owasp_llm_2025/LLM01"
            base = "https://riskregistry.ai/releases/202701.1/frameworks/owasp_llm_2025/LLM01/"
            for page, suffix in (
                (node / "index.html", ""),
                (node / "R-1110.001.html", "R-1110.001"),
            ):
                self.assertIn(f'data-copy="{base}{suffix}"', page.read_text())
            self.assertIn(
                'data-copy="riskregistry:R-1110.001@202701.1"',
                (view / "R-1110.001.html").read_text(),
            )
        self.assertIn("Beta " + BETA, (site / "index.html").read_text())
        for page in (
            "R-1110.001.html",
            "use/index.html",
            "releases/202701.1/index.html",
        ):
            self.assertNotIn(f"/releases/{BETA}/", (site / page).read_text())
        lookup = Lookup(site, BETA, "https://riskregistry.ai")
        record = lookup.get_record("R-1110.001")
        self.assertEqual(
            record["citation"], "https://riskregistry.ai/releases/202701.1/R-1110.001"
        )
        self.assertEqual(lookup.version("202701.1").version, BETA)
        self.assertEqual(record["release"], BETA)
        self.assertEqual(record["prerelease"], GITHUB)

    def check_assets(self, site, data, build):
        prefix = f"/releases/{data.split('-beta.')[0]}/assets/"
        expected = {
            f"{prefix}{filename}?v={build}"
            for filename in ("registry.js", "registry.css", "mark.svg")
        }
        for view in (site, site / "releases" / data.split("-beta.")[0]):
            parser = References()
            parser.feed((view / "browse.html").read_text())
            self.assertEqual(
                {url.geturl() for _, url in parser.links if "/assets/" in url.path},
                expected,
            )

    def test_launch_sequence(self):
        self.data_release(BETA)
        first = self.build("202701.1.1-beta.01")
        correction = self.build("202701.1.2-beta.01")
        self.check_assets(first, BETA, "202701.1.1-beta.01")
        self.check_assets(correction, BETA, "202701.1.2-beta.01")
        self.assertEqual(
            read_json(first.parent / "bundle.json")["manifest_sha256"],
            read_json(correction.parent / "bundle.json")["manifest_sha256"],
        )
        self.data_release("202701.1-beta.02")
        next_site = self.build("202701.1.1-beta.02")
        self.assertFalse((next_site / "releases" / BETA).exists())
        with self.assertRaises(Missing):
            Lookup(next_site, "202701.1-beta.02", "https://riskregistry.ai").version(
                BETA
            )
        self.data_release("202701.1")
        official = self.build("202701.1.1")
        self.assertEqual(
            read_json(official / "releases.json"),
            {"current": "202701.1", "previous": []},
        )
        self.assertEqual(
            [p.name for p in (official / "data").iterdir() if p.is_dir()], ["202701.1"]
        )
        with self.assertRaises(ValueError):
            self.build("202701.1.3-beta.01")

    def test_retain_and_withdraw(self):
        self.data_release("202701.1")
        first = self.build("202701.1.1")
        self.check_assets(first, "202701.1", "202701.1.1")
        self.data_release("202701.2")
        second = self.build("202701.2.1")
        self.check_assets(second, "202701.2", "202701.2.1")
        previous = "releases/202701.1/browse.html"
        self.assertEqual(
            (second / previous).read_bytes(), (first / previous).read_bytes()
        )
        self.assertTrue((second / "releases/202701.1/R-1110.001.html").exists())
        self.assertEqual(
            digest(second / "data/202701.1/manifest.json"),
            self.index["202701.1"]["manifest_sha256"],
        )
        with self.assertRaises(ValueError):
            self.build("202701.1.2")
        self.index["202701.1"]["status"] = "withdrawn"
        fixed = self.build("202701.2.2")
        self.assertFalse((fixed / "data/202701.1").exists())
        self.assertFalse((fixed / "releases/202701.1").exists())
        self.assertEqual(read_json(fixed / "releases.json")["previous"], [])
        self.assertTrue(
            any(
                cmd[:2] == ["cosign", "verify-blob"] and "site-202701.2.1" in cmd[2]
                for cmd in self.calls
            )
        )

    def test_reject_bad_versions_before_fetch(self):
        for version in (
            "202701.1",
            "202701.1.0",
            "202701.1.01",
            "202701.1.1-beta",
            "202701.1.1-beta.1",
            "202701.1.1-beta.00",
            "202701.1.1-beta.100",
            "202701.2.1-beta.01",
            "202613.1.1",
            "202612.8.1",
        ):
            with self.subTest(version=version), self.assertRaises(ValueError):
                self.build(version)
        self.assertEqual(self.calls, [])

    def test_reject_wrong_signature_before_extraction(self):
        archive = self.data_release("202701.1")
        archive.write_bytes(b"not a tar file")
        self.bad_signature = "registry"
        with self.assertRaises(subprocess.CalledProcessError):
            self.build("202701.1.1")
        self.assertEqual(self.calls[-1][:2], ["cosign", "verify-blob"])

    def test_reject_tampered_history_and_unavailable_inputs(self):
        self.data_release("202701.1")
        self.build("202701.1.1")
        self.bad_signature = "site"
        with self.assertRaises(subprocess.CalledProcessError):
            self.build("202701.1.2")
        self.bad_signature = None
        self.index["202701.1"]["status"] = "withdrawn"
        with self.assertRaises(ValueError):
            self.build("202701.1.3")

    def test_refuse_unavailable_initial_history(self):
        self.data_release("202701.2")
        with self.assertRaises(ValueError):
            self.build("202701.2.1")

    def test_verify_manifest_digest_and_tag_binding(self):
        archive = self.data_release(BETA)
        self.index[BETA]["manifest_sha256"] = "0" * 64
        with self.assertRaises((subprocess.CalledProcessError, ValueError)):
            self.build("202701.1.1-beta.01")
        self.index["202701.1"] = {
            "status": "available",
            "manifest_sha256": digest(self.root / BETA / "manifest.json"),
        }
        archive.rename(self.root / "registry-202701.1.tar.gz")
        with self.assertRaises(ValueError):
            self.build("202701.1.1")

    def test_reject_verifier_outside_indexed_manifest(self):
        archive = self.data_release(BETA)
        src = self.root / BETA
        (src / "verify.py").write_text("raise SystemExit('unexpected verifier')")
        with tarfile.open(archive, "w:gz") as tar:
            for child in src.iterdir():
                tar.add(child, arcname=child.name)
        with self.assertRaisesRegex(ValueError, "verifier"):
            self.build("202701.1.1-beta.01")

    def test_reject_links_before_extraction(self):
        archive = self.data_release(BETA)
        with tarfile.open(archive, "w:gz") as tar:
            link = tarfile.TarInfo("cleanup")
            link.type = tarfile.SYMTYPE
            link.linkname = "other"
            tar.addfile(link)
        with self.assertRaisesRegex(ValueError, "archive member"):
            self.build("202701.1.1-beta.01")

    def test_site_release_workflow(self):
        """Exercise the tag job's actual shell with no network or external tools."""
        workflow = Path(".github/workflows/release.yml").read_text()
        self.assertIn("-m rrsite.release --tag", workflow)
        self.assertIn("RR_SITE_ROOT", workflow)
        step = textwrap.dedent(workflow.rsplit("run: |\n", 1)[1])
        commands = """
        jq() { echo "$VERSION"; }
        gh() { echo "gh $*"; }
        cosign() {
            echo "cosign $*"
            if [[ $1 == verify-blob ]]; then return "$VERIFY"; fi
        }
        """
        for version in ("202701.1.1-beta.01", "202701.1.1"):
            tag = "v" + version
            prerelease = str("-beta." in version).lower()
            for failure in (0, 1):
                with self.subTest(tag=tag, bad_signature=failure):
                    run = subprocess.run(
                        ["/bin/bash", "-c", commands + step],
                        env={
                            "PATH": "",
                            "GITHUB_REF": "refs/tags/" + tag,
                            "GITHUB_REF_NAME": tag,
                            "VERSION": version,
                            "VERIFY": str(failure),
                        },
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(run.returncode, failure, run.stderr)
                    lines = run.stdout.splitlines()
                    self.assertIn("cosign sign-blob", lines[0])
                    self.assertIn(f"site-{version}.tar.gz.sigstore.json", lines[0])
                    self.assertIn(f"gh release create {tag}", lines[1])
                    self.assertIn("--verify-tag", lines[1])
                    self.assertIn("--draft", lines[1])
                    self.assertIn("--prerelease=" + prerelease, lines[1])
                    self.assertIn("cosign verify-blob", lines[2])
                    self.assertIn(
                        "--certificate-oidc-issuer https://token.actions.githubusercontent.com",
                        lines[2],
                    )
                    self.assertIn(
                        f"--certificate-identity https://github.com/riskregistry-ai/site/.github/workflows/release.yml@refs/tags/{tag}",
                        lines[2],
                    )
                    publish = f"gh release edit {tag} --draft=false"
                    self.assertEqual(publish in lines, not failure)

    def test_lookup_budget(self):
        from bundle import check_lookup_sizes

        root = self.root / "data" / "202612.0"
        root.parent.mkdir()
        make_release(root)
        make_index(root)
        lookup = Lookup(self.root, "202612.0", "https://registry.test")
        largest = check_lookup_sizes(lookup)
        self.assertGreater(largest, 0)
        self.assertEqual(check_lookup_sizes(lookup, largest), largest)
        lookup.current.guides["rules"] = '"' * largest
        with self.assertRaisesRegex(ValueError, "rules exceeds lookup budget"):
            check_lookup_sizes(lookup, largest)
