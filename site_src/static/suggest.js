/* Search suggestions for every search box on the site.
   WIBsuggest(input, items) where items is an array of [label, count] (or a promise of one).
   Suggestions are terms that start with what the reader typed, or have a word that does; the most used come first.
   Choosing one fills the box and runs the box's own search. */
(function () {
  const fold = s => (s || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  let uid = 0;
  window.WIBsuggest = function (input, items, opts = {}) {
    if (!input) return;
    const max = opts.max || 8;
    let list = null;
    Promise.resolve(items).then(v => { list = v.map(([t, n]) => ({ t, n: n || 0, k: fold(t) })); });
    const wrap = document.createElement("span"); wrap.className = "sgwrap";
    input.parentNode.insertBefore(wrap, input); wrap.appendChild(input);
    const ul = document.createElement("ul"); ul.className = "sugg"; ul.id = "sugg" + (++uid); ul.setAttribute("role", "listbox"); ul.hidden = true;
    wrap.appendChild(ul);
    input.setAttribute("autocomplete", "off"); input.setAttribute("aria-autocomplete", "list"); input.setAttribute("aria-controls", ul.id);
    let cur = [], act = -1, picking = false;
    function show() {
      const q = fold(input.value).trim();
      if (!list || q.length < 2) return hide();
      const starts = [], inside = [];
      for (const it of list) {
        if (it.k === q) continue;
        if (it.k.startsWith(q)) starts.push(it);
        else if (it.k.includes(" " + q)) inside.push(it);
      }
      const by = (a, b) => b.n - a.n || a.t.length - b.t.length;
      cur = starts.sort(by).concat(inside.sort(by)).slice(0, max);
      if (!cur.length) return hide();
      act = -1;
      ul.innerHTML = cur.map((it, i) => {
        const p = it.k.indexOf(q), lab = p >= 0 ? esc(it.t.slice(0, p)) + "<b>" + esc(it.t.slice(p, p + q.length)) + "</b>" + esc(it.t.slice(p + q.length)) : esc(it.t);
        return `<li role="option" id="${ul.id}-${i}" data-i="${i}"><span class="sl">${lab}</span>${it.n ? `<span class="sn">${it.n.toLocaleString("en")}</span>` : ""}</li>`;
      }).join("");
      ul.hidden = false; input.setAttribute("aria-expanded", "true");
    }
    function hide() { ul.hidden = true; cur = []; act = -1; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); }
    function mark() {
      [...ul.children].forEach((li, i) => li.classList.toggle("on", i === act));
      if (act >= 0) input.setAttribute("aria-activedescendant", `${ul.id}-${act}`); else input.removeAttribute("aria-activedescendant");
    }
    function pick(i) {
      const it = cur[i]; if (!it) return;
      picking = true; input.value = it.t; hide();
      input.dispatchEvent(new Event("input", { bubbles: true })); picking = false;
      if (opts.onPick) opts.onPick(it.t);
    }
    input.addEventListener("input", () => { if (!picking) show(); });
    input.addEventListener("keydown", e => {
      if (ul.hidden) return;
      if (e.key === "ArrowDown") { act = (act + 1) % cur.length; mark(); e.preventDefault(); }
      else if (e.key === "ArrowUp") { act = (act - 1 + cur.length) % cur.length; mark(); e.preventDefault(); }
      else if (e.key === "Enter" && act >= 0) { pick(act); e.preventDefault(); }
      else if (e.key === "Escape") hide();
    });
    input.addEventListener("blur", () => setTimeout(hide, 150));
    ul.addEventListener("mousedown", e => { const li = e.target.closest("li"); if (li) { e.preventDefault(); pick(+li.dataset.i); } });
  };
})();
