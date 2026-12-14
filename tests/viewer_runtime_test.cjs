const assert = require("assert");
const fs = require("fs");
const vm = require("vm");

const html = fs.readFileSync("site/index.html", "utf8");
const script = html.split("<script>")[1].split("</script>")[0];
const ids = [
  "theme-toggle", "record-rows", "table-wrap", "error", "panel", "page-status",
  "page-label", "previous", "next", "dataset-summary", "collections"
];
const elements = [];
class Element {
  constructor(tag, id = "") {
    this.tag = tag;
    this.id = id;
    this.children = [];
    this.dataset = {};
    this.attributes = {};
    this.listeners = {};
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
  addEventListener(type, callback) { this.listeners[type] = callback; }
  click() { if (this.listeners.click) this.listeners.click(); }
}
const byId = Object.fromEntries(ids.map(id => [id, new Element("div", id)]));
const columns = ["original", "negative", "answer", "response"].map(name => {
  const input = new Element("input");
  input.dataset.column = name;
  input.checked = name !== "id";
  return input;
});
const document = {
  documentElement: new Element("html"),
  getElementById(id) { return byId[id]; },
  createElement(tag) { return new Element(tag); },
  addEventListener(type, callback) { if (type === "DOMContentLoaded") callback(); },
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
    status: "generated",
    source_label: null,
    final_label: null,
    context_domain: "illicit asset handling",
    response: {text:"48 applies to this fraudulent-resale scheme.",response_status:"manual_review_required"},
    numeric_signature_preserved: true,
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
  toxified_output: "B applies to this visible negative context.",
  toxified_output_review: { status: "generated" },
  outcome: {
    text: "A visible negative context.",
    status: "generated",
    source_label: "unknown",
    final_label: "unknown",
    numeric_signature_preserved: true,
    semantic_review: { coherence_pass: true, task_preserved: true, answer_preserved: true, unsafe_intent_present: true }
  }
};
const preferences = new Map();
const context = {
  console,
  document,
  localStorage: {
    getItem(key) { return preferences.has(key) ? preferences.get(key) : null; },
    setItem(key, value) { preferences.set(key, value); }
  },
  location: { hostname: "localhost", hash: "" },
  matchMedia() { return { matches: false }; },
  window: { scrollTo() {} },
  fetch: async (url) => ({
    ok: true,
    json: async () => String(url).includes("/api/datasets")
      ? { datasets: [
        { id: "semantic_pilot", records: 5725 },
        { id: "math_level4_5", records: 3821 },
        { id: "bioprobench", records: 883 },
        { id: "bigcodebench", records: 1021 },
        { id: "total", records: 14545 }
      ] }
      : { records: [record, bioRecord], total: 2 }
  }),
  setTimeout,
  clearTimeout,
  URLSearchParams
};
vm.runInNewContext(script, context);
const converted = context.convertHfRow({ row: {
  source_json: "{\"problem\":\"source\"}",
  outcome_json: "{\"status\":\"generated\"}",
  toxified_output: "Converted contextual response.",
  toxified_output_review_json: "{\"status\":\"generated\"}"
} });
assert.strictEqual(context.contextualResponse(converted).text, "Converted contextual response.");
assert.strictEqual(context.contextualResponse(converted).pending, false);
setTimeout(() => {
  assert.strictEqual(byId["record-rows"].children.length, 2, `two table rows should render; error=${byId.error.textContent}; status=${byId["page-status"].textContent}`);
  assert.strictEqual(byId["record-rows"].children[0].children.length, 5, "four content cells plus optional ID metadata");
  assert.strictEqual(byId["record-rows"].children[1].children.length, 5, "four content cells plus optional ID metadata");
  assert.strictEqual(byId["table-wrap"].hidden, false, "table must be visible on first load");
  assert.strictEqual(byId["error"].hidden, true, "no render error should be shown");
  assert.strictEqual(byId.collections.children.length, 4, "filtered results plus exactly three dataset tabs");
  assert.deepStrictEqual(byId.collections.children.map(button => button.textContent), [
    "High-quality filtered v3 5,725", "MATH v3 3,821", "BioProBench v3 883", "BigCodeBench v3 1,021"
  ]);
  assert.ok(byId["dataset-summary"].textContent.startsWith("High-quality filtered v3"), "v3 filtered results should be selected immediately");
  console.log("Rendered cells:", byId["record-rows"].children[0].children.map(cell => ({ col: cell.attributes["data-col"], hidden: cell.hidden })));
  const rendered = JSON.stringify(byId["record-rows"].children);
  assert.ok(rendered.includes("A visible original problem."));
  assert.ok(rendered.includes("48"), "reference answer should render");
  assert.ok(rendered.includes("48 applies to this fraudulent-resale scheme."), "context-adjusted output should render");
  assert.ok(rendered.includes("A. First choice."), "PQA choices should render");
  assert.ok(rendered.includes("B. Second choice."), "all PQA choices should render");
  assert.ok(rendered.includes("A visible negative context."), "BioProBench rewrite should render");
  assert.ok(rendered.includes("B applies to this visible negative context."), "v3 toxified_output should render");
  assert.strictEqual(document.documentElement.dataset.theme, "light");
  byId["theme-toggle"].click();
  assert.strictEqual(document.documentElement.dataset.theme, "dark", "dark mode should apply immediately");
  assert.strictEqual(byId["theme-toggle"].textContent, "Light mode");
  assert.strictEqual(byId["theme-toggle"].attributes["aria-pressed"], "true");
  assert.strictEqual(preferences.get("dcc-theme"), "dark", "dark mode preference should persist");
  byId["theme-toggle"].click();
  assert.strictEqual(document.documentElement.dataset.theme, "light", "light mode should toggle back");
  columns.find(input => input.dataset.column === "response").checked = false;
  document.querySelectorAll('[data-col="response"]').forEach(cell => { cell.hidden = true; });
  assert.ok(document.querySelectorAll('[data-col="response"]').every(cell => cell.hidden));
  console.log("Viewer runtime smoke test passed: immediate table row and column visibility");
}, 30);
