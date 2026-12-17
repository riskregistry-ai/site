"""Publish one static release into an empty directory."""

import argparse
import sys
from pathlib import Path
from urllib.parse import urlsplit

from jinja2 import TemplateError

from .build import build


def origin(value):
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.query
        or parsed.fragment
        or parsed.path not in ("", "/")
        or any(c.isspace() for c in value)
    ):
        raise argparse.ArgumentTypeError(
            "use an HTTP(S) origin without credentials or a path"
        )
    return value.rstrip("/")


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("command", choices=["build"])
    parser.add_argument(
        "--release", type=Path, required=True, help="Public release directory"
    )
    parser.add_argument(
        "--manifest-sha256",
        required=True,
        help="Digest from the trusted release reference",
    )
    parser.add_argument(
        "--output", type=Path, required=True, help="New or empty document root"
    )
    parser.add_argument(
        "--origin", type=origin, required=True, help="Public site origin"
    )
    parser.add_argument(
        "--api-origin", type=origin, required=True, help="Public query API origin"
    )
    parser.add_argument(
        "--history",
        type=Path,
        help="Previously deployed document root, for release links",
    )
    parser.add_argument(
        "--search-dir",
        type=Path,
        help="Search vocabulary for this catalog (default: search/)",
    )
    args = parser.parse_args()
    try:
        release = build(args)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        IndexError,
        TemplateError,
    ) as exc:
        error = " ".join(str(exc).split()) or type(exc).__name__
        print(f"Cannot build {args.release}: {error}", file=sys.stderr)
        return 1
    print(f"Built release {release} in {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
