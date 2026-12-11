// Citation network between the 50 topics, at their places on the map.
(() => {
  const D = JSON.parse(document.getElementById("cdata").textContent);
  const T = D.topics, M = D.m, n = T.length, $ = id => document.getElementById(id);
  const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const tip = $("tipbox");
  const inn = T.map((_, j) => d3.sum(M, r => r[j])), out = M.map(r => d3.sum(r));
  let minv = +$("cmin").value, mode = "both", pinned = -1;
  $("cnkey").innerHTML = D.areas.map(([a, c]) => `<span><i style="background:${c}"></i>${esc(a)}</span>`).join("");
  const svg = d3.select("#cnet"), W = 1100, H = 700, pad = 60;
  svg.attr("viewBox", `0 0 ${W} ${H}`).attr("class", "chart cnet");
  // fit the topic positions to the box, stretched across up to 1.6 times so the network fills it
  const xe = d3.extent(T, t => t.x), ye = d3.extent(T, t => t.y);
  const sx = (W - 2 * pad) / (xe[1] - xe[0]), sy = (H - 2 * pad) / (ye[1] - ye[0]), s = Math.min(sx, sy);
  const kx = Math.min(sx, s * 2.2), ky = Math.min(sy, s * 2.2);
  const X0 = t => pad + (t.x - xe[0]) * kx + ((W - 2 * pad) - (xe[1] - xe[0]) * kx) / 2;
  const Y0 = t => pad + (t.y - ye[0]) * ky + ((H - 2 * pad) - (ye[1] - ye[0]) * ky) / 2;
  const r = d3.scaleSqrt().domain([0, d3.max(inn)]).range([5, 26]);
  // start at the map position, then push overlapping circles apart a little
  const nodes = T.map((t, i) => ({ i, x: X0(t), y: Y0(t), tx: X0(t), ty: Y0(t), r: r(inn[i]) }));
  const sim = d3.forceSimulation(nodes).force("x", d3.forceX(d => d.tx).strength(.25)).force("y", d3.forceY(d => d.ty).strength(.25))
    .force("c", d3.forceCollide(d => d.r + 5)).stop();
  for (let k = 0; k < 300; k++) sim.tick();
  nodes.forEach(d => { d.x = Math.max(d.r + 4, Math.min(W - d.r - 4, d.x)); d.y = Math.max(d.r + 4, Math.min(H - d.r - 20, d.y)); });
  const X = t => nodes[T.indexOf(t)].x, Y = t => nodes[T.indexOf(t)].y;
  svg.append("defs").html(`<marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="#5B6670"/></marker>`);
  const gL = svg.append("g"), gN = svg.append("g"), gT = svg.append("g");

  function links() {
    const ls = [];
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      if (mode === "both") { const v = M[i][j] + M[j][i]; if (v >= minv) ls.push({ a: i, b: j, v, ab: M[i][j], ba: M[j][i] }); }
      else { const v = M[i][j] - M[j][i]; if (Math.abs(v) >= minv) ls.push(v > 0 ? { a: i, b: j, v, net: true } : { a: j, b: i, v: -v, net: true }); }
    }
    return ls;
  }
  const w = d3.scaleSqrt().domain([10, 2000]).range([0.6, 9]).clamp(true);
  function draw() {
    const ls = links();
    $("cnstat").textContent = `${ls.length} links`;
    gL.selectAll("path").data(ls, l => l.a + "-" + l.b + mode).join("path")
      .attr("d", l => { const A = T[l.a], B = T[l.b], x1 = X(A), y1 = Y(A), x2 = X(B), y2 = Y(B);
        if (!l.net) return `M${x1},${y1}L${x2},${y2}`;
        const dx = x2 - x1, dy = y2 - y1, d = Math.hypot(dx, dy) || 1, rb = r(inn[l.b]) + 3; return `M${x1},${y1}L${x2 - dx / d * rb},${y2 - dy / d * rb}`; })
      .attr("stroke", l => T[l.a].colour).attr("stroke-width", l => w(l.v)).attr("stroke-opacity", .35).attr("fill", "none")
      .attr("marker-end", l => l.net ? "url(#arr)" : null)
      .on("mousemove", (e, l) => showTip(e, l.net ? `<b>${esc(T[l.a].label)}</b> cites <b>${esc(T[l.b].label)}</b> ${l.v.toLocaleString("en")} more times than the other way round`
        : `<b>${esc(T[l.a].label)}</b> and <b>${esc(T[l.b].label)}</b><br>${l.ab.toLocaleString("en")} citations one way, ${l.ba.toLocaleString("en")} the other`))
      .on("mouseleave", hideTip);
    focus(pinned);
  }
  const N = gN.selectAll("circle").data(T.slice().sort((a, b) => inn[T.indexOf(b)] - inn[T.indexOf(a)])).join("circle").attr("cx", X).attr("cy", Y).attr("r", (t, i) => r(inn[i]))
    .attr("fill", t => t.colour).attr("stroke", "#fff").attr("stroke-width", 1.5).style("cursor", "pointer")
    .on("mouseenter", (e, t) => { if (pinned < 0) focus(T.indexOf(t)); showTip(e, `<b>${esc(t.label)}</b><br>${t.area}<br>${t.n} papers; cited ${inn[T.indexOf(t)].toLocaleString("en")} times by other IB papers`); })
    .on("mousemove", (e, t) => showTip(e, `<b>${esc(t.label)}</b><br>${t.area}<br>${t.n} papers; cited ${inn[T.indexOf(t)].toLocaleString("en")} times by other IB papers`))
    .on("mouseleave", () => { hideTip(); if (pinned < 0) focus(-1); })
    .on("click", (e, t) => { e.stopPropagation(); const i = T.indexOf(t); pinned = pinned === i ? -1 : i; focus(pinned); });
  svg.on("click", () => { pinned = -1; focus(-1); });
  // labels, larger topics first, skipping any that would overlap a label already placed
  const order = d3.range(n).sort((a, b) => inn[b] - inn[a]), boxes = [];
  order.forEach(i => { const t = T[i], x = X(t), y = Y(t) + r(inn[i]) + 12, wd = t.label.length * 6.3;
    const bx = [x - wd / 2, y - 11, x + wd / 2, y + 3];
    if (boxes.some(b => bx[0] < b[2] && b[0] < bx[2] && bx[1] < b[3] && b[1] < bx[3])) return;
    boxes.push(bx);
    gT.append("text").attr("x", x).attr("y", y).attr("text-anchor", "middle").attr("data-i", i).style("font", "500 11.5px var(--sans)")
      .style("paint-order", "stroke").attr("stroke", "#fff").attr("stroke-width", 3).attr("fill", "#17212B").style("pointer-events", "none").text(t.label);
  });
  function focus(i) {
    gL.selectAll("path").attr("stroke-opacity", l => i < 0 ? .35 : (l.a === i || l.b === i) ? .8 : .04);
    N.attr("opacity", (t, k) => i < 0 || k === i || M[i][k] >= minv / 2 || M[k][i] >= minv / 2 ? 1 : .25);
    side(i);
  }
  function side(i) {
    const el = $("cnside");
    if (i < 0) { el.innerHTML = ""; return; }
    const top = (arr, f) => arr.map((v, k) => [k, v]).filter(([k]) => k !== i).sort((a, b) => b[1] - a[1]).slice(0, 6)
      .map(([k, v]) => `<li><i style="background:${T[k].colour}"></i><a href="/themes/${T[k].slug}/">${esc(T[k].label)}</a> <span class="meta">${v.toLocaleString("en")} (${(v / f * 100).toFixed(0)}%)</span></li>`).join("");
    el.innerHTML = `<h2><a href="/themes/${T[i].slug}/">${esc(T[i].label)}</a></h2><p class="meta">${T[i].area}. ${(M[i][i] / out[i] * 100).toFixed(0)}% of its citations stay within the topic.</p>` +
      `<div class="cncols"><div><h3>Cites most</h3><ol>${top(M[i], out[i])}</ol></div><div><h3>Cited most by</h3><ol>${top(M.map(rw => rw[i]), inn[i])}</ol></div></div>`;
  }
  $("cmin").addEventListener("input", e => { minv = +e.target.value; $("cminv").textContent = minv; draw(); });
  document.querySelectorAll(".cnctl button").forEach(b => b.addEventListener("click", () => { mode = b.dataset.d;
    document.querySelectorAll(".cnctl button").forEach(x => x.setAttribute("aria-pressed", x === b)); draw(); }));
  function showTip(e, html) { tip.innerHTML = html; tip.style.display = "block";
    tip.style.left = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8) + "px"; tip.style.top = (e.clientY + 14) + "px"; }
  function hideTip() { tip.style.display = "none"; }
  draw();
})();
