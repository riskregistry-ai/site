// Risk ranking mirrors rrquery/search.py. The build scores the risk text
// and indexes the vocabulary separately.
function words(text) {
  return text.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
}

// Score each synonym or incident phrase separately. Complete pattern
// matches may find all its risks, partial ones only the pattern itself.
function vocabularyMatches(vocabulary, tokens) {
  const best = new Map();
  if (!vocabulary) return best;
  const query = new Set(tokens.filter((t) => !vocabulary.ignore.includes(t)));
  const counts = new Map();
  for (const token of query) {
    if (!Object.hasOwn(vocabulary.terms, token)) continue;
    for (const slot of vocabulary.terms[token]) {
      counts.set(slot, (counts.get(slot) || 0) + 1);
    }
  }
  for (const [slot, common] of counts) {
    const [id, size] = vocabulary.targets[slot];
    const similarity = (2 * common) / (size + query.size);
    if (
      similarity === 1 ||
      (common >= 2 && (common === size || similarity >= 0.6))
    ) {
      best.set(id, Math.max(best.get(id) || 0, similarity));
    }
  }
  return best;
}

export function search(index, query, allowed = null) {
  const text = query
    .trim()
    .toLowerCase()
    .replace(/^riskregistry:/, "");
  const tokens = words(text);
  const phrase = " " + tokens.join(" ") + " ";
  const postings = [...new Set(tokens)].map((t) => index.postings[t]);
  const hints = vocabularyMatches(
    index.vocabulary,
    words(text.replace(/['’]/gu, "")),
  );
  const registry = [];
  const frameworks = [];

  for (const item of index.records) {
    const risk = item.kind === "Risk";
    if (allowed && !risk) continue;
    const title = words(item.name);
    const id = item.id.toLowerCase();
    let priority;
    let score = 0;
    if (!text || id.startsWith(text)) {
      priority = id === text ? -1 : 0;
    } else if (!tokens.length) {
      continue;
    } else if (title.join(" ") === tokens.join(" ")) {
      priority = 1;
    } else if (risk) {
      const parent = " " + words(item.pattern).join(" ") + " ";
      if (
        phrase.includes(parent) &&
        words(phrase.replace(parent, " ")).every((t) => title.includes(t))
      ) {
        priority = 2;
      } else if (hints.get(item.id) === 1) {
        priority = 3;
      } else if (hints.get(item.pattern_id) === 1) {
        priority = 4;
      } else if (postings.every((docs) => docs?.[item.id])) {
        priority = 5;
        score = postings.reduce((sum, docs) => sum + docs[item.id], 0);
      } else if ((" " + title.join(" ")).includes(phrase.trimEnd())) {
        priority = 6;
      } else if (hints.has(item.id)) {
        priority = 7;
        score = hints.get(item.id);
      } else {
        continue;
      }
    } else if (item.kind === "Pattern" && hints.has(item.id)) {
      score = hints.get(item.id);
      priority = score === 1 ? 3 : 7;
    } else {
      const fields = [id, item.name, item.description, item.text]
        .join(" ")
        .toLowerCase();
      if (!tokens.every((t) => fields.includes(t))) continue;
      priority = item.name.toLowerCase().includes(text) ? 8 : 9;
    }
    const group =
      item.kind === "Framework" || item.kind === "Node" ? frameworks : registry;
    group.push({ item, priority, score });
  }

  function ranked(hits) {
    return hits
      .sort(
        (a, b) =>
          a.priority - b.priority ||
          b.score - a.score ||
          (a.item.id < b.item.id ? -1 : a.item.id > b.item.id ? 1 : 0),
      )
      .map((hit) => hit.item);
  }
  // Decide whether to add loose suggestions before applying the same
  // class and edition filters as the query service.
  const precise = registry.some(
    ({ item, priority }) => item.kind === "Risk" && priority <= 4,
  );
  const matches = registry.filter(
    ({ item, priority }) =>
      (!precise || priority !== 7) && (!allowed || allowed.has(item.id)),
  );
  return { registry: ranked(matches), frameworks: ranked(frameworks) };
}
