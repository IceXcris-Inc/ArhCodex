"""Render project-owned Markdown policy pages as readable static HTML."""
from html import escape
from pathlib import Path
import re
import sys
ROOT = Path(__file__).resolve().parents[1]
PAGES = {"METHODOLOGY.md":"methodology.html","PRIVACY.md":"privacy.html","TERMS.md":"terms.html","SUPPORT.md":"support.html","library/ACCESS-CHECK.md":"access.html"}

def render_page(title, nav, main):
    return f'<!doctype html>\n<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)} | ArhCodex România</title><link rel="icon" href="assets/mark.svg" type="image/svg+xml"><link rel="stylesheet" href="assets/site.css"></head><body><header class="wrap top"><a class="wordmark" href="./"><img src="assets/mark.svg" alt="" width="44" height="44"><span>ArhCodex<small>ROMÂNIA</small></span></a><nav aria-label="Navigare">{nav}</nav></header>{main}<footer><div class="wrap footer-grid"><strong>ArhCodex România</strong><nav aria-label="Informații"><a href="privacy.html">Confidențialitate</a><a href="terms.html">Termeni</a><a href="support.html">Suport</a></nav></div></footer></body></html>\n'

def inline(text):
    text = escape(text)
    def link(m):
        label, url = m.groups()
        url = PAGES.get(url, url)
        if not (url.startswith("https://") or url in PAGES.values()):
            return label
        return f'<a href="{url}">{label}</a>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, text)

def render(src):
    lines = src.read_text(encoding="utf-8").splitlines()
    title = lines[0].removeprefix("# ")
    output = [f'<h1>{escape(title)}</h1>']
    in_list = False
    for line in lines[1:]:
        item = re.match(r"^(?:- |\d+\. )(.*)", line)
        if item:
            if not in_list:
                output.append("<ul>")
                in_list = True
            output.append(f"<li>{inline(item.group(1))}</li>")
            continue
        if in_list:
            output.append("</ul>")
            in_list = False
        if line.startswith("## "):
            output.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.strip():
            output.append(f"<p>{inline(line)}</p>")
    if in_list:
        output.append("</ul>")
    return render_page(title, '<a href="./">Acasă</a><a href="index.html#biblioteca">Bibliotecă</a>', f'<main class="wrap section prose"><p class="eyebrow">ARHCODEX / INFORMAȚII</p>{"".join(output)}</main>')

if __name__ == "__main__":
    for source, target in PAGES.items():
        expected = render(ROOT / source)
        dest = ROOT / target
        if "--check" in sys.argv:
            assert dest.read_text(encoding="utf-8") == expected, f"Out of sync: {target}"
        else:
            dest.write_text(expected, encoding="utf-8")
    print("PASS: policy and access pages")
