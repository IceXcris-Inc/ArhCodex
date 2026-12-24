"""Pagina de citire a unui act: Markdown aprobat -> HTML static, cu ancore pe pagini.

Textul normativ nu se modifică; se adaugă numai navigare, ancore și antet.
"""
from html import escape, unescape
import re
import unicodedata
from urllib.parse import urlsplit

from markdown_it import MarkdownIt
from check_public import FormattingHTML, https_url, require

# Only emit canonical inert tags, even if the validator and browser disagree
# about where an HTML token ends. Keep entities and escape every other '<'.
TAG = re.compile(
    r'</?(?:' + '|'.join(sorted(FormattingHTML.TAGS)) + r') */?>'
    r'|<t[dh](?: (?:rowspan|colspan)="[1-9][0-9]*")+>'
    r'|<span class="arhcodex-list-label">|<col width="[1-9][0-9]{0,3}" */?>|<'
)

# Reperele de pagină din corpus; restul rândului (ex. Monitorul Oficial) rămâne afișat.
PAGE = re.compile(
    r"Pagina tipărită (?P<t1>\d+) \(PDF original (?P<p1>\d+)\)"
    r"|PDF p\. (?P<p2>\d+)(?: / pagina tipărită (?P<t2>\d+))?"
    r"|Pagina PDF (?P<p3>\d+)|Pagina (?P<t3>\d+)$"
)
SHEET = "Fișa editorială ArhCodex"
SHEET_END = re.compile(r"Text(ul)? (confruntat cu originalul|oficial afișat de Portalul Legislativ)$")
MONTHS = ("ianuarie februarie martie aprilie mai iunie iulie august "
          "septembrie octombrie noiembrie decembrie").split()
OWN_IDS = {"text", "toc", "f", "go", "n", "here", "msg", "zoom"}
DOCS = "../../library/documents/"


def formatting(tokens, index, options, env):
    return TAG.sub(lambda m: "&lt;" if m[0] == "<" else m[0], tokens[index].content)


def slug(text):
    text = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60] or "sectiune"


def unique(name, used):
    result, n = name, 2
    while result in used:
        result, n = f"{name}-{n}", n + 1
    used.add(result)
    return result


def outside(href, css=""):
    return f'<a{css} href="{escape(href)}" target="_blank" rel="noopener">'


def drawings(body):
    """Schemele și tabelele desenate din caractere își păstrează coloanele; restul textului curge."""
    return re.sub(r"<pre>(.*?)</pre>", lambda m: f'<div class="dw" tabindex="0">{m[0]}</div>'
                  if re.search(r"[\u2500-\u257f]|(?<!\S)-{30,}(?!\S)", unescape(m[1])) else m[0], body, flags=re.S)


def link_acts(body, ids, own):
    """Leagă numai indicativele complete ale actelor din bibliotecă."""
    def link(m):
        target = f"{m[1]}-{m[2]}-{m[3]}"
        return f'<a class="act" href="../{target}/">{m[0]}</a>' if target in ids and target != own else m[0]
    chunks, inside = re.split(r"(<[^>]+>)", body), False
    for i, chunk in enumerate(chunks):
        if chunk.startswith("<a "):
            inside = True
        elif chunk == "</a>":
            inside = False
        elif not chunk.startswith("<") and not inside:
            chunks[i] = re.sub(r"\b(NP|GP|GT|GE|MP|P|C|I|CR|ST)[ -]?(\d{1,3})[-/ ]((?:19|20)\d\d)\b", link, chunk)
    return "".join(chunks)


def contents(heads):
    # Cuprinsul din original repetă titlurile; navigarea începe la primul titlu reluat în corp.
    again = [i for i, h in enumerate(heads) if i and slug(h[1])[:12] == slug(heads[0][1])[:12]]
    nav = heads[again[0]:] if again else heads
    # Lista anexelor le anunță încă o dată.
    last = {slug(h[1]): h for h in nav}
    return [h for h in nav if not h[1].startswith("Anexa") or last[slug(h[1])] is h]


