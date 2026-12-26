# ArhCodex MCP

Serviciu MCP public activ, Cloudflare Worker stateless, fără dependențe npm, fără servicii AI,
baze de date, secrete, acces privat ori operațiuni de scriere.
Transport Streamable HTTP JSON-RPC la /mcp. Protocolul modern 2026-07-28 folosește `server/discover`, metadate per-request și headerele obligatorii `MCP-Protocol-Version`, `Mcp-Method` și `Mcp-Name` pentru apelurile de instrumente. Nu folosește handshake `initialize`, `ping` sau notificări client. Sunt păstrate compatibil versiunile legacy 2025-11-25, 2025-06-18 și 2025-03-26, inclusiv handshake-ul lor `initialize` și `ping`. Versiunea Worker: 0.2.0. Cele patru instrumente au fost testate prin ChatGPT și, pentru ArhCodex 3.0.7, prin Claude Code cu MCP configurat explicit. Aceste teste nu certifică toate versiunile clienților sau conectarea automată din director.
Implementarea minimală evită o infrastructură suplimentară; nu pretinde
conformitate cu extensii MCP neimplementate. Endpointul public acceptă orice origină HTTPS sinctactic canonică, plus HTTP numai pentru loopback local (localhost, 127.0.0.1, ::1); respinge originile opace, nesigure, ne-HTTPS sau malformate. Fără listă fixă de allowlist, astfel încât orice client de browser poate interopera. CORS nu permite credențiale, cookie-uri sau Authorization; preflight-ul `OPTIONS` permite exclusiv `POST` și headerele MCP necesare.

## Instrumente
- search_documents: metadate din catalog, paginare și căutare fără diacritice.
- read_document: text original exact, SHA-256 înainte de returnare, offset UTF-16,
  expresie literală opțională, limită 12.000 caractere.
- get_figure: inventar, URL public și SHA-256 din catalog; returnează numai planșele cu dovadă explicită, necontradictorie, de aprobare pentru activul individual. Dovezile mixte sau în așteptare sunt excluse. Nu returnează imaginea binară și nu interpretează desenul.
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
Worker-ul este deja public pe `arhcodex-mcp.xcris22.workers.dev`. Pentru deploy-uri viitoare, folosește integrarea Cloudflare API existentă, fără token suplimentar. Înainte de deploy: confirmă planul Workers Free, aprobarea codului și politica de confidențialitate. Nu modifica DNS, abonamente, tokenuri, alte Workers sau draftul Marketplace 2.2.2. Verifică hashul modulului încărcat, bindings goale și lipsa rutelor suplimentare. După deploy, probează /health și /mcp de la un client anonim, inclusiv toate instrumentele și erorile. Nu activa servicii cu costuri.

## Verificarea domeniului în portal

Dacă portalul solicită un challenge, configurează exclusiv valoarea exactă afișată
de portal în binding-ul plain_text OPENAI_DOMAIN_CHALLENGE. Endpointul GET
/.well-known/openai-apps-challenge returnează exact această valoare fără JSON.
Fără binding endpointul returnează 404. Nu introduce credențiale în acest câmp.

## MCP Registry

- `server.json` pregătește listarea publică `io.github.icexcris-inc/arhcodex-romania`, versiunea 0.2.0.
- Publicarea este exclusiv manuală prin `.github/workflows/publish-mcp.yml`, doar de pe `main`, cu confirmarea explicită `PUBLISH`.
- Autentificarea folosește GitHub OIDC și verificarea semnăturii `mcp-publisher`; nu există token permanent sau secret de Registry. Publisher-ul este fixat la v1.8.42, verificat cu cosign, iar `server.json` este validat înainte de autentificare.
- Workflow-ul nu rulează la push sau pull request și nu face deploy în Cloudflare.
- Registry-ul MCP este încă în preview. Metadata este pregătită, dar nu a fost publicată. Publicarea va necesita declanșarea manuală separată după deploy și recepția QA.

## Licență și limitare trafic

Repository-ul nu declară o licență generală pentru codul MCP. Licențele corpusului și ale pluginurilor sunt distincte; această implementare nu acordă implicit drepturi de reutilizare asupra codului sau documentelor.

Nu este activată o limitare per-client. Workers Free aplică o cotă de 100.000 de request-uri pe zi la nivelul planului, nu o cotă echitabilă per utilizator. Nu adăugăm un binding de rate limiting până când costul incremental și cheia de identificare echitabilă sunt confirmate; limitarea nativă Cloudflare este aproximativă per locație, iar IP-urile pot fi partajate de utilizatori legitimi.
