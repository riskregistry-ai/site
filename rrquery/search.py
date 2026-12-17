"""Rank risks from the release's compiled index. See rrsite/assets/search.js."""

import re
from collections import Counter
from itertools import zip_longest

SUGGESTION_LIMIT = 5
CODE = re.compile(r"r-[0-9a-f.]+(?:@\S+)?|[a-z]*[ -]?[0-9][a-z0-9./-]*")


def words(text):
    return re.findall(r"[^\W_]+", text.lower())


def vocabulary_matches(vocabulary, query):
    """Best single expression per record. No reward for having more examples."""
    if not vocabulary:
        return {}
    counts = Counter(
        slot for word in query for slot in vocabulary["terms"].get(word, ())
    )
    best = {}
    for slot, common in counts.items():
        uid, size = vocabulary["targets"][slot]
        # Sørensen-Dice overlap. Single-word hints must match the whole query.
        similarity = 2 * common / (size + len(query))
        if similarity == 1 or common >= 2 and (common == size or similarity >= 0.6):
            best[uid] = max(best.get(uid, 0), similarity)
    return best


def keyword_suggestions(index, keywords):
    """Score overlap across examples and the risk's own fields."""
    scores, overlap = Counter(), Counter()
    specific = set()
    for word in keywords:
        for source in (index["postings"], index.get("hint_postings", {})):
            matches = source.get(word, {})
            scores.update(matches)
            overlap.update(matches.keys())
            if word not in index.get("common", ()):
                specific.update(matches)
    # Long incident descriptions often include many words outside the index.
    required = 2 if len(keywords) <= 4 else 3
    return sorted(
        (uid for uid in specific if overlap[uid] >= required),
        key=lambda uid: (-scores[uid], uid),
    )


def ranked_risks(index, query, *, semantic=None, allowed=None):
    """Prefer identifiers, exact titles and complete patterns to lexical matches."""
    text = query.strip().lower().removeprefix("riskregistry:")
    tokens = words(text)
    phrase = " " + " ".join(tokens) + " "
    postings = [index["postings"].get(t, {}) for t in set(tokens)]
    vocabulary = index.get("vocabulary") or {}
    # A published name outranks the same phrase used as a hint elsewhere.
    aliases = {
        uid
        for uid, names in vocabulary.get("aliases", {}).items()
        if any(words(name) == tokens for name in names)
    }
    keywords = set(words(text.replace("’", "").replace("'", "")))
    keywords.difference_update(vocabulary.get("ignore", ()))
    hints = vocabulary_matches(vocabulary, keywords)
    hits = []
    candidates = {}
    exact_record = False
    for item in index["records"]:
        if item["kind"] != "Risk":
            # Framework codes also include punctuation and words (e.g.
            # AML.T0000, appendix-a.1.1). Check the release's identifiers.
            if item["id"].lower() == text or item["name"].lower() == text:
                exact_record = True
            continue
        uid = item["id"]
        if allowed is None or uid in allowed:
            candidates[uid] = item
        title = words(item["name"])
        parent = " " + " ".join(words(item["pattern"])) + " "
        score = 0
        if not text or uid.lower().startswith(text):
            priority = 0
        elif not keywords:
            continue
        elif title == tokens or uid in aliases:
            priority = 1
        elif item["pattern_id"] in aliases or (
            parent in phrase
            and all(word in title for word in phrase.replace(parent, " ", 1).split())
        ):
            # An entire pattern may supply part of the query. Any qualifiers
            # must occur in the risk name, not just in an incidental mention.
            priority = 2
        elif hints.get(uid) == 1:
            priority = 3
        elif hints.get(item["pattern_id"]) == 1:
            priority = 4
        elif all(uid in docs for docs in postings):
            priority = 5
            score = sum(docs[uid] for docs in postings)
        elif phrase.rstrip() in " " + " ".join(title):
            # Keep incomplete title searches useful while the reader types.
            priority = 6
        elif uid in hints:
            priority = 7
            score = hints[uid]
        else:
            continue
        hits.append((priority, -score, uid))
    # Decide precision before filtering, so narrowing a precise search cannot
    # turn it into a different query.
    hits.sort()
    best = hits[0][0] if hits else 8
    result = []
    for priority, _, uid in hits:
        if uid in candidates and (best > 4 or priority != 7):
            result.append(candidates.pop(uid))
    if best <= 4 or exact_record or not keywords or CODE.fullmatch(text):
        return result

    # Alternate rankings rather than comparing BM25 scores with cosine scores.
    # A full-text match can still benefit from a cross-example match ("court
    # case"), but doesn't need a semantic lookup.
    lexical = keyword_suggestions(index, keywords) if len(keywords) >= 2 else []
    enhance = best > 6 and (
        len(keywords) > 1 or any(len(word) >= 4 for word in keywords)
    )
    related = semantic(query) if semantic and enhance else []
    # Short keyword queries favour term overlap. For longer descriptions
    # give the first suggestion to the meaning of the full sentence.
    first, second = (lexical, related) if len(keywords) <= 4 else (related, lexical)
    remaining = SUGGESTION_LIMIT
    for pair in zip_longest(
        (uid for uid in first if uid in candidates),
        (uid for uid in second if uid in candidates),
    ):
        for uid in pair:
            if uid in candidates:
                result.append({**candidates.pop(uid), "similar": True})
                remaining -= 1
                if not remaining:
                    return result
    return result