def reading_page(doc, data, ids):
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    md.disable("lheading")  # un rând urmat de „-” este enumerare, nu titlu
    md.renderer.rules["html_block"] = md.renderer.rules["html_inline"] = formatting
    # Unele extrageri au <pre> scăpat; filtrul de mai sus îl păstrează inert.
    tokens = md.parse(data.decode("utf-8").replace("&lt;pre>", "<pre>").replace("&lt;/pre>", "</pre>"))
    assets = {a["path"].removeprefix("documents/") for a in doc.get("assets", [])}
    marks = {i: m for i, t in enumerate(tokens) if t.type == "heading_open"
             and (m := PAGE.match(tokens[i + 1].content))}
    has_printed = any(m["t1"] or m["t2"] or m["t3"] for m in marks.values())
    pdf = doc["source_url"] if urlsplit(doc["source_url"]).path.lower().endswith(".pdf") else None
    used, heads, pages, text, sheet, pending = set(OWN_IDS), [], [], [], [], []
    target = text

    def flush():
        target.append(md.renderer.render(pending, md.options, {}))
        pending.clear()

    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t.type == "heading_open":
            title = tokens[i + 1].content.strip()
            if i in marks:
                flush()
                target = text
                m = marks[i]
                file_page, printed = m["p1"] or m["p2"] or m["p3"], m["t1"] or m["t2"] or m["t3"]
                number = printed or file_page
                anchor = unique(("pagina-" if printed or not has_printed else "pdf-") + number, used)
                label = "Pagina " + ("" if printed else "PDF ") + number
                pages.append((anchor, number))
                rest = title[m.end():].strip(" /")
                text.append(f'<div class="pg" id="{anchor}"><a class="num" href="#{anchor}">{label}</a>'
                            + (f"<span>{escape(rest)}</span>" if rest else "")
                            + '<button type="button" class="cite">Copiază citarea</button>'
                            + (outside(f"{pdf}#page={file_page}", ' class="orig"') +
                               f"Vezi în PDF, p. {file_page}</a>" if pdf and file_page else "") + "</div>")
                i += 3
                continue
            if title.startswith(SHEET) or SHEET_END.match(title):
                flush()
                target = sheet if title.startswith(SHEET) else text
                i += 3
                continue
            if not title or i == 0 and t.tag == "h1":  # titlul actului este deja în antet
                i += 3
                continue
            if t.tag == "h1":
                t.tag = tokens[i + 2].tag = "h2"
            anchor = unique(slug(title), used)
            t.attrSet("id", anchor)
            # „Capitolul IV” își are numele în paragraful următor.
            if re.fullmatch(r"(Capitolul|Secțiunea)\s+\w+", title, re.I) and tokens[i + 3].type == "paragraph_open":
                name = re.sub(r"( \w)+$", "", " ".join(tokens[i + 4].content.split()))  # fără literele de figură
                if len(name) < 120:
                    title += ". " + (name.capitalize() if name.isupper() else name)
                    t.attrSet("class", "cap")
            heads.append((t.tag, title.rstrip(" :"), anchor))
        inline = t.children or []
        for token, following in zip(inline, inline[1:]):  # enumerarea începe pe rând nou
            if token.type == "softbreak" and following.type == "text" and re.match(r"[-–](\s|$)", following.content):
                token.type, token.tag = "hardbreak", "br"
        for token in inline:
            if token.type == "image":
                src = token.attrGet("src")
                require(src in assets, f"Unexpected image in {doc['id']}")
                token.attrSet("src", DOCS + src)
                token.attrSet("loading", "lazy")
            elif token.type == "link_open":
                href = token.attrGet("href")
                require(https_url(href) or href.startswith("#") or href in assets,
                        f"Unexpected link in {doc['id']}")
                if href in assets:
                    token.attrSet("href", DOCS + href)
        pending.append(t)
        i += 1
    flush()
    require("".join(text).strip() or not "".join(sheet).strip(), f"Text only in editorial sheet: {doc['id']}")

    body = link_acts("".join(text), ids, doc["id"])
    body = drawings(body)
    body = body.replace("<table>", '<div class="tw" tabindex="0"><table>').replace("</table>", "</table></div>")
    nav = contents(heads)
    toc = "".join(f'<li class="{"a" if tag in ("h2", "h3") else "b"}"><a href="#{anchor}">{escape(title)}</a></li>'
                  for tag, title, anchor in nav) or "".join(
                  f'<li class="p"><a href="#{anchor}">{number}</a></li>' for anchor, number in pages)
    d = {k: escape(v) for k, v in doc.items() if isinstance(v, str)}
    year, month, day = doc["legal_checked_at"].split("-")
    if doc["source_url"].rstrip("/") == "https://legislatie.just.ro":
        source = "Linkul exact către original lipsește"
    else:
        source = f'{outside(doc["source_url"])}{escape(urlsplit(doc["source_url"]).netloc.removeprefix("www."))}</a>'
    warning = ""
    if "OCR" in doc["edition"] + doc["legal_status"]:
        warning = ('<p class="warn"><strong>Text obținut prin OCR.</strong> Poate conține litere, cifre sau tabele '
                   "greșite. Verifică în original orice valoare înainte de a o folosi în proiect.</p>")
    return TEMPLATE.format(
        **d, name=d["id"].replace("-", " ", 1), summary=d["title"].rstrip("."), checked=f"{int(day)} {MONTHS[int(month) - 1]} {year}",
        source=source, warning=warning, toc=toc, tocname="Cuprins" if nav else "Pagini",
        hidden="" if toc else " hidden", nopages="" if pages else " hidden", body=body, sheet="".join(sheet)).encode()


