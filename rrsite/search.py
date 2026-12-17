"""Compile one release's public search data, shared by the browser and lookup."""

import math
import re
from collections import Counter, defaultdict

from .catalog import canonical_id, edition_path, node_label, node_path, record_path
from .vocabulary import compile_terms

# BM25F. Normalize each field against its own average length before combining
# frequencies. A short title and a long concern have very different lengths.
K1, B = 1.2, 0.75
FIELDS = {
    "name": 4,
    "description": 2,
    "control": 1.5,
    "object_of_control": 1.5,
    "protective_regime": 1.5,
    "protected_subject": 1.5,
    "concern": 1,
}


def postings(risks):
    """Store each term's score contribution once, in integer millionths."""
    frequencies = defaultdict(Counter)
    for field, weight in FIELDS.items():
        counts = {
            risk["id"]: Counter(re.findall(r"[^\W_]+", risk[field].lower()))
            for risk in risks
            if risk.get(field)
        }
        if not counts:
            continue
        average = sum(row.total() for row in counts.values()) / len(counts)
        for uid, row in counts.items():
            if row:
                length = 1 - B + B * row.total() / average
                for term, count in row.items():
                    frequencies[term][uid] += weight * count / length

    result = {}
    for term, docs in frequencies.items():
        # Document frequency is the number of risks in this posting list.
        idf = math.log1p((len(risks) - len(docs) + 0.5) / (len(docs) + 0.5))
        result[term] = {
            uid: round(1_000_000 * idf * (1 + K1) * tf / (K1 + tf))
            for uid, tf in docs.items()
        }
    return result


def build_index(catalog, search_dir=None):
    records = []
    for uid, item in catalog.records.items():
        row = {
            "id": canonical_id(uid),
            "name": item["name"],
            "kind": catalog.types[uid],
            "url": record_path(uid),
            "description": item["description"],
        }
        if row["kind"] == "Risk":
            parent = catalog.records[item["pattern_id"]]
            row.update(pattern_id=parent["id"], pattern=parent["name"])
        records.append(row)

    # Keep publisher terminology searchable in its own records. A mapping
    # does not make a publisher's title a synonym for every linked risk.
    for key, edition in catalog.editions.items():
        records.append(
            {
                "id": key,
                "kind": "Framework",
                "name": edition["name"],
                "url": edition_path(key),
                "description": edition["axis"],
            }
        )
        for node in edition["nodes"]:
            label = node_label(key, node)
            records.append(
                {
                    "id": node["id"],
                    "kind": "Node",
                    "name": label,
                    "url": node_path(key, node["id"]),
                    "description": edition["name"],
                    "text": key if label == node["name"] else f"{key} {node['name']}",
                }
            )
    return {
        "release": catalog.version,
        "records": records,
        "vocabulary": compile_terms(catalog, search_dir) if search_dir else None,
        "postings": postings(catalog.core["risks"]),
    }
