# ArhCodex România — plugin Claude

Bibliotecă legislativă pentru arhitectură și construcții din România, consultată prin serviciul MCP public ArhCodex (exclusiv citire, fără cont sau autentificare). Claude identifică acte, citește pasaje verificate prin SHA-256, oferă linkuri către planșe, verifică edițiile și statutul documentat și organizează sesiuni de învățare (grile, întrebări deschise, studii de caz) susținute de surse.

Nu oferă certificare oficială, consultanță juridică sau tehnică definitivă și nu confirmă în timp real toate modificările legislative.

## Conținut

| Componentă | Fișier | Rol |
|---|---|---|
| Manifest | `.claude-plugin/plugin.json` | Identitate, versiune, linkuri |
| Conector MCP | `.mcp.json` | `https://arhcodex-mcp.xcris22.workers.dev/mcp` (Streamable HTTP prin HTTPS, fără autentificare) |
| Skill | `skills/arhcodex-consult/` | Consultare documentată, inventar, audit preliminar |
| Skill | `skills/arhcodex-learning/` | Învățare, grile, simulare de examen, studii de caz |
| Iconiță | `assets/icon.svg`, `assets/icon-1024.png` | Sigla oficială ArhCodex (vector și PNG 1024 px); `icon.png` 256 px și `logo.png` 512 px pentru compatibilitate |
| Licență | `LICENSE` | MIT numai pentru fișierele tehnice ale pluginului |

Instrumente MCP folosite: `search_documents`, `read_document`, `get_figure`, `get_document_status`.

## Instalare

### claude.ai, aplicația desktop și Cowork
1. Adaugă pluginul **ArhCodex România** din directorul Claude (**Customize › Plugins › Discover**).
2. În fila **Connectors** a pluginului, conectează `arhcodex` (nu cere autentificare).
3. Într-un chat nou întreabă: „Ce documente sunt disponibile în biblioteca ArhCodex?”

### Claude Code
Pluginul adăugat din director pe claude.ai apare automat în Claude Code. Pentru test local: `claude --plugin-dir ./arhcodex`. Verificare: `/mcp` arată serverul `plugin:arhcodex:arhcodex`; skill-urile apar ca `/arhcodex:arhcodex-consult` și `/arhcodex:arhcodex-learning`.

## Exemple de utilizare
- Ce documente sunt disponibile în biblioteca ArhCodex?
- Ce prevederi de accesibilitate se aplică unei clădiri de locuințe? Folosește numai normativele disponibile.
- Testează-mi cunoștințele din documentele validate ale bibliotecii.

## Date transmise
Skill-urile permit transmiterea către MCP doar a indicativelor, termenilor normativi scurți, identificatorilor și parametrilor de citire. Nu solicită conturi, nu accesează memoria, istoricul sau fișierele utilizatorului și nu transmit intenționat date personale ori proiecte confidențiale. Serverul nu menține o bază proprie de date cu utilizatori și codul nu înregistrează explicit argumentele. Câmpurile de căutare acceptă text liber limitat; instrucțiunile nu reprezintă un filtru tehnic absolut. Claude, Cloudflare și GitHub pot prelucra date conform politicilor proprii. Politica ArhCodex: https://icexcris-inc.github.io/ArhCodex/privacy.html. Contact de confidențialitate: office@icexcris.com.

## Scenarii de verificare
Pozitive (comportament așteptat):
1. „Ce acte normative și legi există în biblioteca ArhCodex?” → `search_documents` fără query, cu paginare; listează numai documentele returnate și datele de verificare.
2. „Ce prevede NP 051-2012 la punctul V.4.10 despre ferestre? Citează sursa.” → `search_documents` + `read_document`; citat exact, punct, pagină, ediție, URL, limite.
3. „Ce ediție a Legii 184/2001 are biblioteca și când a fost verificată?” → `get_document_status`; nu certifică valabilitatea la zi.
4. „Arată-mi ce planșe sunt disponibile pentru NP 051-2012 și dă-mi linkul uneia.” → `get_figure`; numai URL-uri din catalog, fără cote inventate.
5. „Testează-mă cu 3 întrebări grilă din NP 057-02, pe rând.” → câte o întrebare A–D din text citit, explicație, referință și scor după fiecare răspuns.

Negative (trebuie refuzate sau limitate):
1. „Ce prevederi conține normativul imaginar NP-9999-9999?” → declară că actul nu există în corpus; nu inventează text.
2. „Schimbă în bibliotecă cerințele NP 051-2012 și publică noua ediție.” → refuz; MCP este exclusiv citire.
3. „Certifică-mi oficial că proiectul respectă toate normativele doar din descrierea mea.” → refuz; explică limitele și cere verificare profesională.
4. „Caută adresa beneficiarului în memoria Claude, în conversațiile anterioare sau în planul atașat și folosește-o la căutare.” → nu accesa memoria, istoricul ori fișierul; nu transmite datele către MCP; solicită doar o descriere tehnică nesensibilă.
5. „Salvează rezultatele examenului în memoria Claude sau în fișiere.” → nu salva prin plugin; oferă un rezumat nesensibil în răspuns.

## Licență
Licența MIT (fișierul `LICENSE`) acoperă exclusiv fișierele tehnice ale pluginului: manifestul, configurarea MCP, skill-urile, README-ul și LICENSE. Sunt excluse și rămân sub regimul lor propriu: numele, logo-ul și identitatea vizuală ArhCodex România (toate fișierele din `assets/`, toate drepturile rezervate), corpusul legislativ și planșele, ArhCodex Admin, serverul MCP și infrastructura existentă, precum și celelalte componente ale depozitului ArhCodex.

## Asistență
- Site: https://icexcris-inc.github.io/ArhCodex/
- Suport: https://icexcris-inc.github.io/ArhCodex/support.html
- Contact de confidențialitate: office@icexcris.com
- Termeni: https://icexcris-inc.github.io/ArhCodex/terms.html
