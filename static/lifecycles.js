// Topic lifecycles: stage filter, comparison chart (journal filter, share or number), topic cards, sortable table.
(() => {
  const D = JSON.parse(document.getElementById("lcdata").textContent);
  const C = window.WIBcharts, U = window.WIBunits, $ = id => document.getElementById(id);
  const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const pct = v => (v * 100).toFixed(1) + "%";
  const T = D.topics, byId = Object.fromEntries(T.map(t => [t.id, t]));
  const STAGE = { rising: "Rising", peaked: "Peaked earlier", falling: "Falling", steady: "Steady" };
  const SCOL = { rising: "#3E8E5A", peaked: "#C98A1B", falling: "#C8483D", steady: "#7A8590" };
  let stage = "", sel = D.initial.slice(), unit = "share", jsel = Object.keys(D.byJ);

  // ---- chart: lines of the selected topics, each in its area colour
  const svg = $("lc"), head = svg.closest(".panel").querySelector(".head");
  const cfg = { kind: "lines", x: D.windows, names: {}, fmt: "pct", window: true, labelAll: true, byJ: D.byJ, jn: D.jn, jg: D.jg, share: true, units: ["share", "number"], wideLabels: true };
  T.forEach(t => { cfg.names[t.id] = t.label; });
  function draw() {
    svg.innerHTML = "";
    let c = U.unitCfg(Object.assign({}, cfg), unit);
    const all = U.aggregate(Object.assign({}, c, { byJ: D.byJ }), jsel);
    const series = {}; sel.forEach(k => { series[k] = all[k]; });
    const colours = {}; sel.forEach(k => { colours[k] = byId[k].colour; });
    C.lines(svg, Object.assign({}, c, { series, colours, hl: sel.slice(), smooth: 0, avg: false }));
  }
  U.unitToggle(head, cfg, u => { unit = u; draw(); });
  U.journalFilter(head, cfg, s => { jsel = s; draw(); });

  // ---- cards
  $("lckey").innerHTML = D.areas.map(([n, c]) => `<span><i style="background:${c}"></i>${esc(n)}</span>`).join("");
  function spark(t) {
    const w = 150, h = 36, v = t.share, mx = Math.max(...v) || 1, x = i => 3 + i * (w - 6) / (v.length - 1), y = s => h - 3 - s / mx * (h - 8);
    const pk = v.indexOf(Math.max(...v)), pts = v.map((s, i) => `${x(i).toFixed(1)},${y(s).toFixed(1)}`).join(" ");
    return `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" aria-hidden="true"><polygon points="3,${h - 3} ${pts} ${w - 3},${h - 3}" fill="${t.colour}" opacity=".16"/>` +
      `<polyline points="${pts}" fill="none" stroke="${t.colour}" stroke-width="2"/><circle cx="${x(pk)}" cy="${y(v[pk])}" r="3.2" fill="${t.colour}" stroke="#fff" stroke-width="1.2"/></svg>`;
  }
  function cards() {
    const vis = T.filter(t => !stage || t.stage === stage);
    $("lcgrid").innerHTML = vis.map(t => `<article class="lccard${sel.includes(t.id) ? " on" : ""}" style="--tc:${t.colour}" data-id="${t.id}" tabindex="0" role="button" aria-pressed="${sel.includes(t.id)}">
      <h3><a href="/themes/${t.slug}/">${esc(t.label)}</a></h3><span class="meta">${esc(t.area)}</span>
      ${spark(t)}<p class="meta"><span class="stg" style="--stc:${SCOL[t.stage]}">${STAGE[t.stage]}.</span> Highest share in ${t.peak} to ${t.peak + 4}. ${pct(t.early)} in 1995 to 2004, ${pct(t.late)} in 2015 to 2024.</p></article>`).join("");
  }
  const flip = id => { sel = sel.includes(id) ? sel.filter(x => x !== id) : sel.concat([id]).slice(-5); cards(); draw(); };
  $("lcgrid").addEventListener("click", e => { if (e.target.closest("a")) return; const c = e.target.closest(".lccard"); if (c) flip(c.dataset.id); });
  $("lcgrid").addEventListener("keydown", e => { const c = e.target.closest(".lccard"); if (c && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); flip(c.dataset.id); } });
  document.querySelectorAll(".stagebar button").forEach(b => b.addEventListener("click", () => {
    stage = b.dataset.st; document.querySelectorAll(".stagebar button").forEach(x => x.setAttribute("aria-pressed", x === b));
    const vis = T.filter(t => !stage || t.stage === stage);
    if (stage) { sel = vis.slice().sort((p, q) => Math.abs(q.change) - Math.abs(p.change)).slice(0, 3).map(t => t.id); }
    cards(); draw(); table();
  }));

  // ---- table, sortable
  let sk = "change", sd = -1;
  function table() {
    const rows = T.filter(t => !stage || t.stage === stage).slice()
      .sort((p, q) => (typeof p[sk] === "string" ? p[sk].localeCompare(q[sk]) : p[sk] - q[sk]) * sd);
    $("lctable").querySelector("tbody").innerHTML = rows.map(t => `<tr><td style="border-left:3px solid ${t.colour};padding-left:.6rem"><a href="/themes/${t.slug}/">${esc(t.label)}</a></td>` +
      `<td class="hide-sm">${esc(t.area)}</td><td class="r num">${pct(t.early)}</td><td class="r num">${pct(t.late)}</td>` +
      `<td class="r num">${t.change > 0 ? "+" : ""}${(t.change * 100).toFixed(1)} pts</td></tr>`).join("");
    document.querySelectorAll("#lctable th button").forEach(b => { const on = b.dataset.k === sk; b.classList.toggle("on", on);
      b.querySelector(".sa").textContent = on ? (sd > 0 ? "▲" : "▼") : "⇅"; });
  }
  document.querySelectorAll("#lctable th button").forEach(b => b.addEventListener("click", () => {
    const k = b.dataset.k; sd = sk === k ? -sd : (k === "label" || k === "area" ? 1 : -1); sk = k; table(); }));
  cards(); draw(); table();
})();
