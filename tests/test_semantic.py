"""Check vector grouping offline and the actual pinned encoder in a bundle."""

import hashlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from rrquery.lookup import Lookup
from rrquery.semantic import VectorIndex
from rrsite import embeddings
from rrsite.catalog import read_json


class SemanticTests(unittest.TestCase):
    def test_model_cache_checks_download_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            cache = dest / "cache"
            files = {"onnx/model.onnx": hashlib.sha256(b"model").hexdigest()}
            with (
                patch.object(embeddings, "CACHE", cache),
                patch.object(embeddings, "FILES", files),
                patch.object(embeddings, "urlopen") as download,
            ):
                download.return_value = io.BytesIO(b"unexpected")
                with self.assertRaises(ValueError):
                    embeddings.prepare_model(dest)
                self.assertFalse((cache / "model.onnx").exists())
                download.return_value = io.BytesIO(b"model")
                embeddings.prepare_model(dest)
                embeddings.prepare_model(dest)
                self.assertEqual((dest / "model.onnx").read_bytes(), b"model")
                (cache / "model.onnx").write_bytes(b"bad")
                with self.assertRaises(ValueError):
                    embeddings.prepare_model(dest)
                self.assertEqual(download.call_count, 2)

    def test_best_example_and_summary_count_once_each(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "vectors.npz"
            # Only the second example of A is close. B has three identical
            # examples. C misses the leading score by more than 0.10.
            np.savez(
                path,
                ids=["A", "B", "C"],
                summaries=[[0.8, 0], [0.7, 0], [0.2, 0]],
                phrases=[[0, 0], [1, 0], [1, 0], [1, 0], [1, 0], [1, 0]],
                starts=[0, 2, 5],
            )
            encoder = Mock()
            index = VectorIndex(encoder, path)
            encoder.encode.return_value = np.array([[1, 0]])
            self.assertEqual(index("close"), ["A", "B"])
            encoder.encode.return_value = np.array([[0, 1]])
            self.assertEqual(index("unrelated"), [])


@unittest.skipUnless(os.environ.get("RR_SITE_ROOT"), "Requires an assembled registry")
class BundleSearchTests(unittest.TestCase):
    def test_local_encoder_matches_incidents_without_literal_keywords(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        if not (root.parent / "bundle.json").is_file():
            self.skipTest("Static-only preview")
        manifest = read_json(root.parent / "bundle.json")
        version = manifest["release"]
        lookup = Lookup(root, version, manifest["origin"])
        index = lookup.semantic[version]
        self.assertEqual(
            set(index.ids), {r["id"] for r in lookup.current.core["risks"]}
        )
        self.assertFalse((root / "semantic").exists())
        self.assertIn("service/semantic/model.onnx", manifest["files"])
        self.assertIn(f"service/semantic/{version}.npz", manifest["files"])
        q = "Self driving forklift smashed a warehouse door"
        with patch.dict(lookup.semantic, clear=True):
            self.assertNotIn(
                "R-4410.003", [r["id"] for r in lookup.search(q)["results"]]
            )
        for query, expected in [
            (q, "R-4410.003"),
            ("AI server farms draining the town's wells", "R-4810.002"),
            ("invented precedent", "R-2120.001"),
        ]:
            with self.subTest(query=query):
                first = lookup.search(query)["results"][0]
                self.assertEqual(first["id"], expected)
                self.assertTrue(first["similar"])
        self.assertEqual(lookup.search("my laptop fan is too loud")["results"], [])
        self.assertEqual(
            [r["id"] for r in lookup.search("animal welfare")["results"]],
            ["R-4810.006"],
        )
