"""Build one portable website, read-only service and integrity manifest."""

import argparse
import hashlib
import json
import re
import shutil
import tempfile
from pathlib import Path

from rrquery.lookup import Lookup
from rrsite.__main__ import origin
from rrsite.build import build
from rrsite.catalog import read_json
from rrsite.versions import FIRST, RELEASE_BASE, SiteVersion, prerelease_url

BASE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_lookup_sizes(lookup, ceiling=1024 * 1024):
    """Budget the MCP text result including JSON escaping, before publication."""
    largest = 0

    def size(value):
        return len(
            json.dumps(
                json.dumps(value, ensure_ascii=False), ensure_ascii=False
            ).encode()
        )

    def check(label, result):
        nonlocal largest
        measured = size(result)
        if measured > ceiling:
            raise ValueError(f"{label} exceeds lookup budget ({measured} bytes)")
        largest = max(largest, measured)

    for release, catalog in lookup.catalogs.items():
        check("releases", lookup.releases(release))
        check("editions", lookup.editions(release))
        for guide in catalog.guides:
            check(guide, lookup.rules(guide=guide, release=release))
        for uid in catalog.records:
            check(uid, lookup.get_record(uid, release))
            check(uid, lookup.relationships(uid, depth=3, limit=100, release=release))
        for edition, node in catalog.nodes:
            page = lookup.get_node(edition, node, limit=100, release=release)
            # Bound any offset, including pages crossing a 100-row boundary.
            for field in ("mappings", "dropped"):
                if page["total" if field == "mappings" else "total_dropped"] > 100:
                    rows = catalog.nodes[edition, node][field]
                    page[field] = sorted(rows, key=size, reverse=True)[:100]
            check(f"{edition}/{node}", page)
    return largest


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
        semantic = root / "service" / "semantic"
        version = build(args, semantic_dir=semantic)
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
                vectors = (
                    args.history.parent / "service" / "semantic" / f"{previous}.npz"
                )
                if vectors.is_file():
                    shutil.copyfile(vectors, semantic / vectors.name)
        check_lookup_sizes(Lookup(args.output, version, args.origin))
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
