"""Build a tagged site from the signed public registry and official history."""

import argparse
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

import bundle
from rrsite.catalog import read_json
from rrsite.versions import FIRST, SiteVersion

ORIGIN = "https://riskregistry.ai"
API_ORIGIN = "https://api.riskregistry.ai"


def parse_tag(tag):
    if not tag.startswith("v"):
        raise ValueError("Expected a v-prefixed site tag")
    version = SiteVersion.parse(tag[1:])
    if version.base < FIRST:
        raise ValueError("Local previews cannot be published")
    return version


def predecessor(current):
    pages = json.loads(
        subprocess.check_output(
            [
                "gh",
                "api",
                "--paginate",
                "--slurp",
                "repos/riskregistry-ai/site/releases",
            ]
        )
    )
    versions = (
        parse_tag(entry["tag_name"])
        for page in pages
        for entry in page
        if not entry["draft"]
    )
    previous = max(versions, key=lambda v: v.order, default=None)
    if previous and current.order <= previous.order:
        raise ValueError(f"Site tag must advance v{previous.name}")
    if (not previous or previous.data != current.data) and current.build != 1:
        raise ValueError("A new distribution starts at site build 1")
    if previous and not previous.suffix:
        return previous
    if current.base != FIRST:
        raise ValueError("Missing previous official site")
    return None


def verified_archive(work, repo, version):
    name = f"{repo}-{version}.tar.gz"
    signature = name + ".sigstore.json"
    tag = "v" + version
    slug = f"riskregistry-ai/{repo}"
    subprocess.run(
        [
            "gh",
            "release",
            "download",
            tag,
            "--repo",
            slug,
            "--pattern",
            name,
            "--pattern",
            signature,
            "--dir",
            work,
        ],
        check=True,
    )
    subprocess.run(
        [
            "cosign",
            "verify-blob",
            work / name,
            "--bundle",
            work / signature,
            "--certificate-oidc-issuer",
            "https://token.actions.githubusercontent.com",
            "--certificate-identity",
            f"https://github.com/{slug}/.github/workflows/release.yml@refs/tags/{tag}",
        ],
        check=True,
    )
    dest = work / repo
    dest.mkdir()
    with tarfile.open(work / name, "r:gz") as archive:
        for member in archive:
            path = Path(member.name)
            if (
                not (member.isfile() or member.isdir())
                or path.is_absolute()
                or ".." in path.parts
            ):
                raise ValueError(f"Invalid archive member {member.name!r}")
            archive.extract(member, dest, filter="data")
    return dest


def history(work, previous, index):
    root = verified_archive(work, "site", previous.name)
    manifest = read_json(root / "bundle.json")
    if (manifest["site_version"], manifest["release"]) != (
        previous.name,
        previous.data,
    ):
        raise ValueError("Previous site does not match the signed tag")
    www = root / "www"
    # Require every pinned version named by the signed previous bundle.
    listing = read_json(www / "releases.json")
    expected = {previous.data, *(item["release"] for item in listing["previous"])}
    if expected != {p.name for p in (www / "data").iterdir() if p.is_dir()}:
        raise ValueError("Incomplete previous distribution history")
    for version in expected:
        info = index[version]
        if version < FIRST or "-beta" in version:
            raise ValueError("Preview in official history")
        data = www / "data" / version
        pages = www / "releases" / version
        if info["status"] == "withdrawn":
            shutil.rmtree(data)
            shutil.rmtree(pages)
        elif (
            info["status"] != "available"
            or not (pages / "index.html").is_file()
            or bundle.digest(data / "manifest.json") != info["manifest_sha256"]
        ):
            raise ValueError(f"Missing or changed history for {version}")
    return www


def package(tag, generator, output):
    current = parse_tag(tag)
    previous = predecessor(current)
    index = json.loads(
        subprocess.check_output(
            [
                "gh",
                "api",
                "-H",
                "Accept: application/vnd.github.raw+json",
                "repos/riskregistry-ai/registry/contents/index.json?ref=main",
            ]
        )
    )["releases"]
    info = index[current.data]
    if info["status"] != "available":
        raise ValueError(f"Distribution {current.data} is unavailable")
    pin = info["manifest_sha256"]
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError(f"Expected a new or empty output directory: {output}")
    with TemporaryDirectory(dir=output) as temp:
        work = Path(temp)
        source = verified_archive(work, "registry", current.data)
        path = source / "manifest.json"
        if bundle.digest(path) != pin:
            raise ValueError(f"Unexpected manifest for {tag}")
        manifest = read_json(path)
        if manifest["release"] != current.data:
            raise ValueError(f"Wrong distribution for {tag}")
        if bundle.digest(source / "verify.py") != manifest["files"]["verify.py"]:
            raise ValueError(f"Unexpected verifier for {tag}")
        # The standalone data check needs no GitHub credentials.
        subprocess.run(
            [sys.executable, "-I", source / "verify.py", pin], check=True, env={}
        )
        root = output / "bundle"
        bundle.render(
            argparse.Namespace(
                release=source,
                manifest_sha256=pin,
                site_version=current.name,
                generator=generator,
                origin=ORIGIN,
                api_origin=API_ORIGIN,
                output=root,
                history=history(work, previous, index) if previous else None,
            )
        )
        asset = output / f"site-{current.name}.tar.gz"
        with tarfile.open(asset, "w:gz", compresslevel=6) as archive:
            for name in ("bundle.json", "www", "service"):
                archive.add(root / name, arcname=name)
        return asset


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tag", required=True)
    cli.add_argument("--generator", required=True, help="Tagged generator revision")
    cli.add_argument("--output", required=True, type=Path)
    print(package(**vars(cli.parse_args())))
