"""Package the pinned MiniLM encoder and release-specific risk vectors."""

import hashlib
import shutil
from collections import defaultdict
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from rrquery.semantic import Encoder

from .vocabulary import all_terms, load_entries

MODEL = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
FILES = {
    "onnx/model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
}
PACKAGE = Path(__file__).resolve().parent
CACHE = PACKAGE.parent / ".site-cache" / REVISION


def prepare_model(folder):
    """Download only at build time. Check cached bytes on subsequent builds too."""
    CACHE.mkdir(exist_ok=True, parents=True)
    for source, sha in FILES.items():
        cached = CACHE / Path(source).name
        target = folder / cached.name
        if cached.exists():
            shutil.copyfile(cached, target)
        else:
            with (
                urlopen(f"{MODEL}/resolve/{REVISION}/{source}", timeout=120) as r,
                target.open("wb") as f,
            ):
                shutil.copyfileobj(r, f)
        with target.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != sha:
                raise ValueError(f"Unexpected MiniLM file: {source}")
        if not cached.exists():
            shutil.copyfile(target, cached)
    shutil.copyfile(PACKAGE / "licenses/Apache-2.0.txt", folder / "LICENSE.txt")
    (folder / "NOTICE.txt").write_text(
        "sentence-transformers/all-MiniLM-L6-v2, Apache License 2.0\n"
        f"Unmodified ONNX model and tokenizer from {MODEL}/tree/{REVISION}\n"
    )


def build_vectors(catalog, search_dir, folder):
    folder.mkdir(parents=True, exist_ok=True)
    prepare_model(folder)
    encoder = Encoder(folder)
    examples = defaultdict(list)
    for uid, value in all_terms(load_entries(catalog, search_dir)):
        if catalog.types[uid] == "Risk":
            examples[uid].append(value)

    ids, summaries, phrases, starts = [], [], [], []
    for risk in catalog.core["risks"]:
        uid = risk["id"]
        hints = examples[uid]
        ids.append(uid)
        summaries.append(". ".join([risk["name"], *hints]))
        starts.append(len(phrases))
        phrases.extend(hints or [risk["name"]])
    np.savez(
        folder / f"{catalog.version}.npz",
        ids=ids,
        summaries=encoder.encode(summaries),
        phrases=encoder.encode(phrases),
        starts=starts,
    )
