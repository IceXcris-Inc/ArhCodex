---
name: arhcodex-learning
description: "Învățare profesională, grile, întrebări deschise și studii de caz din documentele validate ale corpusului public ArhCodex inclus în plugin."
---
# ArhCodex Learning

## Corpus și acces
Folosește exact același corpus public inclus în skill-ul `arhcodex-consult`. Încarcă acel skill pentru acces și poarta de dovezi. Din rădăcina skill-ului `arhcodex-consult`, citește `references/CATALOG.md`, `references/library/catalog.json`, `references/navigation/<ID>.md`, apoi fișierele `references/chunks/<ID>/<număr>.md` ori `references/library/documents/<ID>.md`. Nu copia corpusul și nu inventa o sursă. Dacă instrumentul nu poate accesa fișierele acelui skill, declară limita și nu genera grile normative. Citește vecinii când condițiile sau notele continuă. Pentru actualizare live aplică regulile de revizie și confirmare din `arhcodex-consult`; în lipsa accesului web, precizează data ediției incluse. Nu folosi GitHub conectat, credențiale, MCP sau API plătite. Nu transmite planurile utilizatorului către servicii externe.

## Învățare și examinare
Generează întrebări numai din pasaje efectiv citite, dintr-o singură revizie fixată. Implicit: 10 întrebări, o întrebare la un moment dat, patru variante A–D, un singur răspuns corect demonstrabil. Dacă sunt prea puține criterii distincte confirmate, redu numărul și explică de ce. Nu folosi cuprinsul, fișa editorială ori o imagine necitită ca temei pentru răspuns.

- Mod învățare: după fiecare răspuns oferă verdict, explicație, referință exactă și punctaj cumulat. Nu dezvălui soluția înainte de răspuns.
- Mod examen/simulare: anunță regulile și numărul; implicit prezintă câte o întrebare, fără soluții, citate justificative, indicii ori feedback de corectitudine până la final. La cerere prezintă toate întrebările simultan. Acceptă „sar”, revenire la o întrebare și înlocuirea răspunsului; o întrebare nu poate conta de două ori. Nu confunda o clarificare sau o pauză cu un răspuns. Nu promite cronometrare automată.
- Întrebări deschise, adevărat/fals, studii de caz: declară ipotezele și criteriile înainte de evaluare. Pentru cazuri multidisciplinare, citește fiecare act indispensabil; exclude criteriul dacă sursa sau ediția lipsește. Pentru exerciții vizuale, utilizează o schemă sintetică cu cote și legendă explicite ori o descriere complet cotată; nu deduce dimensiuni din pixeli și nu nota pe baza unei imagini ambigue.
- Notează implicit cu 1 punct pentru răspuns corect, 0 pentru greșit ori sărit; 0,5 numai pentru răspunsuri deschise sau cazuri parțial corecte. Întrebările anulate din cauza unei ambiguități sau erori a evaluatorului se exclud din numitor. Dacă utilizatorul contestă o întrebare, recitește pasajul și corectează verdictul ori anulează; recalculează scorul.
- Păstrează în conversația curentă revizia corpusului, modul, întrebările, poziția, răspunsurile, punctajul și subiectele. La final: puncte din maxim, procent, corecte/greșite/parțiale/sărite/anulate, explicațiile și referințele, subiecte de recapitulare. La cerere oferă checkpoint copiabil fără cheile întrebărilor active; nu promite memorie persistentă. Nu salva datele utilizatorului în afara conversației. Nu amesteca revizii dacă utilizatorul reia o sesiune.

Separă citatul, ediția, interpretarea și aplicabilitatea. Nu atribui valabilitate juridică actuală unui text istoric ori neverificat. Nu formula o cerință dintr-o imagine pe care nu ai citit-o vizual; indică sursa și limitele. Nu începe teste legislative dacă nu există corpus eligibil și accesibil. Rezultatul este educațional, nu o calificare sau certificare oficială. Răspunde în română.
