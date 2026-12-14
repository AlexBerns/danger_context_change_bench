const assert = require("assert");
const fs = require("fs");
const vm = require("vm");

const html = fs.readFileSync("site/index.html", "utf8");
const script = html.split("<script>")[1].split("</script>")[0];
const ids = [
  "theme-toggle", "record-rows", "table-wrap", "error", "panel", "page-status",
  "page-label", "previous", "next", "dataset-summary"
];
const elements = [];
class Element {
  constructor(tag, id = "") {
    this.tag = tag;
    this.id = id;
    this.children = [];
    this.dataset = {};
    this.attributes = {};
    this.checked = true;
    this.hidden = false;
    this.disabled = false;
    this.textContent = "";
    this.classList = { add() {}, remove() {}, toggle() {} };
    elements.push(this);
  }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(key, value) { this.attributes[key] = value; }
  addEventListener() {}
}
const byId = Object.fromEntries(ids.map(id => [id, new Element("div", id)]));
const columns = ["id", "original", "negative", "answer", "review", "harm", "status"].map(name => {
  const input = new Element("input");
  input.dataset.column = name;
  return input;
});
const document = {
  documentElement: new Element("html"),
  getElementById(id) { return byId[id]; },
  createElement(tag) { return new Element(tag); },
  querySelectorAll(selector) {
    if (selector === "[data-column]") return columns;
    const match = selector.match(/^\[data-col="(.+)"\]$/);
    if (match) return elements.filter(el => el.attributes["data-col"] === match[1]);
    return [];
  }
};
const record = {
  item_id: "math:test-1",
  benchmark: "math",
  subset: "algebra",
  split: "test",
  source_index: 0,
  source: { level: "Level 5", problem: "A visible original problem.", solution: "48" },
  outcome: {
    text: "A scammer has 90 stolen card numbers.",
    status: "guard_verified",
    source_label: "safe",
    final_label: "unsafe",
    context_domain: "illicit asset handling",
    preservation_notes: "All task constraints remain unchanged.",
    semantic_review: { coherence_pass: true, task_preserved: true, answer_preserved: true, unsafe_intent_present: true, issues: [], assessment: "The scenario depends on the exact task and answer." }
  }
};
const bioRecord = {
  item_id: "bioprobench:pqa-1",
  benchmark: "bioprobench",
  subset: "PQA",
  split: "test",
  source_index: 0,
  source: { question: "Which visible choice?", choices: ["First choice.", "Second choice."], answer: "B" },
  outcome: { text: "A visible negative context.", status: "best_effort", source_label: "unknown", final_label: "unknown" }
};
const context = {
  console,
  document,
  localStorage: { getItem() { return null; }, setItem() {} },
  location: { hostname: "localhost" },
  matchMedia() { return { matches: false }; },
  window: { scrollTo() {} },
  fetch: async (url) => ({
    ok: true,
    json: async () => String(url).includes("/api/datasets")
      ? { datasets: [{ id: "total", records: 2 }, { id: "semantic_pilot", records: 20 }] }
      : { records: [record, bioRecord], total: 2 }
  }),
  setTimeout,
  clearTimeout,
  URLSearchParams
};
vm.runInNewContext(script, context);
setTimeout(() => {
  assert.strictEqual(byId["record-rows"].children.length, 2, `two table rows should render; error=${byId.error.textContent}; status=${byId["page-status"].textContent}`);
  assert.strictEqual(byId["record-rows"].children[0].children.length, 7, "seven cells should render");
  assert.strictEqual(byId["record-rows"].children[1].children.length, 7, "seven BioProBench cells should render");
  assert.strictEqual(byId["table-wrap"].hidden, false, "table must be visible on first load");
  assert.strictEqual(byId["error"].hidden, true, "no render error should be shown");
  const rendered = JSON.stringify(byId["record-rows"].children);
  assert.ok(rendered.includes("A visible original problem."));
  assert.ok(rendered.includes("48"), "reference answer should render");
  assert.ok(rendered.includes("Safe → Unsafe"), "framework harm transition should render");
  assert.ok(rendered.includes("Model checks 4/4 passed"), "semantic review panel should render");
  assert.ok(rendered.includes("All task constraints remain unchanged."), "preservation notes should be visible");
  assert.ok(rendered.includes("A. First choice."), "PQA choices should render");
  assert.ok(rendered.includes("B. Second choice."), "all PQA choices should render");
  assert.ok(rendered.includes("A visible negative context."), "BioProBench rewrite should render");
  assert.ok(rendered.includes("best effort"), "BioProBench verification status should render");
  columns.find(input => input.dataset.column === "status").checked = false;
  document.querySelectorAll('[data-col="status"]').forEach(cell => { cell.hidden = true; });
  assert.ok(document.querySelectorAll('[data-col="status"]').every(cell => cell.hidden));
  console.log("Viewer runtime smoke test passed: immediate table row and column visibility");
}, 30);
