"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { matchesDocument, matchesTheme, pageNumbers, tokens } = require("../assets/site.js");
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
  assert.equal(matchesDocument(legal,"locuinte"),true);
  assert.equal(matchesDocument(legal,"locuinței 1996"),true);
});
test("accepts the way people write acts", () => {
  const law = {...housing, id:"LEGE-50-1991", title:"Autorizarea executării lucrărilor"};
  const decision = {...housing, id:"HG-907-2016", title:"Conținutul-cadru"};
  const fire = {...housing, id:"P-118-3-2015", title:"Securitatea la incendiu"};
  for (const q of ["Legea 50/1991","Legea nr. 50/1991","Legea 50"]) assert.equal(matchesDocument(law,q),true,q);
  for (const q of ["Hotărârea 907/2016","Hotărârea Guvernului nr. 907/2016"]) assert.equal(matchesDocument(decision,q),true,q);
  assert.equal(matchesDocument(fire,"P118/3-2015"),true);
  assert.equal(matchesDocument(law,"Legea 51/1991"),false);
  assert.equal(matchesDocument(fire,"P118/2-2013"),false);
});
test("treats both spellings of a category as one", () => {
  const old = {...housing, category: "Hotarari-de-Guvern"};
  assert.equal(matchesDocument(old, "", "Hotărâri de Guvern"), true);
  assert.equal(matchesDocument(old, "", "Ordonanțe"), false);
});
test("groups documents by theme", () => {
  const fire = {...housing, title: "Norme de prevenire a incendiilor", domain: "Utilaje"};
  const road = {...housing, title: "Îmbrăcăminți rutiere din beton de ciment", domain: "Transporturi"};
  const chemicals = {...housing, title: "Regulament privind autorizarea substanțelor chimice", domain: "Produse"};
  assert.equal(matchesTheme(fire, "incendiu"), true);
  assert.equal(matchesTheme(road, "drumuri"), true);
  assert.equal(matchesTheme(road, "structuri"), false);
  assert.equal(matchesTheme(chemicals, "urbanism"), false);
  assert.equal(matchesTheme(access, "accesibilitate"), true);
  assert.equal(matchesTheme(chemicals, ""), true);
});
test("lists first, last and neighbouring pages", () => {
  assert.deepEqual(pageNumbers(1, 1), [1]);
  assert.deepEqual(pageNumbers(1, 29), [1, 2, 0, 29]);
  assert.deepEqual(pageNumbers(15, 29), [1, 0, 14, 15, 16, 0, 29]);
  assert.deepEqual(pageNumbers(29, 29), [1, 0, 28, 29]);
});
