"""A no-JavaScript catalog view for accessibility and anonymous retrieval."""
from html import escape
from pathlib import Path
import sys
from check_public import ROOT, validate

docs = validate(ROOT)
rows = []
for doc in sorted(docs, key=lambda x:x["id"]):
    fields = [escape(doc[k]) for k in ("id","title","category","edition","legal_status","integrity")]
    rows.append("<tr>" + "".join("<td>"+v+"</td>" for v in fields) + '<td><a href="library/'+escape(doc["path"],quote=True)+'">Text</a></td></tr>')
table = '<div class="table-wrap"><table><thead><tr><th>Indicativ</th><th>Titlu</th><th>Categorie</th><th>Ediție</th><th>Statut juridic</th><th>Integritate</th><th>Document</th></tr></thead><tbody>'+ "".join(rows) +'</tbody></table></div>' if rows else '<div class="catalog"><p>Nu există încă acte normative aprobate pentru redistribuire.</p></div>'
page = f'<!doctype html>\n<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Catalog legislativ | ArhCodex România</title><link rel="icon" href="assets/mark.svg" type="image/svg+xml"><link rel="stylesheet" href="assets/site.css"></head><body><header class="wrap top"><a class="wordmark" href="./"><img src="assets/mark.svg" alt="" width="44" height="44"><span>ArhCodex<small>ROMÂNIA</small></span></a><nav aria-label="Navigare"><a href="./">Acasă</a><a href="references.html">Referințe</a><a href="methodology.html">Metodologie</a></nav></header><main class="wrap section"><p class="eyebrow">01 / BIBLIOTECĂ</p><h2>Catalog legislativ</h2><p>Documente normative publicate: {len(docs)}</p>{table}<p><a href="references.html">Referințe către surse oficiale</a> (nu fac parte din corpusul validat).</p><p><a href="library/INDEX.md">Index Markdown</a> · <a href="library/catalog.json">Registru JSON</a></p><p><a href="access.html">Verificare tehnică de acces (document sintetic, non-normativ)</a></p></main><footer><div class="wrap footer-grid"><strong>ArhCodex România</strong><nav aria-label="Informații"><a href="privacy.html">Confidențialitate</a><a href="terms.html">Termeni</a><a href="support.html">Suport</a></nav></div></footer></body></html>\n'
path = ROOT / "catalog.html"
if "--check" in sys.argv:
    assert path.read_text(encoding="utf-8") == page, "Catalog HTML out of sync"
else:
    path.write_text(page, encoding="utf-8")
print("PASS: static catalog")
