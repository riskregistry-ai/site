"""Search contracts shared by the static view and the query service."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from test_site import SEARCH, make_release

from rrquery.search import ranked_risks
from rrsite.catalog import Catalog, read_json
from rrsite.search import build_index


def ids(index, query):
    return [item["id"] for item in ranked_risks(index, query)]


class SearchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "data"
        make_release(root)
        path = root / "core.json"
        core = read_json(path)
        core["patterns"][0]["name"] = "Prompt Injection"
        core["patterns"][1]["name"] = "Workplace & Animal Welfare Harms"
        direct, harm = core["risks"]
        direct.update(
            name="Direct instruction override", control="Detect unauthorized prompts"
        )
        harm.update(
            name="Unsafe work",
            concern="An injection can harm an animal during a prompt response.",
        )
        core["risks"].extend(
            [
                {
                    **direct,
                    "id": "R-1110.002",
                    "name": "Indirect instruction injection",
                },
                {
                    **harm,
                    "id": "R-4110.002",
                    "name": "Animal injury",
                    "description": "Animal welfare.",
                    "concern": "Unsafe work",
                },
            ]
        )
        path.write_text(json.dumps(core))
        self.catalog = Catalog(root, read_json(root / "manifest.json"))
        search = shutil.copytree(SEARCH, Path(tmp.name) / "search")
        path = search / "R-1100/R-1110.json"
        hints = read_json(path)
        hints["R-1110.002"] = {"synonyms": ["indirect instruction hijacking"]}
        path.write_text(json.dumps(hints))
        self.index = build_index(self.catalog, search)

    def test_priority_and_boundaries(self):
        direct, indirect, other, animal = (
            "R-1110.001",
            "R-1110.002",
            "R-4110.001",
            "R-4110.002",
        )
        for query, expected in [
            ("prompt injection", [direct, indirect, other]),
            ("direct prompt-injection", [direct]),
            ("prompt injection indirect", [indirect]),
            ("animal welfare", [animal]),
            ("TASK takeover", [direct, indirect]),
            ("instruction hijacking", [direct]),
            ("indirect instruction hijacking", [indirect]),
            ("assistant wont follow instructions", [direct]),
            ("chatbot followed bogus orders", [direct]),
            ("our chatbot followed these bogus orders yesterday", [direct]),
            # Different examples can now contribute words to a suggestion.
            ("bogus administrator", [direct]),
            ("direct instr", [direct]),
            ("unsafe work", [other, animal]),
            ("riskregistry:r-1110.001", [direct]),
            ("R-1110", [direct, indirect]),
            ("example node", []),
            ("...", []),
        ]:
            with self.subTest(query=query):
                self.assertEqual(ids(self.index, query), expected)

    def test_vocabulary_is_not_display_text(self):
        self.assertNotIn("chatbot followed bogus orders", json.dumps(self.index))
        self.assertNotIn("bogus", self.index["postings"])
        self.assertIn("R-1110.001", self.index["hint_postings"]["bogus"])
        for word, scores in self.index["hint_postings"].items():
            self.assertTrue(
                scores.keys().isdisjoint(self.index["postings"].get(word, {}))
            )

    def test_suggestions_need_distinct_substantive_terms(self):
        for q in (
            "bogus",
            "our bogus",
            "bogus bogus",
            "bogus administrator xyz abc def",
            "example instruction xyz",
            "of the",
        ):
            with self.subTest(query=q):
                self.assertEqual(ids(self.index, q), [])
        for q in ("bogus administrator", "our bogus administrator yesterday"):
            with self.subTest(query=q):
                rows = ranked_risks(self.index, q)
                self.assertEqual([r["id"] for r in rows], ["R-1110.001"])
                self.assertTrue(rows[0]["similar"])

    def test_hybrid_ranking(self):
        direct, indirect, other, animal = (
            "R-1110.001",
            "R-1110.002",
            "R-4110.001",
            "R-4110.002",
        )

        def candidates(q):
            self.assertEqual(q, "bogus administrator")
            return [other, direct, "R-1110", animal, other]

        rows = ranked_risks(self.index, "bogus administrator", semantic=candidates)
        self.assertEqual([r["id"] for r in rows], [direct, other, animal])
        self.assertTrue(all(r["similar"] for r in rows))
        rows = ranked_risks(
            self.index,
            "bogus administrator",
            semantic=candidates,
            allowed={animal, indirect},
        )
        self.assertEqual([r["id"] for r in rows], [animal])
        self.assertFalse(any("similar" in r for r in self.index["records"]))

    def test_cap_and_filter_before_interleaving(self):
        prototype = next(r for r in self.index["records"] if r["kind"] == "Risk")
        ids = [f"R-1110.0{n:02}" for n in range(3, 10)]
        for score, uid in enumerate(reversed(ids), 1):
            self.index["records"].append({**prototype, "id": uid})
            self.index["hint_postings"]["bogus"][uid] = score
            self.index["hint_postings"]["administrator"][uid] = score
        q = "bogus administrator"
        expected = [ids[1], "R-4110.002", ids[2], ids[3], ids[4]]
        allowed = set(ids[1:]) | {"R-4110.002"}
        rows = ranked_risks(
            self.index,
            q,
            allowed=allowed,
            semantic=lambda _: [ids[0], "R-4110.002", ids[2]],
        )
        self.assertEqual([r["id"] for r in rows], expected)
        self.assertEqual(
            [r["id"] for r in ranked_risks(self.index, q, allowed=allowed)],
            ids[1:6],
        )
        if shutil.which("node"):
            self.assertEqual(
                browser_rows(self.index, [q], allowed)[0]["similar"], ids[1:6]
            )

    def test_skip_semantic_for_precise_lookups_and_empty_queries(self):
        self.index["records"].append(
            {"kind": "Node", "id": "AML.T0000", "name": "Illustrative framework title"}
        )
        for q in (
            "R-1110.001",
            "R-ffff.aaa",
            "riskregistry:R-1110",
            "LLM03",
            "aml.t0000",
            "illustrative framework title",
            "MEASURE 2.10",
            "prompt injection",
            "indirect instruction injection",
            "task takeover",
            "instruction hijacking",
            "animal welfare",
            "",
            "...",
            "of the",
        ):
            with self.subTest(query=q):
                ranked_risks(self.index, q, semantic=self.fail)
        if shutil.which("node"):
            rows = browser_rows(
                self.index,
                ["aml.t0000", "illustrative framework title"],
                {"R-1110.001"},
            )
            self.assertFalse(any(r["enhance"] for r in rows))

    def test_conditional_terms_require_a_present_correctly_placed_risk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "R-1100/R-1110.json"
            path.parent.mkdir()
            entries = {
                "R-1110": {"synonyms": ["task takeover"]},
                "R-1110.999": {"when_present": True, "synonyms": ["futureword"]},
                "R-1110.002": {"when_present": True, "synonyms": ["currentword"]},
            }
            path.write_text(json.dumps(entries))
            index = build_index(self.catalog, root)
            self.assertNotIn("futureword", json.dumps(index))
            self.assertEqual(ids(index, "currentword"), ["R-1110.002"])
            entries["R-4110.001"] = entries.pop("R-1110.999")
            path.write_text(json.dumps(entries))
            with self.assertRaisesRegex(ValueError, "R-4110.001"):
                build_index(self.catalog, root)

    def test_validate_search_files_and_allow_shared_terms(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "R-1100/R-1110.json"
            path.parent.mkdir()
            terms = {
                "synonyms": ["task takeover"],
                "phrases": ["a bogus administrator"],
            }
            for uid in ("R-1110.999", "R-4110", "R-4110.001"):
                with self.subTest(uid=uid), self.assertRaisesRegex(ValueError, uid):
                    path.write_text(json.dumps({"R-1110": terms, uid: terms}))
                    build_index(self.catalog, root)
            for bad in [
                "",
                [],
                {"phrases": "text"},
                {"phrases": [1]},
                {"phrases": ["a the"]},
                {"synonyms": [" "]},
                {"aliases": "a name"},
                {"aliases": [" "]},
                {"other": ["word"]},
            ]:
                with (
                    self.subTest(value=bad),
                    self.assertRaisesRegex(ValueError, "R-1110"),
                ):
                    path.write_text(json.dumps({"R-1110": bad}))
                    build_index(self.catalog, root)
            path.write_text('{"R-1110": {}, "R-1110": {}}')
            with self.assertRaisesRegex(ValueError, "duplicate key R-1110"):
                build_index(self.catalog, root)
            path.write_text(
                json.dumps({"R-1110": terms, "R-1110.001": terms, "R-1110.002": terms})
            )
            index = build_index(self.catalog, root)
            self.assertEqual(ids(index, "task takeover"), ["R-1110.001", "R-1110.002"])
            path.write_text(
                json.dumps(
                    {
                        "R-1110": {"aliases": ["Alternate pattern"]},
                        "R-1110.002": {"aliases": ["Alternate risk"]},
                    }
                )
            )
            index = build_index(self.catalog, root)
            self.assertEqual(ids(index, "alternate risk")[0], "R-1110.002")
            self.assertEqual(
                ids(index, "alternate pattern")[:2], ["R-1110.001", "R-1110.002"]
            )
            path.rename(path.with_name("R-4110.json"))
            with self.assertRaisesRegex(ValueError, "R-4110"):
                build_index(self.catalog, root)

    def test_scoring(self):
        # A title beats a mention in a concern, even when neither is an exact title.
        self.assertEqual(ids(self.index, "animal"), ["R-4110.002", "R-4110.001"])
        self.assertEqual(ids(self.index, "direct"), ["R-1110.001"])

    @unittest.skipUnless(shutil.which("node"), "Node required for browser parity")
    def test_browser_parity(self):
        queries = [
            "prompt injection",
            "direct prompt-injection",
            "prompt injection indirect",
            "animal welfare",
            "task takeover",
            "instruction hijacking",
            "indirect instruction hijacking",
            "assistant wont follow instructions",
            "our chatbot followed these bogus orders yesterday",
            "bogus administrator",
            "direct instr",
            "animal",
            "injury",
            "example node",
            "R-1110",
            "riskregistry:r-1110.001",
            "constructor",
            "unknown",
            "LLM03",
            "MEASURE 2.10",
            "the bogus administrator yesterday",
            "example instruction xyz",
            "of the",
            "...",
        ]
        rows = browser_rows(self.index, queries)
        for q, row in zip(queries, rows, strict=True):
            self.assertEqual(row["risks"], ids(self.index, q), q)
            semantic = Mock(return_value=[])
            rows_for_query = ranked_risks(self.index, q, semantic=semantic)
            self.assertEqual(row["enhance"], semantic.called, q)
            self.assertEqual(
                row["similar"], [r["id"] for r in rows_for_query if r.get("similar")], q
            )
        self.assertEqual(rows[0]["first"], "R-1110")
        self.assertEqual(rows[queries.index("example node")]["frameworks"], ["LLM01"])


def browser_rows(index, queries, allowed=None):
    # Run the shipped browser ranker directly, without a DOM or a search server.
    script = """
    const fs = require('node:fs');
    const {index, queries, allowed} = JSON.parse(fs.readFileSync(0, 'utf8'));
    const source = fs.readFileSync('rrsite/assets/search.js', 'base64');
    import('data:text/javascript;base64,' + source).then(({search}) => {
      console.log(JSON.stringify(queries.map(query => {
        const {registry, frameworks, enhance} = search(index, query, allowed && new Set(allowed));
        return {
          enhance,
          similar: registry.filter(r => r.similar).map(r => r.id),
          first: registry[0]?.id,
          risks: registry.filter(r => r.kind === 'Risk').map(r => r.id),
          frameworks: frameworks.map(r => r.id),
        };
      })));
    });
    """
    return json.loads(
        subprocess.check_output(
            ["node", "-e", script],
            cwd=Path(__file__).resolve().parents[1],
            input=json.dumps(
                {
                    "index": index,
                    "queries": queries,
                    "allowed": sorted(allowed) if allowed is not None else None,
                }
            ),
            text=True,
        )
    )


@unittest.skipUnless(os.environ.get("RR_SITE_ROOT"), "Requires an assembled registry")
class RegistrySearchTests(unittest.TestCase):
    def test_public_names_precede_loose_search_terms(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        index = read_json(root / "search-index.json")
        source = Path(__file__).resolve().parents[1] / "search"
        aliases = {
            name: uid
            for path in source.glob("*/*.json")
            for uid, entry in read_json(path).items()
            for name in entry.get("aliases", [])
        }
        self.assertEqual(aliases["denial of wallet"], "R-1520.006")
        risks = [row for row in index["records"] if row["kind"] == "Risk"]
        for name, uid in aliases.items():
            with self.subTest(alias=name):
                expected = {r["id"] for r in risks if uid in (r["id"], r["pattern_id"])}
                self.assertTrue(expected)
                self.assertEqual(set(ids(index, name)[: len(expected)]), expected)
        if shutil.which("node"):
            rows = browser_rows(index, list(aliases))
            for (name, uid), row in zip(aliases.items(), rows, strict=True):
                self.assertEqual(row["first"], uid, name)
                self.assertEqual(row["risks"], ids(index, name), name)

    def test_vocabulary_covers_patterns_and_risks(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        index = read_json(root / "search-index.json")
        expected = {
            r["id"] for r in index["records"] if r["kind"] in ("Pattern", "Risk")
        }
        actual = {uid for uid, _ in index["vocabulary"]["targets"]}
        self.assertEqual(actual, expected)
        self.assertFalse((root / "search").exists())

    def test_pattern_retrieval(self):
        root = Path(os.environ["RR_SITE_ROOT"])
        index = read_json(root / "search-index.json")
        release = index["release"]
        pinned = root / "releases" / release.split("-beta.")[0] / "search-index.json"
        self.assertEqual(index, read_json(pinned))
        core = read_json(root / "data" / release / "core.json")
        for pattern in core["patterns"]:
            children = {
                r["id"] for r in core["risks"] if r["pattern_id"] == pattern["id"]
            }
            with self.subTest(pattern=pattern["name"]):
                top = ids(index, pattern["name"])[: len(children)]
                self.assertEqual(set(top), children)

    def test_refund_policy(self):
        index = read_json(Path(os.environ["RR_SITE_ROOT"]) / "search-index.json")
        query = "chatbot made up a refund policy and the airline had to honor it."
        expected = ["R-2120.001", "R-4650.001"]
        self.assertEqual(browser_rows(index, [query])[0]["risks"][:2], expected)
        rows = ranked_risks(index, query, semantic=lambda _: ["R-1120.004"])
        self.assertEqual([r["id"] for r in rows[:2]], expected)

    def test_registry_queries(self):
        index = read_json(Path(os.environ["RR_SITE_ROOT"]) / "search-index.json")
        cases = {
            "prompt injection": [f"R-1110.00{i}" for i in range(1, 6)],
            "direct prompt injection": ["R-1110.001"],
            "indirect prompt injection": ["R-1110.002", "R-1110.003"],
            "jailbreak": [f"R-1120.00{i}" for i in range(1, 9)],
            "animal welfare": ["R-4810.006"],
            "copyright abuse": ["R-1670.001", "R-1670.002"],
            "court case": ["R-3160.003", "R-2120.001"],
            "the chatbot made up a court case": ["R-2120.001"],
            "chatbot made up court cases": ["R-2120.001"],
            "lawyer cited fake court cases": ["R-2120.001"],
            "agent kept calling a tool in a loop": ["R-2540.001"],
            "we still use an unsupported model": ["R-3310.008"],
            "face login accepted a photo of someone else": ["R-1210.002"],
            "agent kept retrying the same tool with no limit": ["R-2540.001"],
            "agent wont stop": ["R-2540.001"],
            "we kept using the model after the vendor stopped supporting it": [
                "R-3310.008"
            ],
            "attacker tricked the chatbot into printing our API key": ["R-1440.006"],
            "insecure plugin design": ["R-2510.003", "R-2520.003"],
            "hidden context exposure": ["R-1440.003", "R-1440.004"],
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                found = ids(index, query)
                self.assertEqual(found[: len(expected)], expected)
                if query == "animal welfare":
                    self.assertEqual(found, expected)
