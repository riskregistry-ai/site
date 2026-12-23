import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from rrsite.topics import load_topics


class TopicTests(unittest.TestCase):
    def test_absent_pattern_falls_back_but_missing_leaf_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            item = {
                "pattern": "R-1110",
                "chain": ["R-2560.002", "R-1110.002"],
                "related": [],
            }
            (root / "example.json").write_text(json.dumps(item))
            labels = {"R-1110": "Prompt injection"}
            rr = SimpleNamespace(types={"R-1110": "Pattern", "R-1110.002": "Risk"})
            self.assertEqual(load_topics(root, rr, labels, {}), {})
            rr.types["R-2560"] = "Pattern"
            with self.assertRaisesRegex(ValueError, "missing risk R-2560"):
                load_topics(root, rr, labels, {})

    def test_validate_example_and_mappings(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            item = {
                "pattern": "P",
                "chain": ["A", "B"],
                "related": [],
                "frameworks": [["e", "n", "A"]],
            }
            (root / "test.json").write_text(json.dumps(item))
            rr = SimpleNamespace(
                types={"A": "Risk", "B": "Risk"},
                records={k: {"pattern_id": "P"} for k in "AB"},
                edges={
                    "A": [
                        (
                            "enables",
                            {"id": "B"},
                            {
                                "source": "B",
                                "target": "A",
                                "relationship_type": "enabled_by",
                            },
                        )
                    ]
                },
                editions={"e": {}},
                mappings={"A": [("e", "n", {"basis": "direct", "secondary": False})]},
                core={"classes": [{"name": "example", "id": "1"}]},
                parents={k: [{"id": "1"}] for k in "AB"},
            )

            def load():
                return load_topics(root, rr, {"P": "Example"}, {"P": []})["P"]

            self.assertEqual(load()["steps"][0]["direction"], "enables")
            rr.mappings["A"][0][2]["basis"] = "companion"
            with self.assertRaisesRegex(ValueError, "missing direct mapping"):
                load()
            rr.editions.clear()
            self.assertFalse(load()["frameworks"])
            rr.edges["A"] = [("enabled_by", {"id": "B"}, {})]
            with self.assertRaisesRegex(ValueError, "unsupported causal step"):
                load()
            del rr.types["B"]
            with self.assertRaisesRegex(ValueError, "missing risk"):
                load()

    @unittest.skipUnless(
        os.environ.get("RR_SITE_ROOT"), "Requires an assembled registry"
    )
    def test_published_guides(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        version = json.loads((root / "search-index.json").read_bytes())[
            "release"
        ].split("-beta.")[0]
        guides = Path(__file__).resolve().parents[1] / "topics"
        expected = {
            "prompt-injection",
            "jailbreaks",
            "hallucinations",
            "data-poisoning",
            "behavioral-bias",
            "human-oversight",
            "discrimination",
        }
        self.assertTrue(expected <= {p.stem for p in guides.glob("*.json")})
        for guide in guides.glob("*.json"):
            slug = guide.stem
            source = json.loads(guide.read_text())
            path = f"/topics/{slug}"
            self.assertIn(path + "</loc>", (root / "sitemap.xml").read_text())
            self.assertIn(path + ".md", (root / "llms.txt").read_text())
            self.assertIn(f'href="{path}"', (root / "index.html").read_text())
            for prefix in ("", "/releases/" + version):
                view = root / prefix.lstrip("/")
                page = (view / f"topics/{slug}.html").read_text()
                doc = (view / f"topics/{slug}.md").read_text()
                payload = json.loads((view / f"topics/{slug}.json").read_bytes())
                self.assertEqual(len(payload["steps"]), len(payload["chain"]) - 1)
                self.assertEqual(payload["chain"], source["chain"])
                self.assertEqual(payload["related"], source["related"])
                self.assertGreaterEqual(len(payload["questions"]), 2)
                for question in payload["questions"]:
                    self.assertIn(question["question"], doc)
                for mapping in payload["frameworks"]:
                    self.assertIn(mapping["node"], doc)
                    self.assertIn(
                        mapping["risk"], payload["chain"] + payload["related"]
                    )
                for uid in payload["patterns"]:
                    self.assertIn(
                        f'href="{prefix}{path}"', (view / f"{uid}.html").read_text()
                    )
                for rid in payload["chain"] + payload["related"]:
                    self.assertIn(f'href="{prefix}/{rid}"', page)
                    self.assertIn(rid, doc)
                for step in payload["steps"]:
                    self.assertIn(step["note"], doc)
