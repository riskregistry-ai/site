import unittest

from rrsite.annotations import annotate, runs


class TestAnnotations(unittest.TestCase):
    def test_intersection_and_omission(self):
        passage = {
            "text": "one two three […] four",
            "omissions": [
                {"start": 14, "end": 17, "words": 2, "text": " hidden words "}
            ],
        }
        blocks = runs(
            passage,
            [(0, 7, ["A"], False), (4, 13, ["B"], False), (18, 22, [], True)],
            {"B"},
        )
        self.assertEqual("".join(r["text"] for r in blocks), passage["text"])
        self.assertEqual(blocks[1]["ids"], ["A", "B"])
        self.assertTrue(blocks[1]["context"])
        self.assertEqual(blocks[3]["omitted"], 2)
        self.assertEqual(
            "".join(r.get("original", r["text"]) for r in blocks),
            "one two three hidden words four",
        )
        self.assertTrue(blocks[-1]["gap"])
        self.assertNotIn(
            "omitted", runs(passage | {"omissions": []}, [(0, 22, [], False)], set())[0]
        )

    def test_no_annotations(self):
        self.assertFalse(annotate("aiuc", {}))
        self.assertFalse(annotate("iso_42001", {"passages": [{}]}))

    def test_pin_refines_only_its_own_mapping(self):
        node = {
            "id": "item",
            "passages": [
                {"id": "p1", "owner": "item", "text": "a b c", "omissions": []}
            ],
            "claims": [
                {
                    "id": "claim",
                    "kind": "covered",
                    "sources": [
                        {
                            "owner": "item",
                            "start": 0,
                            "end": 5,
                            "passage": "p1",
                            "quote": "a b c",
                        }
                    ],
                }
            ],
            "mappings": [
                {"basis": "direct", "risk_id": "A", "claims": ["claim"]},
                {
                    "basis": "direct",
                    "risk_id": "B",
                    "claims": ["claim"],
                    "sources": [
                        {
                            "owner": "item",
                            "start": 2,
                            "end": 3,
                            "passage": "p1",
                            "quote": "b",
                        }
                    ],
                },
            ],
        }
        result = annotate("mitre", node)[0]["runs"]
        self.assertEqual("".join(row["text"] for row in result), "a b c")
        self.assertEqual([row["ids"] for row in result], [["A"], ["A", "B"], ["A"]])
        node["claims"][0]["sources"][0]["quote"] = "absent"
        with self.assertRaises(ValueError):
            annotate("mitre", node)
