"use strict";

function normalized(value) {
  return String(value || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}
function tokens(value) {
  return normalized(value).match(/[a-z0-9]+/g) || [];
}
function searchable(document) {
  const id = tokens(document.id);
  const aliases = [...id];
  if (id.length > 1 && /^\d{4}$/.test(id[id.length - 1])) aliases.push(id[id.length - 1].slice(-2));
  return new Set([...aliases, ...tokens([document.title, document.category, document.domain].join(" "))]);
}
function matchesDocument(document, query, category = "") {
  if (category && document.category !== category) return false;
  const words = tokens(query);
  const index = searchable(document);
  return words.every(word => [...index].some(candidate => candidate.startsWith(word)));
}
if (typeof module !== "undefined" && module.exports) module.exports = { matchesDocument, tokens };
if (typeof window !== "undefined" && typeof document !== "undefined") {
const query = document.getElementById("query");
const category = document.getElementById("category");
const results = document.getElementById("results");
const count = document.getElementById("count");
let documents = [];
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
function render() {
  const items = documents.filter(d => matchesDocument(d, query.value, category.value));
  count.textContent = items.length + " / " + documents.length + " documente disponibile";
  if (!documents.length) return empty("Biblioteca este în pregătire", "Documentele normative vor fi afișate după verificarea drepturilor de redistribuire și validarea editorială.");
  if (!items.length) return empty("Niciun rezultat", "Încearcă alt indicativ sau modifică filtrele.");
  results.replaceChildren();
  for (const d of items) {
    const row = element("article", "", "document");
    const link = element("a", d.id + " · " + d.title);
    if (!/^documents\/[a-zA-Z0-9_./-]+\.md$/.test(d.path) || d.path.split("/").includes("..")) continue;
    link.href = "library/" + d.path;
    const heading = element("h3", "");
    heading.append(link);
    row.append(heading, element("p", d.category + " · " + d.edition), element("p", "Integritate: " + d.integrity + " · Statut juridic: " + d.legal_status), element("p", "Verificare juridică în catalog: " + d.legal_checked_at));
    const source = element("a", "Sursă oficială");
    try {
      const url = new URL(d.source_url);
      if (url.protocol === "https:" && !url.username && !url.password) {
        source.href = url.href;
        source.rel = "noopener noreferrer";
        row.append(source);
      }
    } catch { /* Invalid metadata must not become a link. */ }
    results.append(row);
  }
}
async function load() {
  try {
    const response = await fetch("library/catalog.json", {credentials: "omit", cache: "no-store"});
    if (!response.ok) throw new Error("HTTP " + response.status);
    const data = await response.json();
    if (data.schema_version !== 1 || !Array.isArray(data.documents)) throw new Error("Catalog invalid");
    documents = data.documents;
    for (const value of [...new Set(documents.map(d => d.category))].sort()) {
      const option = element("option", value);
      option.value = value;
      category.append(option);
    }
    query.addEventListener("input", render);
    category.addEventListener("change", render);
    render();
  } catch {
    count.textContent = "Catalogul nu a putut fi citit.";
    empty("Acces momentan indisponibil", "Reîncarcă pagina sau consultă indexul Markdown. Nu este confirmată starea bibliotecii.");
  }
}
load();
}
