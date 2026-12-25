"""A no-JavaScript catalog view for accessibility and anonymous retrieval."""
from html import escape
import sys
from check_public import ROOT, validate
from build_pages import render_page

docs = validate(ROOT)
rows = []
for doc in sorted(docs, key=lambda x:x["id"]):
    fields = [escape(doc[k]) for k in ("id","title","category","edition","legal_status","integrity")]
    rows.append("<tr>" + "".join("<td>"+v+"</td>" for v in fields) + '<td><a href="library/'+escape(doc["path"],quote=True)+'">Text</a></td></tr>')
table = '<div class="table-wrap"><table><thead><tr><th>Indicativ</th><th>Titlu</th><th>Categorie</th><th>Ediție</th><th>Statut juridic</th><th>Integritate</th><th>Document</th></tr></thead><tbody>'+ "".join(rows) +'</tbody></table></div>' if rows else '<div class="catalog"><p>Nu există încă acte normative aprobate pentru redistribuire.</p></div>'
page = render_page("Catalog legislativ", '<a href="./">Acasă</a><a href="references.html">Referințe</a><a href="methodology.html">Metodologie</a>', f'<main class="wrap section"><p class="eyebrow">01 / BIBLIOTECĂ</p><h1>Catalog legislativ</h1><p>Documente normative publicate: {len(docs)}</p>{table}<p><a href="references.html">Referințe către surse oficiale</a> (nu fac parte din corpusul validat).</p><p><a href="library/INDEX.md">Index Markdown</a> · <a href="library/catalog.json">Registru JSON</a></p><p><a href="access.html">Verificare tehnică de acces (document sintetic, non-normativ)</a></p></main>')
path = ROOT / "catalog.html"
if "--check" in sys.argv:
    assert path.read_text(encoding="utf-8") == page, "Catalog HTML out of sync"
else:
    path.write_text(page, encoding="utf-8")
print("PASS: static catalog")
