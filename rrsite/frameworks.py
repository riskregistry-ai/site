"""Display order and cross-references for framework pages."""

import re
from collections import defaultdict

from .catalog import FIT


def ordered(rows):
    """Compare each numeric component as a number, leaving the release untouched."""

    def key(row):
        return [
            int(part) if part.isdecimal() else part
            for part in re.split(r"(\d+)", row["id"].casefold())
        ]

    return sorted(rows, key=key)


def part_numbers(node):
    """Match the numbered parts and anchors on this node's page."""
    return {
        claim["id"]: number
        for number, claim in enumerate(ordered(node["claims"]), start=1)
    }


def coverage_types(editions):
    present = {
        fit for edition in editions for fit, count in edition["counts"].items() if count
    }
    return [fit for fit in FIT if fit in present]


def gap_examples(node):
    """Find explicit gaps within a part, not every difference with one risk."""
    examples = defaultdict(dict)
    for link in node["mappings"]:
        if link["basis"] != "direct" or link["secondary"]:
            continue
        for case in link["regions"]["upstream_only"]:
            if case["extent"] == "part" and "uncovered" in case.get("covered_by", []):
                examples[case["situation"]].setdefault(case["text"], link["risk_id"])
    return examples


def coverage_parts(edition, node, nodes):
    """Show the cited obligations, including those without a mapping of their own."""
    examples = gap_examples(node)
    parent = next(
        (
            link["evidences"]["parent"]
            for link in node["mappings"]
            if link.get("evidences")
        ),
        None,
    )
    parent_node = nodes.get((edition, parent))
    parents = coverage_parts(edition, parent_node, nodes) if parent_node else []
    parts = []
    for number, claim in enumerate(ordered(node["claims"]), start=1):
        cited = [
            part
            for part in parents
            if part["claim"]["id"] in claim.get("evidences", [])
        ]
        gaps = examples.get(claim["id"], {})
        inherited = any(p["status"] in {"uncovered", "partial"} for p in cited)
        status = claim["kind"]
        if (
            status == "covered"
            and node["fit"] == "partial"
            and (gaps or claim.get("local_remainder_uncovered") or inherited)
        ):
            status = "partial"
        parts.append(
            {
                "number": number,
                "claim": claim,
                "status": status,
                "examples": gaps,
                "parent": parent,
                "cited": cited,
            }
        )
    return parts
