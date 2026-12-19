# ArhCodex MCP

Serviciu MCP public activ, Cloudflare Worker stateless, fără dependențe npm, fără servicii AI,
baze de date, secrete, acces privat ori operațiuni de scriere.
Transport Streamable HTTP JSON-RPC la /mcp, cu handshake pentru reviziile
2025-03-26, 2025-06-18 și 2025-11-25. Compatibilitatea cu revizia 2026-07-28 rămâne de verificat. Cele patru instrumente au fost testate prin ChatGPT și, pentru ArhCodex 3.0.7, prin Claude Code cu MCP configurat explicit. Aceste teste nu certifică toate versiunile clienților sau conectarea automată din director.
Implementarea minimală evită o infrastructură suplimentară; nu pretinde
conformitate cu extensii MCP neimplementate.

## Instrumente
- search_documents: metadate din catalog, paginare și căutare fără diacritice.
- read_document: text original exact, SHA-256 înainte de returnare, offset UTF-16,
  expresie literală opțională, limită 12.000 caractere.
- get_figure: inventar, URL public și SHA-256 din catalog; nu returnează imaginea
  binară și nu interpretează desenul.
- get_document_status: ediție, statut documentat, data verificării și sursă.

Exclusiv catalogul și fișierele publice aprobate, servite de GitHub Pages.
Nu se acceptă URL-uri furnizate de client, documente neaprobate, redirecturi,
identificatori necunoscuți sau hashuri neconcordante. Dacă publicarea GitHub Pages
se află în tranziție între două versiuni, textul cu hash diferit este refuzat.
Statutul documentat nu constituie confirmare legislativă în timp real.
Documentele sunt limitate la 4.000.000 de octeți, catalogul la 2.000.000 de octeți, offsetul la 4.000.000 de unități cod UTF-16; cererea JSON la 16 KiB.
Nu se trimit argumentele instrumentelor către GitHub Pages, doar căile validate.
Niciun jurnal de conversații sau argumente nu este scris de cod.

## Teste
    node --test mcp/worker.test.mjs
    LIVE=1 node --test mcp/worker.test.mjs

Testele offline folosesc exact corpusul din checkout, nu date legislative inventate.
Testul LIVE folosește GitHub Pages și verifică hashurile documentelor și o planșă.
Testarea runtime Workers, consumul CPU în limita Free, scanarea ChatGPT și
QA independentă sunt gate-uri distincte.

## Deploy
Integrarea Cloudflare API existentă este suficientă pentru upload-ul modulului
worker.mjs în Worker-ul dedicat arhcodex-mcp, fără token suplimentar.
Nu se activează workers.dev înaintea confirmării Workers Free, a aprobării
codului și a politicii de confidențialitate publicate. Nu se modifică DNS,
abonamente, tokenuri, alte Workers sau draftul Marketplace 2.2.2.
Verifică hashul modulului încărcat, bindings goale, lipsa rutelor și subdomeniul
dezactivat. După verificarea Free, probează /health și /mcp de la un client
anonim, inclusiv toate instrumentele și erorile. Dezactivează subdomeniul
imediat dacă testele eșuează. Nu activa servicii cu costuri.

## Verificarea domeniului în portal

Dacă portalul solicită un challenge, configurează exclusiv valoarea exactă afișată
de portal în binding-ul plain_text OPENAI_DOMAIN_CHALLENGE. Endpointul GET
/.well-known/openai-apps-challenge returnează exact această valoare fără JSON.
Fără binding endpointul returnează 404. Nu introduce credențiale în acest câmp.
