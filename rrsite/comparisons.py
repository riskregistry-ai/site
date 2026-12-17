"""Join two public crosswalks for counts and resolve an editor's selected examples."""

from collections import defaultdict

from .catalog import node_label
from .content import SiteCopy
from .frameworks import ordered


def direct_decisions(edition):
    return {
        node["id"]: {
            link["risk_id"]: link["relation"]
            for link in node["mappings"]
            if link["basis"] == "direct" and not link["secondary"]
        }
        for node in edition["nodes"]
    }


def overview(edition, left, right):
    by_risk = defaultdict(set)
    for node, decisions in right.items():
        for risk in decisions:
            by_risk[risk].add(node)

    shared = set()
    rows = []
    for node in ordered(edition["nodes"]):
        key = node["id"]
        risks = left[key]
        common = risks.keys() & by_risk.keys()
        shared.update(common)
        rows.append(
            {
                "id": key,
                "name": node_label(edition["id"], node),
                "risks": len(risks),
                "shared": len(common),
                "entries": len({entry for risk in common for entry in by_risk[risk]}),
            }
        )
    return len(shared), rows


def decision(index, node, risk):
    if node == "-":
        return None
    if risk not in index.get(node, {}):
        raise ValueError(f"No primary direct decision for {node} and {risk}")
    return {"node": node, "relation": index[node][risk]}


def examples(copy, rr, left, right):
    for key in copy.entries:
        if not key.startswith("example."):
            continue
        slug = key.split(".")[1]
        title, _, body = copy.text(key).partition("\n\n")
        if not body:
            raise ValueError(f"Expected a heading and explanation in {key}")
        decisions = []
        for line in copy.text("decisions." + slug).splitlines():
            a, risk, b = line.split()
            if a == b == "-":
                raise ValueError(f"Missing decisions for {risk}")
            decisions.append(
                {
                    "risk": risk,
                    "left": decision(left, a, risk),
                    "right": decision(right, b, risk),
                    "name": rr.records[risk]["name"],
                }
            )
        yield {
            "id": slug,
            "title": title,
            "body": body,
            "decisions": decisions,
            "highlight": copy.entries.get("highlight." + slug),
        }


def load_comparisons(directory, rr):
    articles = []
    pairs = set()
    for source in sorted(directory.glob("*.md")):
        left_id, right_id = source.stem.split("--")
        pair = frozenset((left_id, right_id))
        if len(pair) != 2 or pair in pairs:
            raise ValueError(f"Duplicate comparison or edition in {source.name}")
        pairs.add(pair)
        if not pair.issubset(rr.editions):
            continue
        left, right = rr.editions[left_id], rr.editions[right_id]
        a, b = direct_decisions(left), direct_decisions(right)
        shared, rows = overview(left, a, b)
        try:
            copy = SiteCopy(source.read_text(encoding="utf-8"))
            cases = list(examples(copy, rr, a, b))
            if not cases:
                raise ValueError("Expected at least one worked example")
            articles.append(
                {
                    "path": f"/compare/{left_id}/{right_id}",
                    "title": copy.text("title"),
                    "intro": copy.text("intro"),
                    "scope": copy.text("scope"),
                    "left": {
                        "id": left_id,
                        "name": left["name"],
                        "label": copy.text("left"),
                    },
                    "right": {
                        "id": right_id,
                        "name": right["name"],
                        "label": copy.text("right"),
                    },
                    "shared": shared,
                    "rows": rows,
                    "examples": cases,
                    "use": copy.text("use"),
                }
            )
        except ValueError as error:
            raise ValueError(f"{source.name}: {error}") from error
    return articles
