"""Build one portable website, read-only service and integrity manifest."""

import argparse
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

from rrsite.__main__ import origin
from rrsite.build import build
from rrsite.catalog import read_json
from rrsite.versions import FIRST, RELEASE_BASE, SiteVersion, prerelease_url

BASE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def render(args):
    site = SiteVersion.parse(args.site_version)
    if site.suffix or (site.data == FIRST and site.build == 1):
        args.history = None
    destination = args.output
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as d:
        root = Path(d) / "release"
        args.output = root / "www"
        root.mkdir()
        version = build(args)
        if site.data != version:
            raise ValueError("Site version does not match distribution")
        data = root / "www" / "data" / version
        if digest(data / "manifest.json") != args.manifest_sha256:
            raise ValueError("Unexpected data release")
        if args.history:
            for info in (args.history / "data").glob("*/manifest.json"):
                previous = info.parent.name
                if prerelease_url(previous) or (
                    site.base >= FIRST and previous < FIRST
                ):
                    continue
                if not re.fullmatch(RELEASE_BASE, previous):
                    raise ValueError("Invalid release in previous site")
                if previous == version:
                    if digest(info) != args.manifest_sha256:
                        raise ValueError("A previously released distribution changed")
                    continue
                for section in ("data", "releases"):
                    source = args.history / section / previous
                    shutil.copytree(
                        source, args.output / section / previous, symlinks=True
                    )
        # The server never imports the generator or any authoring modules.
        for name in [
            "rrsite/__init__.py",
            "rrsite/catalog.py",
            "rrsite/versions.py",
            "pyproject.toml",
            "uv.lock",
            *[p.relative_to(BASE) for p in (BASE / "rrquery").glob("*.py")],
        ]:
            target = root / "service" / name
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(BASE / name, target)
        if read_json(args.output / "search-index.json")["release"] != version:
            raise ValueError("Wrong index version")
        checks = {}
        for p in sorted(root.rglob("*")):
            if p.is_symlink():
                raise ValueError(f"Unexpected link {p}")
            if p.is_file():
                checks[p.relative_to(root).as_posix()] = digest(p)
        manifest = {
            "schema": 1,
            "release": version,
            "generator": args.generator,
            "site_version": args.site_version,
            "manifest_sha256": args.manifest_sha256,
            "origin": args.origin,
            "api_origin": args.api_origin,
            "files": checks,
        }
        (root / "bundle.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n"
        )
        root.rename(destination)
    return digest(destination / "bundle.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", required=True, type=Path)
    cli.add_argument("--release", required=True, type=Path)
    cli.add_argument("--manifest-sha256", required=True)
    cli.add_argument("--site-version", required=True)
    cli.add_argument(
        "--generator",
        required=True,
        help="Revision of the generator used for this bundle",
    )
    cli.add_argument("--origin", type=origin, required=True)
    cli.add_argument("--api-origin", type=origin, required=True)
    cli.add_argument(
        "--history", type=Path, help="Previous site's verified document root"
    )
    print(render(cli.parse_args()))
