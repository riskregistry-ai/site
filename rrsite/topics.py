"""Curated reading paths, with causal steps checked against the public graph."""

from itertools import pairwise

from .catalog import read_json


def load_topics(folder, rr, labels, questions):
    guides = {}
    for file in sorted(folder.glob("*.json")):
        item = read_json(file)
        pattern = item["pattern"]
        if pattern not in labels:
            continue  # Small distributions may omit the whole pattern.
        ids = item["chain"] + item["related"]
        # Partial distributions cannot show a guide spanning absent patterns.
        # A missing leaf in a supplied pattern is still an editorial error.
        if any("." in rid and rid.split(".")[0] not in rr.types for rid in ids):
            continue
        for rid in ids:
            if rr.types.get(rid) != "Risk":
                raise ValueError(f"{file}: missing risk {rid}")
        if pattern in guides or len(ids) != len(set(ids)) or len(item["chain"]) < 2:
            raise ValueError(f"{file}: duplicate topic or risk, or incomplete example")
        steps = []
        for start, end in pairwise(item["chain"]):
            matches = [
                (label, edge)
                for label, other, edge in rr.edges[start]
                if other["id"] == end and label in ("causes", "enables", "exploited_by")
            ]
            if len(matches) != 1:
                raise ValueError(f"{file}: unsupported causal step {start} to {end}")
            label, edge = matches[0]
            steps.append(dict(edge, direction=label, next_id=end))
        references = []
        for edition, node, rid in item["frameworks"]:
            if edition not in rr.editions:
                continue
            if rid not in ids or not any(
                key == edition
                and nid == node
                and link["basis"] == "direct"
                and not link["secondary"]
                for key, nid, link in rr.mappings[rid]
            ):
                raise ValueError(
                    f"{file}: missing direct mapping {edition}/{node}/{rid}"
                )
            references.append({"edition": edition, "node": node, "risk": rid})
        groups = []
        for cls in rr.core["classes"]:
            members = [rid for rid in ids if rr.parents[rid][0]["id"] == cls["id"]]
            if members:
                groups.append({"name": cls["name"], "id": cls["id"], "risks": members})
        guides[pattern] = dict(
            item,
            path="/topics/" + file.stem,
            label=labels[pattern],
            groups=groups,
            steps=steps,
            frameworks=references,
            patterns=sorted({rr.records[r]["pattern_id"] for r in ids}),
            questions=[
                {"anchor": a, "question": q, "answer": b}
                for a, q, b in questions[pattern]
            ],
        )
    return guides
