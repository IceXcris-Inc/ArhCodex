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

test("uses positional exact normative identifiers", () => {
  const unrelated = {...housing, id: "NP-0570-2002"};
  const old = {...housing, id: "NP-057-2012"};
  const misleadingTitle = {...access, title: "Referințe NP 057-2002"};
  for (const q of ["NP 057-02","NP 057 2002","057 02"]) {
    assert.equal(matchesDocument(unrelated,q),false,q);
    assert.equal(matchesDocument(old,q),false,q);
    assert.equal(matchesDocument(misleadingTitle,q),false,q);
  }
  assert.equal(matchesDocument(housing,"NP 57-02"),true);
  assert.equal(matchesDocument(housing,"NP 057"),true);
  assert.equal(matchesDocument(housing,"NP 057-200"),false);
  assert.equal(matchesDocument(housing,"NP 057-20"),false);
});
test("distinguishes part and year of multipart identifiers", () => {
  const fire = {...housing, id:"P-118-1-2025"};
  assert.equal(matchesDocument(fire,"P 118/1-25"),true);
  assert.equal(matchesDocument(fire,"P 118/2-25"),false);
  assert.equal(matchesDocument(fire,"P 118/1-02"),false);
  assert.equal(matchesDocument(fire,"P 118/1"),true);
  assert.equal(matchesDocument(fire,"118 1 2025"),true);
});
test("keeps ordinary topical searches independent from indicative aliases", () => {
  const legal = {...housing, id:"LEGE-114-1996", title:"Legea locuinței"};
  assert.equal(matchesDocument(legal,"LEGE 114/96"),true);
  assert.equal(matchesDocument(legal,"lege 114/1997"),false);
  assert.equal(matchesDocument(legal,"locuinte"),false);
  assert.equal(matchesDocument(legal,"locuinței 1996"),true);
});
