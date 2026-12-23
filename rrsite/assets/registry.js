"use strict";

(() => {
  const get = (selector) => document.querySelector(selector);
  const all = (selector) => Array.from(document.querySelectorAll(selector));
  const { base, version } = document.body.dataset;
  // Relative imports and fetches do not inherit the script's build query.
  const assetQuery = new URL(document.currentScript.src).search;
  const messages = /* site messages */ {};
  function message(key, values) {
    return messages[key].replace(/{{\s*(\w+)\s*}}/g, (_, name) => values[name]);
  }

  const modes = ["system", "light", "dark"];
  const toggle = get("#theme");
  const scheme = window.matchMedia("(prefers-color-scheme: dark)");
  let mode = "system";
  try {
    const saved = localStorage.getItem("rr-theme");
    if (modes.includes(saved)) mode = saved;
  } catch {
    /* Anonymous reading also works without local storage. */
  }
  function theme() {
    const active =
      mode === "system" ? (scheme.matches ? "dark" : "light") : mode;
    document.documentElement.dataset.theme = active;
    const next = modes[(modes.indexOf(mode) + 1) % modes.length];
    const title = message("theme", {
      mode: messages["theme." + mode],
      next: messages["theme." + next],
    });
    toggle.title = title;
    toggle.setAttribute("aria-label", title);
    for (const icon of toggle.querySelectorAll("svg"))
      icon.toggleAttribute("hidden", icon.dataset.icon !== mode);
    toggle.hidden = false;
  }
  theme();
  scheme.addEventListener("change", theme);
  toggle.addEventListener("click", () => {
    mode = modes[(modes.indexOf(mode) + 1) % modes.length];
    theme();
    try {
      localStorage.setItem("rr-theme", mode);
    } catch {
      /* Page-only choice. */
    }
  });

  for (const button of all("[data-copy]")) {
    if (!navigator.clipboard) continue;
    button.hidden = false;
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        button.textContent = messages.copied;
      } catch {
        button.textContent = messages.copy_failed;
      }
    });
  }

  function boundedValue(field) {
    if (field.value.length > field.maxLength)
      field.value = field.value.slice(0, field.maxLength).replace(/[\uD800-\uDBFF]$/, "");
    return field.value;
  }

  function jump(value) {
    const match =
      /^(?:riskregistry:)?(R-[0-9a-f]{4}(?:\.[0-9a-f]{3})?)(?:@([a-z0-9][a-z0-9._-]{0,31}))?$/i.exec(
        value.trim(),
      );
    if (!match) return false;
    const target = match[2] ? "/releases/" + match[2] : base;
    location.assign(target + "/" + match[1].toUpperCase());
    return true;
  }
  const form = get("[data-search]");
  if (form) {
    form.hidden = false;
    form.addEventListener("submit", (event) => {
      if (jump(boundedValue(get("#q")))) event.preventDefault();
    });
  }
  const findNode = get("#find-node");
  if (findNode) {
    const rows = all("tr[data-fit]");
    const coverage = get("#coverage");
    get("[data-node-filter]").hidden = false;
    const action = get("[data-gap-action]");
    function filterNodes() {
      const term = boundedValue(findNode).trim().toLowerCase();
      let count = 0;
      for (const row of rows) {
        row.hidden = Boolean(
          (coverage.value === "gaps"
            ? !["partial", "none"].includes(row.dataset.fit)
            : coverage.value && row.dataset.fit !== coverage.value) ||
          !row.cells[0].textContent
            .toLowerCase()
            .includes(term),
        );
        if (!row.hidden) count++;
      }
      get("#node-count").textContent = message("nodes", {
        count,
        total: rows.length,
      });
    }
    findNode.addEventListener("input", filterNodes);
    coverage.addEventListener("change", () => {
      if (action && (coverage.value === "gaps" || location.hash === "#gaps"))
        history.replaceState(null, "", location.pathname + location.search +
          (coverage.value === "gaps" ? "#gaps" : ""));
      filterNodes();
    });
    if (action) {
      action.hidden = false;
      function showGaps() {
        findNode.value = "";
        coverage.value = "gaps";
        filterNodes();
      }
      action.querySelector("a").addEventListener("click", showGaps);
      window.addEventListener("hashchange", () => {
        if (location.hash === "#gaps") showGaps();
        else if (coverage.value === "gaps") {
          coverage.value = "";
          filterNodes();
        }
      });
      if (location.hash === "#gaps") showGaps();
    }
    filterNodes();
  }

  const tree = get("#tree");
  if (!tree) return;
  const params = new URLSearchParams(location.search);
  const q = get("#q"),
    results = get("#search-results"),
    count = get("#count");
  const leaves = all("#tree li[data-id]");
  const branches = all("#tree details").reverse();
  const controls = get("#open-control");
  const filters = all("#filters select");
  get("#filters").hidden = false;
  q.value = params.get("q") || "";
  if (jump(boundedValue(q))) return;
  for (const field of filters) {
    field.value = params.get(field.id) || "";
    if (field.selectedIndex === -1) field.selectedIndex = 0;
    field.addEventListener("change", update);
  }
  function expand(open) {
    for (const branch of branches) branch.open = open;
  }
  get("#expand").addEventListener("click", () => expand(true));
  get("#collapse").addEventListener("click", () => expand(false));
  get("#reset").addEventListener("click", () => {
    q.value = "";
    for (const field of filters) field.selectedIndex = 0;
    update();
    q.focus();
  });

  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }

  function reference(id, name, url) {
    const link = node("a", null, "ref");
    link.href = base + url;
    link.append(node("span", id, "mono"), " " + name);
    return link;
  }

  function showGroup(items, title, moreLabel, before = null) {
    if (!items.length) return null;
    const section = node("section");
    const label = message(title, { count: items.length });
    const list = node("ol", null, "contents");
    const more = node("button", moreLabel, "button");
    more.type = "button";
    section.append(node("h2", label), list, more);
    results.insertBefore(section, before);
    if (section.previousElementSibling) section.className = "space";
    if (before) before.className = "space";
    let cursor = 0;
    function show() {
      for (const item of items.slice(cursor, cursor + 30)) {
        const li = node("li");
        const heading = node("h3");
        const link = reference(item.id, item.name, item.url);
        heading.append(link, " ", node("span", item.kind, "chip"));
        li.append(heading);
        if (item.description) li.append(node("p", item.description));
        if (item.pattern_id) {
          const context = node("p", messages.pattern, "fine");
          const id = item.pattern_id;
          context.append(" ", reference(id, item.pattern, "/" + id));
          li.append(context);
        }
        list.append(li);
        cursor++;
      }
      more.hidden = cursor >= items.length;
    }
    more.addEventListener("click", show);
    show();
    return section;
  }

  async function loadIndex() {
    const response = await fetch(base + "/search-index.json" + assetQuery);
    if (!response.ok) throw Error();
    const data = await response.json();
    if (data.release !== version) throw Error();
    return data;
  }

  async function relatedRisks(data, text, allowed, direct, signal) {
    const url = new URL(results.dataset.endpoint);
    url.search = new URLSearchParams({ q: text, release: version, limit: 100 });
    const names = { class: "class_id", framework: "edition", status: "status" };
    for (const field of filters)
      if (field.value) url.searchParams.set(names[field.id], field.value);
    const response = await fetch(url, {
      signal: AbortSignal.any([signal, AbortSignal.timeout(4000)]),
    });
    if (!response.ok) return [];
    const payload = await response.json();
    if (payload.release !== version) return [];

    // Use only the service's ordering. Titles, links and descriptions stay
    // with the local release, including when browsing an archived version.
    const risks = new Map();
    for (const row of data.records)
      if (row.kind === "Risk" && (!allowed || allowed.has(row.id)))
        risks.set(row.id, row);
    for (const row of direct) risks.delete(row.id);
    const related = [];
    for (const { id, similar } of payload.results) {
      if (similar !== true || !risks.has(id)) continue;
      related.push(risks.get(id));
      risks.delete(id);
    }
    return related;
  }

  let index;
  let pending;
  async function search(text, allowed, signal) {
    count.textContent = messages.searching;
    results.replaceChildren();
    try {
      index ||= Promise.all([import("./search.js" + assetQuery), loadIndex()]);
      const [engine, data] = await index;
      if (signal.aborted) return;
      const { registry, frameworks, enhance } = engine.search(
        data,
        text,
        allowed,
      );
      const direct = registry.filter((row) => !row.similar);
      const local = registry.filter((row) => row.similar);
      showGroup(direct, "registry_results", messages.more_registry);
      const refs = showGroup(
        frameworks,
        "framework_results",
        messages.more_frameworks,
      );
      let suggestions;
      function showRelated(items) {
        const total = direct.length + items.length + frameworks.length;
        count.textContent = message(total === 1 ? "result" : "results", {
          count: total,
        });
        if (!total) results.append(node("p", messages.no_results, "notice"));
        suggestions?.remove();
        suggestions = showGroup(items, "related", messages.more_registry, refs);
      }
      const found = registry.length || frameworks.length;
      if (found || !enhance) showRelated(local);
      if (!enhance) return;

      // Show local results immediately. Wait for a pause in typing before
      // asking the registry for suggestions, and keep local matches offline.
      await new Promise((resolve) => setTimeout(resolve, 250));
      if (signal.aborted) return;
      const related = await relatedRisks(
        data,
        text,
        allowed,
        direct,
        signal,
      ).catch(() => []);
      if (signal.aborted) return;
      // Semantic results may extend the list, but never move a visible hit.
      const shown = new Set(local.map((row) => row.id));
      const extra = related.filter((row) => !shown.has(row.id));
      if (!found || extra.length) showRelated([...local, ...extra]);
    } catch {
      index = null;
      if (signal.aborted) return;
      results.append(node("p", messages.search_error, "notice"));
      count.textContent = messages.unavailable;
      tree.hidden = false;
      controls.hidden = false;
    }
  }

  function update() {
    pending?.abort();
    clearTimeout(debounce);
    const text = boundedValue(q).trim();
    const active = filters.some((field) => field.value);
    const next = new URLSearchParams();
    if (text) next.set("q", text);
    for (const field of filters)
      if (field.value) next.set(field.id, field.value);
    const query = next.toString();
    history.replaceState(
      null,
      "",
      location.pathname + (query ? "?" + query : ""),
    );
    const allowed = new Set();
    for (const leaf of leaves) {
      leaf.hidden = filters.some((field) => {
        if (!field.value) return false;
        return field.id === "framework"
          ? !leaf.dataset.frameworks.split(" ").includes(field.value)
          : leaf.dataset[field.id] !== field.value;
      });
      if (!leaf.hidden) allowed.add(leaf.dataset.id);
    }
    for (const branch of branches) {
      const visible = branch.querySelectorAll(
        "li[data-id]:not([hidden])",
      ).length;
      branch.hidden = active && visible === 0;
      branch.querySelector("summary .number").textContent = visible;
      branch.open = active || branch.classList.contains("class");
    }
    tree.hidden = Boolean(text);
    results.hidden = !text;
    controls.hidden = Boolean(text);
    if (text) {
      pending = new AbortController();
      search(text, active ? allowed : null, pending.signal);
    } else {
      count.textContent = message(allowed.size === 1 ? "risk" : "risks", {
        count: allowed.size,
      });
    }
  }
  let debounce;
  q.addEventListener("input", () => {
    pending?.abort();
    clearTimeout(debounce);
    debounce = setTimeout(update, 150);
  });
  form.addEventListener("submit", (event) => {
    if (event.defaultPrevented) return;
    event.preventDefault();
    update();
  });
  update();
})();

