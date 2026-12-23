"""Render the ordered excerpts from a public registry edition."""

from collections import defaultdict
from itertools import pairwise


def annotate(edition, node):
    if edition == "iso_42001" or not node.get("passages"):
        return []
    parts = node["passages"]
    texts = {(p["owner"], p["id"]): p["text"] for p in parts}
    selections = defaultdict(list)
    by_claim = defaultdict(list)
    companions = set()

    def locate(source):
        key = source["owner"], source["passage"]
        start, end = source["start"], source["end"]
        text = texts[key]
        if not 0 <= start < end <= len(text) or text[start:end] != source["quote"]:
            raise ValueError(f"Invalid source span: {edition}/{node['id']}/{key}")
        return key, start, end

    for link in node["mappings"]:
        risk = link["risk_id"]
        if link["basis"] == "companion":
            companions.add(risk)
        for cid in link["claims"]:
            by_claim[cid].append(risk)
        for source in link.get("sources", []):
            key, start, end = locate(source)
            selections[key].append((start, end, [risk], False))

    # A mapping-specific quote narrows only its own overlapping claim span.
    pins = {k: rows.copy() for k, rows in selections.items()}
    for claim in node["claims"]:
        for source in claim["sources"]:
            key, start, end = locate(source)
            narrowed = {
                ids[0] for a, b, ids, _ in pins.get(key, ()) if a < end and start < b
            }
            ids = [
                rid
                for rid in by_claim[claim["id"]]
                if rid not in narrowed
                and (
                    claim["kind"] == "covered"
                    or (claim["kind"] == "framing" and rid in companions)
                )
            ]
            selections[key].append((start, end, ids, claim["kind"] == "uncovered"))

    return [
        {
            "owner": p["owner"],
            "runs": runs(p, selections[p["owner"], p["id"]], companions),
        }
        for p in parts
    ]


def runs(passage, spans, companions):
    """Split where associations change. Preserve the publisher's own ellipses."""
    omissions = {(m["start"] - 1, m["end"] + 1): m for m in passage["omissions"]}
    cuts = sorted({i for a, b, *_ in [*spans, *omissions] for i in (a, b)})
    result = []
    for a, b in pairwise(cuts):
        active = [
            (ids, gap) for start, end, ids, gap in spans if start <= a and b <= end
        ]
        ids = sorted({rid for links, _ in active for rid in links})
        gap = not ids and any(g for _, g in active)
        text = passage["text"][a:b]
        if (a, b) in omissions:
            result.append(
                {
                    "omitted": omissions[a, b]["words"],
                    "original": omissions[a, b]["text"],
                    "text": text,
                }
            )
        elif result and result[-1].get("ids") == ids and result[-1]["gap"] == gap:
            result[-1]["text"] += text
        else:
            result.append(
                {
                    "text": text,
                    "ids": ids,
                    "gap": gap,
                    "context": bool(companions.intersection(ids)),
                }
            )
    return result
