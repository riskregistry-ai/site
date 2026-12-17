// Risk ranking mirrors rrquery/search.py, up to optional semantic retrieval.
const suggestionLimit = 5;
const code = /^(?:r-[0-9a-f.]+(?:@\S+)?|[a-z]*[ -]?[0-9][a-z0-9./-]*)$/u;

function words(text) {
  return text.toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
}

// Score each synonym or incident phrase separately. Complete pattern
// matches may find all its risks, partial ones only the pattern itself.
function vocabularyMatches(vocabulary, query) {
  const best = new Map();
  if (!vocabulary) return best;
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

function keywordSuggestions(index, keywords, candidates) {
  const scores = new Map();
  for (const word of keywords) {
    const specific = !index.common?.includes(word);
    for (const source of [index.postings, index.hint_postings]) {
      for (const [id, value] of Object.entries(source?.[word] || {})) {
        if (!candidates.has(id)) continue;
        const hit = scores.get(id) || {
          item: candidates.get(id),
          priority: 0,
          score: 0,
          overlap: 0,
        };
        hit.score += value;
        hit.overlap++;
        if (specific) hit.specific = true;
        scores.set(id, hit);
      }
    }
  }
  return [...scores.values()].filter(
    ({ overlap, specific }) =>
      specific && overlap >= (keywords.size <= 4 ? 2 : 3),
  );
}

export function search(index, query, allowed = null) {
  const text = query
    .trim()
    .toLowerCase()
    .replace(/^riskregistry:/, "");
  const tokens = words(text);
  const phrase = " " + tokens.join(" ") + " ";
  const aliases = new Set();
  for (const [id, names] of Object.entries(index.vocabulary?.aliases || {})) {
    if (names.some((name) => words(name).join(" ") === tokens.join(" "))) {
      aliases.add(id);
    }
  }
  const postings = [...new Set(tokens)].map((t) => index.postings[t]);
  const keywords = new Set(
    words(text.replace(/['’]/gu, "")).filter(
      (word) => !index.vocabulary?.ignore.includes(word),
    ),
  );
  const hints = vocabularyMatches(index.vocabulary, keywords);
  const registry = [];
  const frameworks = [];
  const candidates = new Map();
  let exactRecord = false;

  for (const item of index.records) {
    const risk = item.kind === "Risk";
    const id = item.id.toLowerCase();
    if (!risk && (id === text || item.name.toLowerCase() === text))
      exactRecord = true;
    if (allowed && !risk) continue;
    if (risk && (!allowed || allowed.has(item.id)))
      candidates.set(item.id, item);
    const title = words(item.name);
    let priority;
    let score = 0;
    if (!text || id.startsWith(text)) {
      priority = id === text ? -1 : 0;
    } else if (!keywords.size) {
      continue;
    } else if (title.join(" ") === tokens.join(" ") || aliases.has(item.id)) {
      priority = 1;
    } else if (risk) {
      const parent = " " + words(item.pattern).join(" ") + " ";
      if (
        aliases.has(item.pattern_id) ||
        (phrase.includes(parent) &&
          words(phrase.replace(parent, " ")).every((t) => title.includes(t)))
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
  const best = registry.reduce(
    (min, { item, priority }) =>
      item.kind === "Risk" ? Math.min(min, priority) : min,
    8,
  );
  const matches = registry.filter(
    ({ item, priority }) =>
      (best > 4 || priority !== 7) && (!allowed || allowed.has(item.id)),
  );
  const result = ranked(matches);
  const suggest =
    best > 4 && !exactRecord && keywords.size > 0 && !code.test(text);
  if (suggest && keywords.size >= 2) {
    for (const item of result) candidates.delete(item.id);
    const extra = ranked(keywordSuggestions(index, keywords, candidates));
    for (const item of extra.slice(0, suggestionLimit)) {
      result.push({ ...item, similar: true });
    }
  }
  const enhance =
    suggest && best > 6 && (keywords.size > 1 || [...keywords][0].length >= 4);
  return { registry: result, frameworks: ranked(frameworks), enhance };
}
