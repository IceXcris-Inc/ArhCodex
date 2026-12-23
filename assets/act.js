"use strict";
const $ = id => document.getElementById(id);
const say = text => { $("msg").textContent = text; clearTimeout(say.t); say.t = setTimeout(() => $("msg").textContent = "", 2800); };
const plain = s => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const act = document.body.dataset.act;

$("go").addEventListener("submit", e => {
  e.preventDefault();
  const id = ["pagina-", "pdf-"].map(p => p + $("n").value.trim()).find($);
  if (id) { location.hash = id; $("msg").textContent = ""; } else say("Pagina nu există în acest act.");
});

document.querySelector("main").addEventListener("click", async e => {
  if (e.target.matches(".cite")) {
    const page = e.target.parentElement.querySelector(".num");
    const text = `${act}, ${page.textContent.toLowerCase()}, ${page.href}`;
    try { await navigator.clipboard.writeText(text); say("Copiat: " + act + ", " + page.textContent.toLowerCase()); }
    catch { location.hash = page.hash; say("Copierea e blocată. Linkul paginii este în bara de adrese."); }
  } else if (e.target.tagName === "IMG") {
    const big = $("zoom").querySelector("img");
    big.src = e.target.src; big.alt = e.target.alt; $("zoom").showModal();
  }
});

// cuprins: se vede capitolul citit; celelalte rămân strânse
const items = [...document.querySelectorAll("#toc li")];
const parent = new Map();
let chapter = null;
for (const li of items) { if (li.className === "a") chapter = li; parent.set(li, chapter); }
let open = null;
function show() {
  const q = plain($("f").value.trim());
  for (const li of items) {
    li.hidden = q ? !plain(li.textContent).includes(q)
      : li.className === "b" && parent.get(li) !== null && parent.get(li) !== open;
  }
}
$("f").addEventListener("input", show);

const wide = matchMedia("(min-width:801px)");
if (!wide.matches) $("toc").open = false;
$("toc").querySelector("summary").addEventListener("click", e => { if (wide.matches) e.preventDefault(); });
wide.addEventListener("change", () => { if (wide.matches) $("toc").open = true; });

const links = new Map(items.map(li => { const a = li.firstElementChild; return [a.hash.slice(1), a]; }));
const marks = [...links.keys()].map($).filter(Boolean);
let current, queued = false;
function mark() {
  queued = false;
  const top = document.querySelector(".head").getBoundingClientRect().bottom;
  let hit = marks[0];
  for (const m of marks) { if (m.getBoundingClientRect().top > 130) break; hit = m; }
  if (!hit) return;
  const a = links.get(hit.id);
  $("here").textContent = top < 60 ? act + (a.parentElement.className === "p" ? ", pagina " : "  /  ") + a.textContent : "";
  if (hit === current) return;
  if (current) links.get(current.id).removeAttribute("aria-current");
  current = hit;
  a.setAttribute("aria-current", "true");
  open = parent.get(a.parentElement);
  show();
  const box = document.querySelector("aside");
  if (wide.matches) box.scrollTop += a.getBoundingClientRect().top - box.getBoundingClientRect().top - box.clientHeight / 2;
}
addEventListener("scroll", () => { if (!queued) { queued = true; requestAnimationFrame(mark); } }, { passive: true });
show(); mark();
