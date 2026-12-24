"use strict";

function normalized(value) {
  return String(value || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}
function tokens(value) {
  return normalized(value).match(/[a-z0-9]+/g) || [];
}
const ID_PREFIXES = new Set(["np", "p", "gp", "ge", "gt", "mp", "nc", "c", "lege", "hg", "ordin", "oug", "og", "ordonanta", "hotarare", "decizie", "stas", "sr"]);
const isNumber = word => /^\d+$/.test(word);
const numericKey = word => word.replace(/^0+(?=\d)/, "");
function matchIdentifier(identifier, words, firstNumeric) {
  const id = tokens(identifier);
  const numberIndex = id.findIndex(isNumber);
  if (numberIndex < 0 || !id.slice(numberIndex).every(isNumber)) return false;
  const prefix = words.slice(0, firstNumeric);
  if (prefix.some((word, i) => word !== id[i]) || prefix.length > numberIndex) return false;
  const actual = id.slice(numberIndex);
  const query = words.slice(firstNumeric);
  if (query.length > actual.length) return false;
  return query.every((word, i) => {
    const value = actual[i];
    const isYear = i === actual.length - 1 && actual.length > 1 && value.length === 4;
    if (isYear) return value === word || (word.length === 2 && value.slice(-2) === word);
    return numericKey(value) === numericKey(word);
  });
}
// Same rules as actQuery in mcp/worker.mjs.
function actQuery(words) {
  return tokens(words.join(" ")
    .replace(/\blegea?(?: nr)?(?= \d)/g, "lege")
    .replace(/\bhotararea?(?: guvernului)?(?: nr)?(?= \d)/g, "hg")
    .replace(/\b([a-z]{1,3})(?=\d)/g, "$1 "));
}
// Catalogul scrie aceeași categorie în două feluri („Ordonanțe”, „Ordonante”).
const categoryKey = value => tokens(value).join(" ");
// Începuturi de cuvinte căutate în domeniu, respectiv în titlu.
const THEMES = {
  incendiu: [["incendi"], ["incendi", "ignifug"]],
  structuri: [["structur", "beton", "fundat", "metal", "zidari", "lemn", "seismic", "geotehnic"], ["seismic", "consolid"]],
  urbanism: [["urbanis", "amenajarea", "autoriz", "cadastr"], ["urbanis", "patn"]],
  instalatii: [["instalat", "hvac", "electric", "canaliz", "gpl", "iluminat"], ["instalat", "incalzire", "ventilar", "iluminat"]],
  drumuri: [["transport", "drum", "rutier"], ["drum", "rutier", "strazi", "podur"]],
  accesibilitate: [["accesib", "handicap"], ["accesib", "handicap"]]
};
function matchesTheme(document, theme) {
  if (!theme) return true;
  const [domain, title] = THEMES[theme];
  const has = (value, stems) => tokens(value).some(word => stems.some(stem => word.startsWith(stem)));
  return has(document.domain, domain) || has(document.title, title);
}
function matchesDocument(document, query, category = "") {
  if (category && categoryKey(document.category) !== categoryKey(category)) return false;
  const words = actQuery(tokens(query));
  const firstNumeric = words.findIndex(isNumber);
  const isIndicative = firstNumeric >= 0 && words.slice(firstNumeric).every(isNumber) &&
    ((firstNumeric === 0 && words.length >= 2) ||
      (firstNumeric > 0 && ID_PREFIXES.has(words[0])));
  if (isIndicative) return matchIdentifier(document.id, words, firstNumeric);
  const index = new Set(tokens([document.id, document.title, document.category, document.domain].join(" ")));
  return words.every(word => [...index].some(candidate =>
    isNumber(word) ? isNumber(candidate) && numericKey(candidate) === numericKey(word) : candidate.startsWith(word)));
}
// Prima pagină, ultima și vecinele celei curente; 0 ține locul paginilor sărite.
function pageNumbers(current, total) {
  const pages = [];
  for (let n = 1; n <= total; n++) {
    if (n === 1 || n === total || Math.abs(n - current) <= 1) pages.push(n);
    else if (pages.at(-1) !== 0) pages.push(0);
  }
  return pages;
}
if (typeof module !== "undefined" && module.exports) module.exports = { matchesDocument, matchesTheme, pageNumbers, tokens };
if (typeof window !== "undefined" && typeof document !== "undefined") {
const query = document.getElementById("query");
const category = document.getElementById("category");
const results = document.getElementById("results");
const count = document.getElementById("count");
document.getElementById("search").addEventListener("submit", event => {
  event.preventDefault();
  showResults();
});
const pages = document.getElementById("pages");
const chips = [...document.querySelectorAll("[data-theme]")];
const PAGE = 20;
const TYPES = {"normative": "Normativ", "ghiduri": "Ghid", "legi": "Lege", "ordine": "Ordin", "hotarari de guvern": "Hotărâre de Guvern", "ordonante": "Ordonanță", "regulamente": "Regulament"};
let documents = [];
let theme = "";
let page = 1;
function element(tag, value, className) {
  const node = document.createElement(tag);
  node.textContent = value;
  if (className) node.className = className;
  return node;
}
function empty(title, detail) {
  const node = element("div", "", "empty");
  node.append(element("strong", title), element("p", detail));
  results.replaceChildren(node);
}
function pageButton(label, target, name) {
  const button = element("button", label);
  button.type = "button";
  button.setAttribute("aria-label", name);
  button.addEventListener("click", () => {
    page = target;
    render();
    showResults();
    results.querySelector("a").focus({preventScroll: true});
  });
  return button;
}
function renderPages(total) {
  pages.hidden = total <= 1;
  const previous = pageButton("‹", page - 1, "Pagina anterioară");
  const next = pageButton("›", page + 1, "Pagina următoare");
  previous.disabled = page === 1;
  next.disabled = page === total;
  pages.replaceChildren(previous, ...pageNumbers(page, total).map(n => {
    if (!n) return element("span", "…");
    const button = pageButton(n, n, "Pagina " + n);
    if (n === page) button.setAttribute("aria-current", "page");
    return button;
  }), next);
}
function render() {
  const items = documents.filter(d => matchesTheme(d, theme) && matchesDocument(d, query.value, category.value));
  count.textContent = items.length === 1 ? "1 document" : items.length + (items.length % 100 >= 20 || (items.length && items.length % 100 === 0) ? " de documente" : " documente");
  renderPages(Math.ceil(items.length / PAGE));
  if (!items.length) return empty("Niciun rezultat", "Încearcă alt cuvânt sau alege „Toate temele” și „Toate tipurile”.");
  results.replaceChildren();
  for (const d of items.slice((page - 1) * PAGE, page * PAGE)) {
    if (!/^[A-Za-z0-9][A-Za-z0-9-]*$/.test(d.id)) continue;
    const row = element("article", "", "document");
    const link = element("a", d.id.replace(/-(?=[A-Za-z])|(?<=[A-Za-z])-/g, " "));
    link.href = "acte/" + d.id + "/";
    const heading = element("h3", "");
    heading.append(link);
    const text = element("div", "");
    text.append(heading, element("p", d.title));
    row.append(text, element("span", TYPES[categoryKey(d.category)] || d.category, "tag"));
    results.append(row);
  }
}
function update() {
  page = 1;
  render();
}
function showResults() {
  document.getElementById("biblioteca").scrollIntoView();
}
function stats() {
  const total = key => documents.filter(d => categoryKey(d.category) === key).length;
  const cells = [[documents.length, "documente"], [total("normative"), "normative"], [total("ghiduri"), "ghiduri"], [total("legi"), "legi"]];
  document.getElementById("stats").replaceChildren(...cells.map(([value, label]) => {
    const cell = element("p", "");
    cell.append(element("strong", value), label);
    return cell;
  }));
}
async function load() {
  try {
    const response = await fetch("library/catalog.json", {credentials: "omit", cache: "no-store"});
    if (!response.ok) throw new Error("HTTP " + response.status);
    const data = await response.json();
    if (data.schema_version !== 1 || !Array.isArray(data.documents)) throw new Error("Catalog invalid");
    documents = data.documents;
    // La două scrieri ale aceleiași categorii rămâne cea cu diacritice.
    const names = new Map();
    for (const value of documents.map(d => d.category).sort()) names.set(categoryKey(value), value);
    for (const value of [...names.values()].sort((a, b) => a.localeCompare(b, "ro"))) {
      const option = element("option", value);
      option.value = value;
      category.append(option);
    }
    query.addEventListener("input", update);
    category.addEventListener("change", update);
    for (const chip of chips) chip.addEventListener("click", () => {
      theme = chip.dataset.theme;
      for (const other of chips) other.setAttribute("aria-pressed", String(other === chip));
      update();
      showResults();
    });
    stats();
    render();
  } catch {
    count.textContent = "Biblioteca nu a putut fi citită.";
    empty("Acces momentan indisponibil", "Reîncarcă pagina sau deschide lista completă de mai jos.");
  }
}
load();
}
