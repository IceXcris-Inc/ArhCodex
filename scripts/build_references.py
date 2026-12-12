"""Generate a separate public directory of official source links (not a normative corpus)."""
import json
from datetime import date
from html import escape
import re
import sys
from check_public import ROOT, require, ID_RE
from build_pages import render_page

def generate(root):
    data = json.loads((root / "references.json").read_text(encoding="utf-8"))
    require(set(data) == {"schema_version","checked_at","references"} and data["schema_version"] == 1, "Invalid references schema")
    date.fromisoformat(data["checked_at"])
    ids=set()
    rows=[]
    for ref in data["references"]:
        require(set(ref)=={"id","title","category","url"} and all(isinstance(v,str) and v.strip() for v in ref.values()), "Invalid reference")
        require(ID_RE.fullmatch(ref["id"]) and ref["id"] not in ids, "Invalid reference ID")
        require(re.fullmatch(r"https://legislatie\.just\.ro/Public/DetaliiDocument/[0-9]+",ref["url"]), "Source is not an allowed official Portal URL")
        require(not any(c in ref["title"]+ref["category"] for c in "|\n<>[]"), "Unsafe reference metadata")
        ids.add(ref["id"])
        rows.append(ref)
    rows.sort(key=lambda r:(r["category"],r["id"]))
    intro="Referințe externe către Portalul Legislativ. Nu reprezintă documente integrale publicate în biblioteca ArhCodex și nu sunt temei de consultare automată. Accesibilitatea la data verificării nu confirmă valabilitatea juridică sau forma actuală."
    md=["# Referințe oficiale","",""+intro,"",f"Verificare acces: {data['checked_at']}. Referințe: {len(rows)}.","","| Indicativ | Titlu | Categorie | Sursă |","| --- | --- | --- | --- |"]
    table=[]
    for r in rows:
        md.append(f"| {r['id']} | {r['title']} | {r['category']} | [Portal Legislativ]({r['url']}) |")
        table.append("<tr>"+"".join("<td>"+escape(r[k])+"</td>" for k in ("id","title","category"))+'<td><a href="'+escape(r["url"],quote=True)+'" rel="noopener noreferrer">Portal Legislativ ↗</a></td></tr>')
    page = render_page("Referințe oficiale", '<a href="./">Acasă</a><a href="catalog.html">Catalog</a>', '<main class="wrap section"><p class="eyebrow">01 / SURSE OFICIALE</p><h2>Referințe legislative</h2><p class="intro">'+escape(intro)+'</p><p>'+str(len(rows))+' referințe · Acces verificat '+escape(data["checked_at"])+'</p><div class="table-wrap"><table><thead><tr><th>Indicativ</th><th>Titlu</th><th>Categorie</th><th>Sursă</th></tr></thead><tbody>'+''.join(table)+'</tbody></table></div><p><a href="catalog.html">Înapoi la biblioteca validată</a></p></main>')
    return {"REFERENCES.md":"\n".join(md)+"\n","references.html":page}
if __name__=="__main__":
    for name,value in generate(ROOT).items():
        target=ROOT/name
        if "--check" in sys.argv:
            require(target.read_text(encoding="utf-8")==value, f"Out of sync: {name}")
        else:
            target.write_text(value,encoding="utf-8")
    print("PASS: official references directory")
