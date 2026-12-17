# Confidențialitate

ArhCodex este un proiect independent. Site-ul public este static, găzduit de GitHub Pages. Codul site-ului nu include conturi de utilizator, formulare de colectare, scripturi de analiză, publicitate sau cookie-uri proprii.

GitHub poate prelucra date tehnice asociate accesării site-ului, conform propriei [declarații de confidențialitate](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).

Funcțiile ChatGPT și Claude se desfășoară în serviciile OpenAI și Anthropic, conform politicilor lor de confidențialitate: [OpenAI](https://openai.com/policies/privacy-policy/) și [Anthropic](https://www.anthropic.com/legal). Aceste platforme pot prelucra și păstra conversații, fișiere și rezultate ale instrumentelor potrivit planului, setărilor și politicilor aplicabile. ArhCodex nu controlează aceste prelucrări și nu operează un server propriu de stocare sau analiză integrală a conversațiilor ori planurilor utilizatorilor. Pluginurile sunt concepute pentru citirea bibliotecii publice, nu pentru încărcarea fișierelor utilizatorilor pe GitHub.

În cazul utilizării ArhCodex prin Grok, Grok Bot sau Cursor (Grok Build), dacă integrarea este disponibilă în contul utilizatorului, platforma gazdă poate prelucra conversații și rezultate ale instrumentelor potrivit politicii aplicabile: [xAI](https://x.ai/privacy) și [Cursor](https://cursor.com/privacy). Pluginul propus folosește același serviciu MCP public de citire; nu adaugă un serviciu propriu de stocare, conturi sau colectare de date. Disponibilitatea în marketplace și testarea în aplicație rămân distincte.

Nu posta proiecte, date personale sau documente confidențiale în GitHub Issues, care sunt publice.

Pentru întrebări privind proiectul, confidențialitatea și exercitarea drepturilor privind datele personale, scrie la office@icexcris.com sau consultă secțiunea [Suport](SUPPORT.md). Nu publica date sensibile. Corespondența trimisă voluntar prin e-mail, inclusiv adresa expeditorului și conținutul mesajului, este prelucrată pentru soluționarea solicitării.

Datele tehnice de acces sunt gestionate de platformele de găzduire și utilizare, conform politicilor lor. ArhCodex nu păstrează o bază proprie de date despre vizitatori. Mesajele publicate voluntar în Issues pot conține identificatorul GitHub, textul raportării și datele furnizate; sunt utilizate pentru trierea erorilor și pot rămâne în istoricul public al GitHub. Nu există un termen fix de retenție propriu pentru acele raportări. Poți solicita corectarea sau eliminarea datelor publicate din spațiul administrat de proiect, în limitele instrumentelor GitHub; copiile externe pot rămâne în afara controlului nostru. Nu este necesară trimiterea de date personale pentru consultarea site-ului.

Aceste informații descriu implementarea curentă și trebuie revizuite dacă apar funcții de colectare sau procesare suplimentare.

## Serviciul MCP

Serviciul de consultare ArhCodex, găzduit pe Cloudflare Workers, procesează temporar parametrii necesari consultării bibliotecii publice: indicativul documentului, termeni scurți de căutare, poziția și dimensiunea fragmentului, respectiv identificatorul unei planșe. Scopul este returnarea materialului solicitat, nu publicitatea sau antrenarea modelelor de către ArhCodex. Serviciul nu solicită conturi, parole, plăți sau încărcări de planuri și nu menține o bază proprie de date cu utilizatori.

Nu introduce date personale, adrese de proiecte, informații confidențiale sau conversații integrale în argumentele MCP. Câmpurile de căutare acceptă text liber limitat; instrucțiunile pluginului reduc riscul de transmitere accidentală, dar nu garantează filtrarea tuturor datelor personale. Codul Workerului nu înregistrează explicit argumentele și nu transmite termenii căutării către GitHub; solicită doar fișiere publice din catalog.

La 15.12.2026 a fost eliminată configurația explicită de observabilitate persistentă a Workerului; verificarea ulterioară prin API a returnat observability null, cu Logpush dezactivat și fără consumatori de loguri configurați. Aceasta nu înseamnă ștergerea datelor istorice și nu garantează lipsa oricărei telemetrii la nivelul infrastructurii Cloudflare sau GitHub. Furnizorii pot prelucra date tehnice de acces conform propriilor politici, inclusiv [politica Cloudflare](https://www.cloudflare.com/privacypolicy/).
