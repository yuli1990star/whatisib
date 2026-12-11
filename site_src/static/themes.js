// Theme browser: every topic as a tile, sized by papers and grouped by area; colour by area or by change in share.
(() => {
  const el = document.getElementById("tmap"); if (!el) return;
  const DATA = JSON.parse(document.getElementById("tmdata").textContent);
  const tip = document.getElementById("tipbox") || Object.assign(document.body.appendChild(document.createElement("div")), { id: "tipbox", className: "tipbox" });
  let sizeBy = "n", colBy = "area";
  const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const pct = v => v == null ? "" : (v * 100).toFixed(1) + "%";
  const ext = d3.max(DATA.flatMap(a => a.topics.map(t => Math.abs(t.change || 0))));
  const div = d3.scaleLinear().domain([-ext, 0, ext]).range(["#2F6DB5", "#E9ECEA", "#D9731F"]).interpolate(d3.interpolateRgb).clamp(true);
  const ink = c => { const r = d3.rgb(c); return (0.299 * r.r + 0.587 * r.g + 0.114 * r.b) > 150 ? "#17212B" : "#fff"; };
  const fill = t => colBy === "area" ? t.colour : div(t.change || 0);

  function key() {
    const k = document.getElementById("tmkey");
    k.innerHTML = colBy === "area" ? "" :
      `<span class="ramp"><i style="background:linear-gradient(90deg,${div(-ext)},${div(0)},${div(ext)})"></i></span> share of IB papers fell ← → rose, 1995 to 2004 vs 2015 to 2024`;
  }
  function spark(t, w, h) {
    const v = t.sh, mx = d3.max(v) || 1, x = i => i * w / (v.length - 1), y = s => h - s / mx * h;
    return `<svg class="tsp" viewBox="0 -1 ${w} ${h + 2}" width="${w}" height="${h}" aria-hidden="true"><path d="${v.map((s, i) => (i ? "L" : "M") + x(i).toFixed(1) + "," + y(s).toFixed(1)).join("")}" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>`;
  }
  function draw() {
    const W = el.clientWidth, H = Math.max(560, Math.min(820, W * 0.62));
    el.style.height = H + "px"; el.innerHTML = "";
    const root = d3.hierarchy({ children: DATA.map(a => ({ name: a.area, slug: a.aslug, children: a.topics })) })
      .sum(d => d[sizeBy] || 0).sort((a, b) => b.value - a.value);
    d3.treemap().size([W, H]).paddingOuter(3).paddingTop(22).paddingInner(2).round(true).tile(d3.treemapSquarify.ratio(1.3))(root);
    for (const a of root.children) {
      const g = document.createElement("a"); g.className = "tm-area"; g.href = `/areas/${a.data.slug}/`;
      Object.assign(g.style, { left: a.x0 + "px", top: a.y0 + "px", width: a.x1 - a.x0 + "px", height: a.y1 - a.y0 + "px" });
      g.innerHTML = `<span>${esc(a.data.name)}</span>`; el.append(g);
    }
    for (const lf of root.leaves()) {
      const t = lf.data, w = lf.x1 - lf.x0, h = lf.y1 - lf.y0, c = fill(t);
      const a = document.createElement("a"); a.className = "tm-tile"; a.href = `/themes/${t.slug}/`;
      Object.assign(a.style, { left: lf.x0 + "px", top: lf.y0 + "px", width: w + "px", height: h + "px", background: c, color: ink(c) });
      a.setAttribute("aria-label", `${t.label}: ${t.n} papers`);
      // every tile shows the topic's trend; larger tiles also show its name and size
      const mid = w > 70 && h > 34, sw = Math.max(10, Math.min(110, w - 16));
      a.innerHTML = mid ? `<b>${esc(t.label)}</b><span class="n">${t[sizeBy].toLocaleString("en")} papers</span>${h > 64 ? spark(t, sw, Math.min(22, h - 52)) : ""}`
        : `<span class="sp-only">${spark(t, Math.max(10, w - 12), Math.max(8, Math.min(22, h - 12)))}</span>`;
      a.addEventListener("mousemove", e => {
        tip.innerHTML = `<b>${esc(t.label)}</b><br>${esc(lf.parent.data.name)}<br>${t.n.toLocaleString("en")} papers, ${t.recent.toLocaleString("en")} since 2015` +
          (t.early != null ? `<br>Share of IB papers: ${pct(t.early)} in 1995 to 2004, ${pct(t.late)} in 2015 to 2024` : "") + `<br>${spark(t, 160, 34)}`;
        tip.style.display = "block";
        tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px";
        tip.style.top = Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8) + "px";
      });
      a.addEventListener("mouseleave", () => tip.style.display = "none");
      el.append(a);
    }
    key();
  }
  document.querySelectorAll(".tmctl button").forEach(b => b.addEventListener("click", () => {
    if (b.dataset.size) sizeBy = b.dataset.size; if (b.dataset.col) colBy = b.dataset.col;
    b.parentElement.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b));
    draw();
  }));
  draw(); new ResizeObserver(() => draw()).observe(el);
})();
