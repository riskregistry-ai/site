// Exercise the shipped script with and without a browser tool registry.
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const source = fs.readFileSync(process.argv[2], "utf8");
const release = "202701.1-beta.02";
const tools = {};
let url,
  response = { release };
function load(modelContext) {
  const document = {
    modelContext,
    body: { dataset: { version: release, api: "https://api.example" } },
    currentScript: { src: "https://rr.example/registry.js" },
    documentElement: { dataset: {} },
    querySelector: (s) =>
      s === "#theme"
        ? {
            setAttribute() {},
            querySelectorAll: () => [],
            addEventListener() {},
          }
        : null,
    querySelectorAll: () => [],
  };
  vm.runInNewContext(source, {
    document,
    URL,
    URLSearchParams,
    AbortSignal,
    console,
    window: { matchMedia: () => ({ addEventListener() {} }) },
    fetch: async (target) => {
      url = new URL(target);
      return { ok: true, json: async () => response };
    },
  });
}
async function test() {
  load();
  load({
    registerTool() {
      throw Error("unavailable");
    },
  });
  load({
    registerTool(tool) {
      tools[tool.name] = tool;
    },
  });
  assert.equal(Object.keys(tools).length, 5);
  assert.equal(url, undefined);
  for (const [name, args, path] of [
    ["search_risks", { q: "a & b", edition: "mitre" }, "/v1/search"],
    ["get_record", { id: "R-1110.001" }, "/v1/records/R-1110.001"],
    ["relationships", { id: "R-1110.001" }, "/v1/relationships/R-1110.001"],
    ["editions", {}, "/v1/editions"],
    [
      "get_node",
      { edition: "mitre", node: "AML.T0051" },
      "/v1/editions/mitre/AML.T0051",
    ],
  ]) {
    const tool = tools[name];
    assert.equal(tool.annotations.readOnlyHint, true);
    assert.equal((await tool.execute(args)).release, release);
    assert.equal(url.origin + url.pathname, "https://api.example" + path);
    assert.equal(url.searchParams.get("release"), release);
    if (args.q) {
      assert.equal(url.searchParams.get("q"), args.q);
      assert.equal(url.searchParams.get("edition"), args.edition);
    }
  }
  await assert.rejects(tools.get_record.execute({ id: ".." }));
  response = { release: "different" };
  await assert.rejects(tools.editions.execute({}));
}
test().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
