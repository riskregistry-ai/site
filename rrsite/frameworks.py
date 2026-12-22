"""Display order and cross-references for framework pages."""

import re
from collections import Counter, defaultdict

from .catalog import FIT, node_label


def node_reference(short_name, edition, node, text, *, include_label=True):
    """Use printed references in prose and retain the source IDs on the records."""
    code = node["id"]
    label = node_label(edition["id"], node)
    if edition["id"] == "nist_rmf":
        if code.startswith("PLAYBOOK-"):
            return text("node.playbook", edition=short_name, label=label)
        if code.startswith("nist-"):
            return text("node.nist_profile", label=label)
    if edition["id"] == "ibm" and code.startswith("atlas-"):
        return f"{short_name} {label}"
    if edition["id"] == "iso_42001" and code.startswith("clause_"):
        code = text("node.clause", number=code.removeprefix("clause_"))
    if match := re.fullmatch(r"owasp_llm_([0-9]{4})", edition["id"]):
        reference = text("node.owasp_llm", code=code, year=match[1])
    else:
        reference = f"{short_name} {code}"
    return f"{reference} ({label})" if include_label else reference


def _count(text, key, count):
    return text(key + ("_one" if count == 1 else ""), count=count)


def edition_summary(text, edition):
    return text(
        "edition.summary",
        edition=edition["name"],
        nodes=_count(text, "edition.node_count", len(edition["nodes"])),
        risks=_count(text, "edition.risk_count", edition["risk_count"]),
    )


def node_summary(text, short_name, edition, node):
    """Describe link types separately from the release's coverage assessment."""
    reference = node_reference(short_name, edition, node, text)
    links = node["mappings"]
    coverage = text("node." + node["fit"], node=reference)
    if not links:
        return coverage

    counts = Counter()
    for link in links:
        kind = link["basis"]
        if kind == "direct":
            kind = "secondary" if link["secondary"] else link["relation"]
        counts[kind] += 1
    risks = _count(text, "edition.risk_count", len(links))
    if len(counts) > 1:
        parts = [_count(text, "node." + kind, n) for kind, n in counts.most_common()]
        parts[-2:] = [text("node.and", first=parts[-2], last=parts[-1])]
        summary = text("node.breakdown", risks=risks, parts=", ".join(parts))
    elif counts["evidence"]:
        summary = text("node.evidence_only", risks=risks)
    else:
        summary = text("node.summary", risks=risks)
    return f"{coverage} {summary}"


def link_summary(text, short_name, edition, node, link, item):
    """A mapping must stand on its own when quoted outside the comparison table."""
    reference = node_reference(short_name, edition, node, text)
    risk = f"{item['name']} ({item['id']})"
    if link["basis"] != "direct":
        return text("link.context", basis=link["basis"], node=reference, risk=risk)
    control = node["axis"] == "control"
    if link["relation"] == "equivalent":
        return text(
            "link.equivalent_control" if control else "link.equivalent",
            risk=risk,
            node=reference,
        )
    return text(
        "link.control" if control else "link.direct",
        risk=risk,
        relation=text("relation." + link["relation"]),
        node=reference,
    )


def ordered(rows):
    """Sort framework nodes by ID, comparing numeric components as numbers."""

    def key(row):
        return [
            int(part) if part.isdecimal() else part
            for part in re.split(r"(\d+)", row["id"].casefold())
        ]

    return sorted(rows, key=key)


def numbered_claims(node):
    """Number parts in release order. Claim IDs are labels, not positions."""
    return enumerate(node["claims"], start=1)


def part_numbers(node):
    """Match the numbered parts and anchors on this node's page."""
    return {claim["id"]: number for number, claim in numbered_claims(node)}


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
    for number, claim in numbered_claims(node):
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


def gap_summaries(parts):
    """One example per part. Keep the full analysis in publisher order below."""
    seen = set()
    for part in parts:
        if part["status"] not in {"partial", "uncovered"}:
            continue
        claim = part["claim"]
        if part["status"] == "uncovered":
            example = (
                claim.get("inverted") or claim.get("reason") or claim.get("control")
            )
        else:
            example = next(iter(part["examples"]), None)
            if not example and part["cited"]:
                example = next((text for _, text in gap_summaries(part["cited"])), None)
            example = example or claim.get("reason")
        if example and example not in seen:
            seen.add(example)
            yield part["number"], example
