# Confidențialitate

ArhCodex este un proiect independent. Site-ul public este static, găzduit de GitHub Pages. Codul site-ului nu include conturi de utilizator, formulare de colectare, scripturi de analiză, publicitate sau cookie-uri proprii.

GitHub poate prelucra date tehnice asociate accesării site-ului, conform propriei [declarații de confidențialitate](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).

Funcțiile ChatGPT, atunci când sunt disponibile, se desfășoară în serviciul OpenAI, conform [politicii sale de confidențialitate](https://openai.com/policies/privacy-policy/). ArhCodex nu operează un server propriu de stocare sau analiză integrală a conversațiilor ori planurilor utilizatorilor. Pluginul este conceput pentru citirea bibliotecii publice, nu pentru încărcarea fișierelor utilizatorilor pe GitHub.

Nu posta proiecte, date personale sau documente confidențiale în GitHub Issues, care sunt publice.

Pentru întrebări privind proiectul și confidențialitatea, folosește secțiunea [Suport](SUPPORT.md), fără a publica date sensibile.

Datele tehnice de acces sunt gestionate de platformele de găzduire și utilizare, conform politicilor lor. ArhCodex nu păstrează o bază proprie de date despre vizitatori. Mesajele publicate voluntar în Issues pot conține identificatorul GitHub, textul raportării și datele furnizate; sunt utilizate pentru trierea erorilor și pot rămâne în istoricul public al GitHub. Nu există un termen fix de retenție propriu pentru acele raportări. Poți solicita corectarea sau eliminarea datelor publicate din spațiul administrat de proiect, în limitele instrumentelor GitHub; copiile externe pot rămâne în afara controlului nostru. Nu este necesară trimiterea de date personale pentru consultarea site-ului.

Aceste informații descriu implementarea curentă și trebuie revizuite dacă apar funcții de colectare sau procesare suplimentare.

## Serviciul MCP (la activare)

Serviciul de consultare ArhCodex găzduit pe Cloudflare Workers primește argumentele strict necesare funcției selectate, inclusiv cuvintele de căutare, indicativul documentului și poziția fragmentului. Aceste informații sunt procesate pentru a returna materialul din corpusul public, nu pentru antrenarea modelelor sau pentru publicitate. Nu include încărcare de planuri, conturi, plăți ori o bază de date proprie de utilizatori. Nu trimite date personale sau conținut confidențial în câmpurile de căutare. Codul nu înregistrează argumentele și nu transmite căutarea către GitHub, ci solicită exclusiv fișiere publice din catalog. Cloudflare și GitHub pot prelucra date tehnice de acces; Cloudflare gestionează și telemetria tehnică configurată pentru funcționarea serviciului, conform [politicii sale de confidențialitate](https://www.cloudflare.com/privacypolicy/). Nu pretindem că furnizorii de infrastructură nu păstrează date tehnice.
