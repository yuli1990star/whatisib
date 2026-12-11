(async () => {
  const D = await (await fetch("/static/insts.json")).json();
  const IB = new Set(D.ib), $ = id => document.getElementById(id);
  const fold = s => s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const keys = D.i.map(([n, c]) => fold(n + " " + c));
  const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const PER = 25, NA = D.a.length;
  { const tot = new Float64Array(D.i.length), cc = new Map(); for (const r of D.r) tot[r[0]] += r[4];
    D.i.forEach(([n, c], k) => cc.set(c, (cc.get(c) || 0) + tot[k]));
    if (window.WIBsuggest) WIBsuggest($("iq"), D.i.map(([n], k) => [n, Math.round(tot[k])]).concat([...cc].map(([c, v]) => [c, Math.round(v)]))); }
  let sortK = "n", dir = -1, page = 0;
  $("ikey").innerHTML = D.a.map(([n, c]) => `<span><i style="background:${c}"></i>${esc(n)}</span>`).join("") + `<span><i style="background:#C9CECB"></i>Not on the map</span>`;
  const tip = document.getElementById("tipbox");
  // scholars by institution, for the list that opens under a row
  const SB = new Map(); for (const r of D.s) { let a = SB.get(r[0]); if (!a) SB.set(r[0], a = []); a.push(r); }
  let open = -1, allOpen = false;
  // years: two handles on one track; journals: several at once (null means all)
  const Ys = D.r.map(r => r[2]), YMIN = Math.min(...Ys), YMAX = Math.max(...Ys);
  const y0in = $("iy0"), y1in = $("iy1");
  for (const el of [y0in, y1in]) { el.min = YMIN; el.max = YMAX; el.step = 1; }
  y0in.value = YMIN; y1in.value = YMAX;
  const yrs = () => [Math.min(+y0in.value, +y1in.value), Math.max(+y0in.value, +y1in.value)];
  const syncY = () => { const [a, b] = yrs(); $("iyrl").textContent = a === YMIN && b === YMAX ? "at any time" : a === b ? `in ${a}` : `${a} to ${b}`;
    const tr = $("iyr").querySelector(".yrs"); tr.style.setProperty("--a", ((a - YMIN) / (YMAX - YMIN) * 100) + "%"); tr.style.setProperty("--b", ((b - YMIN) / (YMAX - YMIN) * 100) + "%"); };
  const boxes = [...document.querySelectorAll("#ijr input[type=checkbox]")];
  let jset = null;
  const syncJ = () => { const on = boxes.filter(b => b.checked).map(b => +b.value);
    jset = on.length === boxes.length ? null : new Set(on);
    $("ijrl").textContent = !jset ? "all" : on.length === 0 ? "none" : on.length === 1 ? boxes.find(b => b.checked).parentElement.textContent.trim() : `${on.length} selected`; };
  const jok = j => !jset || jset.has(j);
  function leaders(i, y0, y1) {
    const c = new Map();
    for (const [, s, j, y] of SB.get(i) || []) {
      if (y < y0 || y > y1 || !jok(j)) continue;
      c.set(s, (c.get(s) || 0) + 1);
    }
    return [...c].sort((a, b) => b[1] - a[1] || D.sn[a[0]][1].localeCompare(D.sn[b[0]][1]));
  }

  function view() {
    const [y0, y1] = yrs();
    const q = fold($("iq").value.trim());
    const n = new Float64Array(D.i.length), mix = new Map();
    let tot = 0;
    for (const [i, j, y, a, wt] of D.r) {
      if (y < y0 || y > y1 || !jok(j)) continue;
      n[i] += wt; tot += wt;
      let mm = mix.get(i); if (!mm) { mm = new Float64Array(NA + 1); mix.set(i, mm); }
      mm[a < 0 ? NA : a] += wt;
    }
    let v = [];
    for (let i = 0; i < n.length; i++) if (n[i] > 0 && (!q || q.split(/\s+/).every(t => keys[i].includes(t)))) v.push(i);
    const nm = i => D.i[i][0];
    v.sort((a, b) => sortK === "name" ? nm(a).localeCompare(nm(b)) * dir : (n[a] - n[b]) * dir || nm(a).localeCompare(nm(b)));
    const pages = Math.max(1, Math.ceil(v.length / PER)); page = Math.min(page, pages - 1);
    $("irows").innerHTML = v.slice(page * PER, page * PER + PER).map(i => {
      const mm = mix.get(i), s = n[i];
      const bar = [...mm].map((x, a) => x > 0 ? `<i style="width:${(x / s * 100).toFixed(1)}%;background:${a < NA ? D.a[a][1] : "#C9CECB"}" data-a="${a}" data-v="${(x / s * 100).toFixed(0)}"></i>` : "").join("");
      const lead = open === i ? leaders(i, y0, y1) : null;
      const shown = lead && (allOpen ? lead : lead.slice(0, 10));
      const sub = lead ? `<tr class="isub"><td colspan="4"><span class="meta">Scholars with IB papers written here, most first${lead.length ? ":" : ": none in the directory"}</span> ` +
        shown.map(([s, n]) => `<a href="/scholars/${D.sn[s][0]}/">${esc(D.sn[s][1])}</a> <span class="meta">(${n})</span>`).join(", ") +
        (lead.length > 10 && !allOpen ? ` <button class="imore" type="button">Show all ${lead.length}</button>` : "") + `</td></tr>` : "";
      return `<tr class="irow${open === i ? " on" : ""}" data-i="${i}" tabindex="0" aria-expanded="${open === i}"><td><b>${esc(D.i[i][0])}</b><span class="meta">${esc(D.i[i][1])}</span><span class="ibtn" aria-hidden="true">${open === i ? "Hide scholars \u25B4" : "Scholars \u25BE"}</span></td><td class="r num">${s < 10 ? s.toFixed(1) : Math.round(s).toLocaleString("en")}</td>` +
        `<td class="r num">${(s / tot * 100).toFixed(s / tot < 0.001 ? 3 : 2)}%</td><td class="hide-sm"><span class="mixbar">${bar}</span></td></tr>` + sub;
    }).join("");
    $("icount").textContent = `${v.length.toLocaleString("en")} institutions`;
    $("ipg").textContent = `Page ${page + 1} of ${pages}`;
    $("iprev").disabled = page === 0; $("inext").disabled = page >= pages - 1;
    document.querySelectorAll("#itab th button").forEach(b => {
      const on = b.dataset.k === sortK || (sortK === "n" && b.dataset.k === "s");
      b.classList.toggle("on", on);
      b.querySelector(".sa").textContent = on ? (dir > 0 ? "▲" : "▼") : "⇅";
    });
  }
  for (const el of [y0in, y1in]) el.addEventListener("input", () => { syncY(); page = 0; view(); });
  boxes.forEach(b => b.addEventListener("change", () => { document.querySelectorAll("#ijr .jquick button").forEach(x => x.setAttribute("aria-pressed", "false")); syncJ(); page = 0; view(); }));
  document.querySelectorAll("#ijr .jquick button").forEach(bt => bt.addEventListener("click", () => {
    const q = bt.dataset.q; boxes.forEach(b => b.checked = q !== "none" && (q === "all" || (q === "ib") === IB.has(+b.value)));
    document.querySelectorAll("#ijr .jquick button").forEach(x => x.setAttribute("aria-pressed", x === bt)); syncJ(); page = 0; view(); }));
  syncY();
  $("iq").addEventListener("input", () => { page = 0; view(); });
  $("iprev").onclick = () => { page--; view(); }; $("inext").onclick = () => { page++; view(); };
  document.querySelectorAll("#itab th button").forEach(b => b.onclick = () => {
    const k = b.dataset.k === "s" ? "n" : b.dataset.k;
    dir = sortK === k ? -dir : (k === "name" ? 1 : -1); sortK = k; page = 0; view();
  });
  $("irows").addEventListener("mousemove", e => {
    const t = e.target.closest(".mixbar i"); if (!t || !tip) { if (tip) tip.style.display = "none"; return; }
    const a = +t.dataset.a;
    tip.innerHTML = `<b>${a < NA ? esc(D.a[a][0]) : "Not on the map"}</b><br>${t.dataset.v}% of this institution's IB papers`;
    tip.style.display = "block"; tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px"; tip.style.top = (e.clientY + 14) + "px";
  });
  $("irows").addEventListener("mouseleave", () => { if (tip) tip.style.display = "none"; });
  const toggle = e => {
    if (e.target.closest(".imore")) { allOpen = true; view(); return; }
    const tr = e.target.closest("tr.irow"); if (!tr || e.target.closest("a")) return; const i = +tr.dataset.i; open = open === i ? -1 : i; allOpen = false; view(); };
  $("irows").addEventListener("click", toggle);
  $("irows").addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); toggle(e); } });
  view();
})();