// Optional browser tools share the public lookup API and the page's release.
(() => {
  const context = document.modelContext;
  if (!context?.registerTool) return;
  const { api, version } = document.body.dataset;
  const id = { type: "string", minLength: 1, maxLength: 160 };
  const edition = { ...id, description: "Framework ID returned by editions" };
  const page = {
    limit: { type: "integer", minimum: 1, maximum: 100 },
    offset: { type: "integer", minimum: 0, maximum: 100000 },
  };

  async function register(name, description, path, properties, required = []) {
    await context.registerTool({
      name,
      description,
      annotations: { readOnlyHint: true },
      inputSchema: {
        type: "object",
        properties,
        required,
        additionalProperties: false,
      },
      async execute(input, { signal } = {}) {
        const url = new URL(
          "/v1/" +
            path.replace(/\{(\w+)\}/g, (_, key) => {
              const value = input[key];
              if (
                typeof value !== "string" ||
                !value ||
                /^(?:\.|\.\.)$|[/\\]/.test(value)
              )
                throw Error("Invalid registry identifier");
              return encodeURIComponent(value);
            }),
          api,
        );
        for (const key of Object.keys(properties)) {
          if (input[key] != null && !path.includes("{" + key + "}"))
            url.searchParams.set(key, input[key]);
        }
        url.searchParams.set("release", version);
        const response = await fetch(url, { signal, credentials: "omit" });
        if (!response.ok)
          throw Error("Registry lookup failed (" + response.status + ")");
        const result = await response.json();
        if (result.release !== version)
          throw Error("Unexpected registry release");
        return result;
      },
    });
  }

  // A browser can expose the API but decline an individual registration.
  function tool(...args) {
    register(...args).catch(() => {});
  }
  tool(
    "search_risks",
    "Search AI Risk Registry risks by name, ID or incident description. Similar results are suggestions.",
    "search",
    {
      q: { type: "string", minLength: 1, maxLength: 200 },
      class_id: { type: "string", enum: ["1", "2", "3", "4"] },
      edition,
      ...page,
    },
    ["q"],
  );
  tool(
    "get_record",
    "Look up an AI Risk Registry ID such as R-1110.001, including its definition and framework links.",
    "records/{id}",
    { id },
    ["id"],
  );
  tool(
    "relationships",
    "Find illustrative causal links to and from a registry risk.",
    "relationships/{id}",
    { id, depth: { type: "integer", minimum: 1, maximum: 3 } },
    ["id"],
  );
  tool(
    "editions",
    "List framework editions and their IDs and coverage in the AI Risk Registry.",
    "editions",
    {},
  );
  tool(
    "get_node",
    "Read a framework node and the rationale for its registry mappings.",
    "editions/{edition}/{node}",
    { edition, node: id, ...page },
    ["edition", "node"],
  );
})();