TEMPLATE = """<!doctype html>
<html lang="ro"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'self'; script-src 'self'; base-uri 'none'">
<title>{name}: {title} | ArhCodex România</title>
<meta name="description" content="{summary}. Citește gratuit textul în biblioteca ArhCodex; rol consultativ.">
<link rel="canonical" href="https://icexcris-inc.github.io/ArhCodex/acte/{id}/">
<link rel="icon" href="../../assets/mark.svg" type="image/svg+xml">
<link rel="stylesheet" href="../../assets/act.css"></head>
<body data-act="{name}">
<a class="skip" href="#text">Sari la text</a>
<header class="top"><nav><a class="wordmark" href="../../"><img src="../../assets/mark.svg" alt="" width="30" height="30"><span>ArhCodex</span></a><a href="../../#biblioteca">Bibliotecă</a></nav>
<p id="here" aria-hidden="true"></p>
<form id="go"{nopages}><label for="n">Pagina</label><input id="n" inputmode="numeric" autocomplete="off" size="4" placeholder="pag."><button>Mergi</button></form></header>
<div class="head">
<h1><span>{name}</span> {title}</h1>
<dl>
<div><dt>Statut</dt><dd>{legal_status}</dd></div>
<div><dt>Verificat</dt><dd>{checked}</dd></div>
<div><dt>Ediție</dt><dd>{edition}</dd></div>
<div><dt>Sursa</dt><dd>{source}</dd></div>
</dl>{warning}
</div>
<section class="layout">
<aside{hidden}><details id="toc" open><summary>{tocname}</summary><input id="f" type="search" placeholder="Caută în listă" aria-label="Caută în listă"><ol>{toc}</ol></details></aside>
<main id="text">{body}</main>
<details class="fisa"><summary>Fișa editorială</summary>{sheet}<p>Integritate: {integrity}</p><p>SHA-256 text: <code>{sha256}</code></p><p><a href="../../library/{path}">Markdown original</a></p></details>
</section>
<dialog id="zoom" aria-label="Planșă mărită"><form method="dialog"><button>Închide</button></form><img alt=""></dialog>
<p id="msg" role="status"></p>
<div class="up"><a href="#" aria-label="Înapoi sus">↑</a></div>
<script src="../../assets/act.js"></script>
</body></html>
"""
