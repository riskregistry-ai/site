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
    function filterNodes() {
      const term = boundedValue(findNode).trim().toLowerCase();
      let count = 0;
      for (const row of rows) {
        row.hidden = Boolean(
          (coverage.value && row.dataset.fit !== coverage.value) ||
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
    coverage.addEventListener("change", filterNodes);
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

  function showGroup(items, title, moreLabel) {
    if (!items.length) return;
    const section = node("section");
    if (results.childElementCount) section.className = "space";
    const label = message(title, { count: items.length });
    const list = node("ol", null, "contents");
    const more = node("button", moreLabel, "button");
    more.type = "button";
    section.append(node("h2", label), list, more);
    results.append(section);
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
  }

  async function loadIndex() {
    const response = await fetch(base + "/search-index.json" + assetQuery);
    if (!response.ok) throw Error();
    const data = await response.json();
    if (data.release !== version) throw Error();
    return data;
  }

  let index;
  let revision = 0;
  async function search(text, allowed, request) {
    count.textContent = messages.searching;
    results.replaceChildren();
    try {
      index ||= Promise.all([import("./search.js" + assetQuery), loadIndex()]);
      const [engine, data] = await index;
      if (request !== revision) return;
      const { registry, frameworks } = engine.search(data, text, allowed);
      const total = registry.length + frameworks.length;
      count.textContent = message(total === 1 ? "result" : "results", {
        count: total,
      });
      if (!total) {
        results.append(node("p", messages.no_results, "notice"));
        return;
      }
      showGroup(registry, "registry_results", messages.more_registry);
      showGroup(frameworks, "framework_results", messages.more_frameworks);
    } catch {
      index = null;
      if (request !== revision) return;
      results.append(node("p", messages.search_error, "notice"));
      count.textContent = messages.unavailable;
      tree.hidden = false;
      controls.hidden = false;
    }
  }

  function update() {
    revision++;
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
      search(text.toLowerCase(), active ? allowed : null, revision);
    } else {
      count.textContent = message(allowed.size === 1 ? "risk" : "risks", {
        count: allowed.size,
      });
    }
  }
  let debounce;
  q.addEventListener("input", () => {
    clearTimeout(debounce);
    debounce = setTimeout(update, 150);
  });
  form.addEventListener("submit", (event) => {
    if (event.defaultPrevented) return;
    event.preventDefault();
    clearTimeout(debounce);
    update();
  });
  update();
})();
