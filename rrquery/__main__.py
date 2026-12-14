"""Serve the public bundle on loopback behind the local HTTPS proxy."""

import argparse
import json
from pathlib import Path

import uvicorn

from .app import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bundle", type=Path, default=Path(__file__).resolve().parents[2]
    )
    parser.add_argument("--port", type=int, default=8846)
    args = parser.parse_args()
    folder = args.bundle.resolve()
    manifest = json.loads((folder / "bundle.json").read_text())
    app = create_app(
        folder / "www", manifest["release"], manifest["origin"], manifest["api_origin"]
    )
    uvicorn.run(
        app, host="127.0.0.1", port=args.port, log_level="warning", access_log=False
    )


if __name__ == "__main__":
    main()
