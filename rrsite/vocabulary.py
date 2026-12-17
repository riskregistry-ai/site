"""Compile the site's search hints. The public distribution remains unchanged."""

import json
import re
from collections import defaultdict

# Keep negation and meaningful short words (e.g. "made up"). Send the same
# small list to both matchers, so query processing agrees with the build.
IGNORE = [
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "for",
    "from",
    "to",
    "at",
    "by",
    "with",
    "in",
    "on",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "this",
    "that",
    "it",
    "its",
    "i",
    "we",
    "our",
    "me",
    "my",
    "you",
    "your",
    "their",
    "how",
    "who",
    "where",
    "when",
    "why",
    "what",
    "do",
    "does",
    "did",
    "s",
]


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key}")
        result[key] = value
    return result


def load_terms(catalog, root):
    """Check placement against the selected release, without inferring it from digits."""
    if not root.is_dir():
        raise ValueError(f"Missing search directory: {root}")
    for path in sorted(root.rglob("*.json")):
        pattern = path.stem
        record = catalog.records.get(pattern, {})
        if (
            catalog.types.get(pattern) != "Pattern"
            or path.parent != root / record["domain_id"]
        ):
            raise ValueError(f"{path}: unknown or misplaced pattern {pattern}")
        try:
            entries = json.loads(
                path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys
            )
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if not isinstance(entries, dict) or pattern not in entries:
            raise ValueError(f"{path}: expected an entry for {pattern}")
        for uid, fields in entries.items():
            if (
                uid != pattern
                and catalog.records.get(uid, {}).get("pattern_id") != pattern
            ):
                raise ValueError(f"{path}: unknown or misplaced risk {uid}")
            if (
                not isinstance(fields, dict)
                or not fields
                or fields.keys() - {"synonyms", "phrases"}
            ):
                raise ValueError(f"{path}: invalid search fields for {uid}")
            for name, values in fields.items():
                if not isinstance(values, list) or not values:
                    raise ValueError(f"{path}: expected a list of {name} for {uid}")
                for value in values:
                    if not isinstance(value, str) or not value.strip():
                        raise ValueError(f"{path}: invalid {name} for {uid}")
                    yield uid, value


def compile_terms(catalog, root):
    """Keep expression matches separate and group words per record for BM25F."""
    targets = []
    terms = defaultdict(list)
    examples = defaultdict(list)
    for uid, value in load_terms(catalog, root):
        text = value.lower().replace("’", "").replace("'", "")
        examples[uid].append(text)
        tokens = sorted(set(re.findall(r"[^\W_]+", text)).difference(IGNORE))
        if not tokens:
            raise ValueError(f"Empty search expression for {uid}: {value!r}")
        for token in tokens:
            terms[token].append(len(targets))
        targets.append((uid, len(tokens)))
    return {"ignore": IGNORE, "targets": targets, "terms": terms}, examples
