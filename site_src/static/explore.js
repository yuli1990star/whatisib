// Explore pages: topic lifecycles, journal comparison, citation flows. Uses WIBcharts from charts.js.
(() => {
  const C = window.WIBcharts;
  const read = id => { const el = document.getElementById(id); return el ? JSON.parse(el.textContent) : null; };

  // a row of toggle chips; keeps at most `max` selected, oldest dropped first
  function picker(el, items, initial, max, onChange) {
    let sel = initial.slice();
    el.innerHTML = items.map(([k, label]) => `<label data-k="${k}"><input type="checkbox" value="${k}"> ${label}</label>`).join("");
    const sync = () => el.querySelectorAll("label").forEach(l => { const on = sel.includes(l.dataset.k); l.classList.toggle("on", on); l.querySelector("input").checked = on; });
    el.addEventListener("change", e => { const k = e.target.value;
      sel = e.target.checked ? [...sel.filter(x => x !== k), k].slice(-max) : sel.filter(x => x !== k); sync(); onChange(sel); });
    sync(); onChange(sel);
  }

  // ---- topic lifecycles
  const lc = read("lcdata");
  if (lc) {
    const series = {}, names = {};
    Object.entries(lc.topics).forEach(([t, d]) => { series[t] = d.share; names[t] = d.label; });
    const chart = C.lines(document.getElementById("lc"), { x: lc.windows, series, names, fmt: "pct", window: true, labelAll: false, hl: lc.initial });
    const items = Object.entries(lc.topics).sort((a, b) => a[1].label.localeCompare(b[1].label)).map(([t, d]) => [t, d.label]);
    picker(document.getElementById("picker"), items, lc.initial, 3, sel => chart.update(sel));
  }

  // ---- journal comparison
  const jd = read("jdata");
  if (jd) {
    const series = {}, names = {};
    Object.entries(jd.journals).forEach(([j, d]) => { series[j] = d.sim_smj; names[j] = j; });
    const chart = C.lines(document.getElementById("jsim"), { x: jd.windows, series, names, fmt: "dec", window: true, hl: jd.initial });
    picker(document.getElementById("jpicker"), Object.keys(jd.journals).map(j => [j, j]), jd.initial, 3, sel => chart.update(sel));
  }

  // ---- citation flows: small multiples, one panel per destination
  const cd = read("cdata");
  if (cd) {
    const host = document.getElementById("cmult");
    const ymax = Math.max(...cd.cats.flatMap(c => cd.share[c].filter(v => v != null)));
    cd.cats.forEach(cat => {
      const fig = document.createElement("figure");
      fig.innerHTML = `<figcaption>${cat}</figcaption><svg role="img" aria-label="Share of references to ${cat}"></svg>`;
      host.append(fig);
      C.lines(fig.querySelector("svg"), { x: cd.windows, series: { [cat]: cd.share[cat] }, names: { [cat]: "" }, fmt: "pct", window: true, hl: [cat], compact: true, ymax });
    });
    C.lines(document.getElementById("csmj"), { x: cd.windows, series: { "SMJ citing IB journals": cd.smj_to_ib }, names: { "SMJ citing IB journals": "SMJ citing IB journals" }, fmt: "pct", window: true, hl: ["SMJ citing IB journals"] });
  }
})();
