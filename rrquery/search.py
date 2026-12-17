"""Rank risks from the release's compiled index. See rrsite/assets/search.js."""

import re
from collections import Counter


def words(text):
    return re.findall(r"[^\W_]+", text.lower())


def vocabulary_matches(vocabulary, tokens):
    """Best single expression per record. No reward for having more examples."""
    if not vocabulary:
        return {}
    query = set(tokens).difference(vocabulary["ignore"])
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


def ranked_risks(index, query):
    """Prefer identifiers, exact titles and complete patterns to lexical matches."""
    text = query.strip().lower().removeprefix("riskregistry:")
    tokens = words(text)
    phrase = " " + " ".join(tokens) + " "
    postings = [index["postings"].get(t, {}) for t in set(tokens)]
    hints = vocabulary_matches(
        index.get("vocabulary"), words(text.replace("’", "").replace("'", ""))
    )
    hits = []
    for item in index["records"]:
        if item["kind"] != "Risk":
            continue
        uid = item["id"]
        title = words(item["name"])
        parent = " " + " ".join(words(item["pattern"])) + " "
        score = 0
        if not text or uid.lower().startswith(text):
            priority = 0
        elif not tokens:
            continue
        elif title == tokens:
            priority = 1
        elif parent in phrase and all(
            word in title for word in phrase.replace(parent, " ", 1).split()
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
        hits.append((priority, -score, uid, item))
    # Loose suggestions add noise for exact lookups like "direct prompt injection".
    hits.sort()
    if hits and hits[0][0] <= 4:
        hits = [hit for hit in hits if hit[0] != 7]
    return [item for _, _, _, item in hits]
