(async () => {
  const js = await (await fetch("/static/scholars.json")).json();
  const IBSET = new Set(js.ib);
  // [id, name, inst, n_ib, first_year, last_year, ib_share, [journal*10000 + year of each IB paper], sort key]
  const fold = s => s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const data = js.rows.map(r => ({ id: r[0], n: r[1], inst: r[2], ib: r[3], f: r[4], l: r[5], sh: r[6], ps: r[7], sk: r[8], key: fold(r[1] + " " + r[2]) }));
  const $ = id => document.getElementById(id);
  // suggestions: scholars by number of IB papers, and institutions by number of scholars
  const _ic = new Map(); data.forEach(d => { if (d.inst) _ic.set(d.inst, (_ic.get(d.inst) || 0) + 1); });
  if (window.WIBsuggest) WIBsuggest($("q"), data.map(d => [d.n, d.ib]).concat([..._ic]));
  const PER = 50;
  let sortK = "ib", dir = -1, page = 0, userSorted = false;
  const byName = (a, b) => a.sk.localeCompare(b.sk);

  // journals chosen in the panel (several at once); null means all
  const boxes = [...document.querySelectorAll("#jr input[type=checkbox]")];
  let jset = null;
  const syncJ = () => { const on = boxes.filter(b => b.checked).map(b => +b.value);
    jset = on.length === boxes.length ? null : new Set(on);
    $("jrl").textContent = !jset ? "all" : on.length === 0 ? "none" : on.length === 1 ? boxes.find(b => b.checked).parentElement.textContent.trim() : `${on.length} selected`; };
  boxes.forEach(b => b.addEventListener("change", () => { document.querySelectorAll("#jr .jquick button").forEach(x => x.setAttribute("aria-pressed", "false")); syncJ(); page = 0; view(); }));
  document.querySelectorAll("#jr .jquick button").forEach(bt => bt.addEventListener("click", () => {
    const q = bt.dataset.q; boxes.forEach(b => b.checked = q !== "none" && (q === "all" || (q === "ib") === IBSET.has(+b.value)));
    document.querySelectorAll("#jr .jquick button").forEach(x => x.setAttribute("aria-pressed", x === bt)); syncJ(); page = 0; view(); }));
  // years: two handles on one track
  let YMIN = 9999, YMAX = 0; for (const d of data) for (const c of d.ps) { const y = c % 10000; if (y < YMIN) YMIN = y; if (y > YMAX) YMAX = y; }
  const y0in = $("py0"), y1in = $("py1");
  for (const el of [y0in, y1in]) { el.min = YMIN; el.max = YMAX; el.step = 1; }
  y0in.value = YMIN; y1in.value = YMAX;
  const getPer = () => { const a = Math.min(+y0in.value, +y1in.value), b = Math.max(+y0in.value, +y1in.value);
    $("pyrl").textContent = a === YMIN && b === YMAX ? "at any time" : a === b ? `in ${a}` : `${a} to ${b}`;
    const tr = $("pyr").querySelector(".yrs"); tr.style.setProperty("--a", ((a - YMIN) / (YMAX - YMIN) * 100) + "%"); tr.style.setProperty("--b", ((b - YMIN) / (YMAX - YMIN) * 100) + "%");
    return a === YMIN && b === YMAX ? null : [a, b]; };
  function count(d, per) {
    if (!per && !jset) return d.ib;
    let n = 0;
    for (const c of d.ps) {
      const j = Math.floor(c / 10000), y = c % 10000;
      if (per && (y < per[0] || y > per[1])) continue;
      if (jset && !jset.has(j)) continue;
      n++;
    }
    return n;
  }

  function view() {
    const q = fold($("q").value.trim());
    // each search word must match the start of a word in the name or affiliation ("li" finds Li and Liu, not Ahlström)
    const res = q ? q.split(/\s+/).map(t => new RegExp("(^|[\\s\\-'(.,])" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))) : [];
    const per = getPer();
    const filtered = !!per || !!jset;
    $("ibh").textContent = filtered ? "IB papers in selection" : "IB papers";
    let v = [];
    for (const d of data) {
      if (res.length && !res.every(r => r.test(d.key))) continue;
      const c = count(d, per);
      if (!c) continue;
      v.push(Object.assign(d, { c }));
    }
    const k = sortK === "ib" ? "c" : sortK;
    v.sort((a, b) => (k === "n" ? byName(a, b) : a[k] - b[k]) * dir || byName(a, b));
    const pages = Math.max(1, Math.ceil(v.length / PER));
    page = Math.min(page, pages - 1);
    const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    $("rows").innerHTML = v.slice(page * PER, page * PER + PER).map(d =>
      `<tr><td><a href="/scholars/${d.id}/">${esc(d.n)}</a></td><td class="hide-sm">${esc(d.inst)}</td>` +
      `<td class="r num">${d.c}</td><td class="r num hide-sm">${Math.round(d.sh * 100)}%</td><td class="r num hide-sm">${d.f === d.l ? d.f : d.f + " to " + d.l}</td></tr>`).join("");
    $("count").textContent = `${v.length.toLocaleString("en")} scholars`;
    $("pg").textContent = `Page ${page + 1} of ${pages}`;
    $("prev").disabled = page === 0;
    $("next").disabled = page >= pages - 1;
    document.querySelectorAll("th button").forEach(b => {
      const on = b.dataset.k === sortK;
      b.classList.toggle("on", on);
      b.querySelector(".sa").textContent = on ? (dir > 0 ? "▲" : "▼") : "⇅";
      b.closest("th").setAttribute("aria-sort", on ? (dir > 0 ? "ascending" : "descending") : "none");
    });
  }
  $("q").addEventListener("input", () => {
    page = 0;
    // a name search lists matches alphabetically by family name, unless a column was chosen
    if (!userSorted) { if ($("q").value.trim()) { sortK = "n"; dir = 1; } else { sortK = "ib"; dir = -1; } }
    view();
  });
  for (const el of [y0in, y1in]) el.addEventListener("input", () => { page = 0; view(); });
  $("prev").onclick = () => { page--; view(); };
  $("next").onclick = () => { page++; view(); };
  document.querySelectorAll("th button").forEach(b => b.onclick = () => {
    const k = b.dataset.k;
    dir = sortK === k ? -dir : (k === "n" ? 1 : -1); sortK = k; page = 0; userSorted = true; view();
  });
  view();
})();