// Public crosswalk excerpts.
(() => {
  const panel = document.querySelector("[data-annotations]");
  if (!panel) return;
  const source = panel.querySelector(".source-body");
  const markers = Array.from(source.querySelectorAll("[data-ids]"));
  const select = panel.querySelector("select");
  const gaps = panel.querySelector("input");
  const preview = panel.querySelector(".source-preview");
  const excerpt = preview.querySelector(".source-excerpt");
  const matches = preview.querySelector(".source-matches");
  const rows = new Map();
  document.querySelectorAll("[data-mapped]").forEach((row, i) => {
    row.dataset.tone = String(i % 8);
    rows.set(row.dataset.mapped, row);
  });
  const ids = (el) => el.dataset.ids.split(" ");
  const byRisk = (id) => markers.filter((mark) => ids(mark).includes(id));
  let trigger, pinned, timer;
  function emphasize(id) {
    for (const mark of markers) {
      const links = ids(mark);
      const selected = id && links.includes(id);
      mark.classList.toggle("dimmed", Boolean(id && !selected));
      const tone = selected ? id : links.length === 1 ? links[0] : null;
      if (tone) mark.dataset.tone = rows.get(tone).dataset.tone;
      else delete mark.dataset.tone;
    }
  }
  function close() {
    clearTimeout(timer);
    trigger?.classList.remove("source-active");
    trigger = null;
    pinned = false;
    preview.hidden = true;
    for (const row of rows.values()) row.classList.remove("source-active");
    emphasize(select?.value);
  }
  // Expand a phrase only within the published excerpt, never across an omission.
  function sentence(mark) {
    if (!Intl.Segmenter) return mark.textContent;
    const range = document.createRange();
    range.selectNodeContents(mark.parentNode);
    range.setEndBefore(mark);
    for (let n = mark.previousElementSibling; n; n = n.previousElementSibling) {
      if (n.hasAttribute("data-cut")) { range.setStartAfter(n); break; }
    }
    const before = range.toString();
    range.selectNodeContents(mark.parentNode);
    range.setStartAfter(mark);
    for (let n = mark.nextElementSibling; n; n = n.nextElementSibling) {
      if (n.hasAttribute("data-cut")) { range.setEndBefore(n); break; }
    }
    const after = range.toString();
    const text = before + mark.textContent + after;
    const parts = new Intl.Segmenter("en", { granularity: "sentence" }).segment(text);
    return Array.from(parts)
      .filter(({ index, segment }) =>
        index < before.length + mark.textContent.length && index + segment.length > before.length)
      .map(({ segment }) => segment).join("").trim();
  }
  function show(el, event, pin = false) {
    if (pinned && !pin) return;
    if (el.getAttribute("aria-expanded") === "true") return;
    close();
    trigger = el;
    pinned = pin;
    el.classList.add("source-active");
    matches.replaceChildren();
    const reverse = el.dataset.mapped;
    const selected = reverse ? [reverse] : el.dataset.omission ? [] : ids(el);
    if (reverse) emphasize(reverse);
    excerpt.textContent = reverse
      ? byRisk(reverse).map((mark) => mark.textContent).join(" […] ")
      : el.dataset.omission || sentence(el);
    if (el.dataset.omission) {
      const link = document.createElement("a");
      link.href = el.dataset.url;
      const cut = el.parentNode;
      const wording = document.createElement("span");
      wording.className = "preview-omission";
      wording.textContent = el.nextElementSibling.textContent;
      excerpt.append(document.createElement("br"),
        (cut.previousSibling?.textContent || "").slice(-80), wording,
        (cut.nextSibling?.textContent || "").slice(0, 80));
      link.textContent = el.dataset.publisher;
      matches.append(link);
    }
    for (const id of selected) {
      const row = rows.get(id);
      row.classList.add("source-active");
      const link = document.createElement("a");
      link.href = row.querySelector("[data-relation]").href;
      link.textContent = row.querySelector(".ref").textContent.trim();
      if (row.dataset.basis === "companion")
        link.textContent += " · " + row.querySelector("[data-relation]").textContent.trim();
      matches.append(link);
    }
    preview.hidden = false;
    preview.scrollTop = excerpt.scrollTop = 0;
    const box = el.getBoundingClientRect();
    const x = event.clientX || box.left;
    const y = event.clientY || Math.max(16, Math.min(box.top, innerHeight - 32));
    const height = preview.offsetHeight;
    preview.style.left = Math.max(12, Math.min(innerWidth - preview.offsetWidth - 12, x - 28)) + "px";
    preview.style.top = Math.max(8, y + height + 25 < innerHeight ? y + 16 : y - height - 16) + "px";
    if (pin) matches.firstElementChild.focus({ preventScroll: true });
  }
  function leave() {
    if (!pinned) timer = setTimeout(close, 220);
  }
  for (const el of [...markers, ...source.querySelectorAll("[data-omission]"), ...rows.values()]) {
    el.addEventListener("pointerenter", (event) => {
      if (event.pointerType === "mouse") show(el, event);
    });
    el.addEventListener("pointerleave", leave);
    el.addEventListener("focusin", (event) => {
      if (event.target.matches(":focus-visible")) show(el, event);
    });
    el.addEventListener("focusout", leave);
    if (el.dataset.mapped) continue;
    if (el.dataset.omission) {
      el.addEventListener("click", () => {
        close();
        const expand = el.nextElementSibling.hidden;
        el.nextElementSibling.hidden = !expand;
        el.setAttribute("aria-expanded", String(expand));
        el.setAttribute("aria-label", el.dataset.omission + " " +
          (expand ? el.dataset.collapse : el.dataset.expand));
        el.textContent = expand ? "[−]" : " […] ";
      });
      continue;
    }
    el.addEventListener("click", (event) => {
      if (ids(el).length === 1 && event.pointerType === "mouse")
        location.assign(rows.get(ids(el)[0]).querySelector("[data-relation]").href);
      else show(el, event, true);
    });
    el.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        show(el, event, true);
      }
    });
  }
  preview.addEventListener("pointerenter", () => clearTimeout(timer));
  preview.addEventListener("pointerleave", leave);
  preview.querySelector("button").addEventListener("click", close);
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !trigger) return;
    if (pinned) trigger.focus({ preventScroll: true });
    close();
  });
  document.addEventListener("pointerdown", (event) => {
    if (!preview.contains(event.target) && !event.target.closest("[data-ids],[data-omission]")) close();
  });
  document.addEventListener("focusin", (event) => {
    if (pinned && !preview.contains(event.target)) close();
  });
  function dismissHover() {
    if (!pinned && !trigger?.matches(":focus-visible")) close();
  }
  window.addEventListener("scroll", dismissHover, { passive: true });
  source.addEventListener("scroll", dismissHover, { passive: true });
  select?.addEventListener("change", () => {
    close();
    const first = byRisk(select.value)[0];
    source.scrollTop = first ? source.scrollTop + first.getBoundingClientRect().top - source.getBoundingClientRect().top - 18 : 0;
  });
  gaps?.addEventListener("change", () => {
    panel.classList.toggle("show-gaps", gaps.checked);
    panel.querySelector("[data-gap-help]").hidden = !gaps.checked;
  });
  emphasize("");
  panel.hidden = false;
})();
