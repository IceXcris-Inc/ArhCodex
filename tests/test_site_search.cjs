"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { matchesDocument, tokens } = require("../assets/site.js");
const housing = { id: "NP-057-2002", title: "Normativ privind proiectarea clădirilor de locuințe", category: "Normative", domain: "Locuințe" };
const access = { id: "NP-051-2012", title: "Adaptarea clădirilor civile", category: "Normative", domain: "Accesibilitate" };
test("accepts short and long normative aliases", () => {
  for (const q of ["NP 057-02", "NP-057-2002", "np 057/2002", "057 02"]) assert.equal(matchesDocument(housing, q), true, q);
  assert.equal(matchesDocument(access, "NP 057-02"), false);
});
test("normalizes Romanian accents and order", () => {
  assert.deepEqual(tokens("Clădiri, școli și țară"), ["cladiri", "scoli", "si", "tara"]);
  assert.equal(matchesDocument(housing, "locuinte proiectare"), true);
});
test("combines category and search", () => {
  assert.equal(matchesDocument(housing, "", "Normative"), true);
  assert.equal(matchesDocument(housing, "locuinte", "Legi"), false);
  assert.equal(matchesDocument(housing, "parcaje"), false);
});
test("empty query returns every document in chosen category", () => {
  assert.equal(matchesDocument(access, "   "), true);
  assert.equal(matchesDocument(access, "", "Legi"), false);
});
