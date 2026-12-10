// Field map: canvas scatter of every mapped paper. Pan, zoom, hover, click, filter by year and journal group.
(async () => {
  const box = document.getElementById("map");
  if (!box) return;
  const canvas = box.querySelector("canvas");
  let D;
  try { D = await (await fetch("/static/map/points.json")).json(); } catch { return; }
  box.querySelector(".pending")?.remove();
  const N = D.n, X = D.x, Y = D.y, YR = D.yr, J = D.j, T = D.t, P = D.p;
  const G = D.journals.map(j => j.group);               // journal index -> group
  const ctx = canvas.getContext("2d");
  const css = getComputedStyle(document.documentElement);
  const IB = css.getPropertyValue("--ib").trim(), ST = css.getPropertyValue("--strat").trim();

  // ---- controls
  const ctl = document.createElement("div");
  ctl.className = "mapctl";
  ctl.innerHTML = `
    <fieldset><legend>Color by</legend>
      <label><input type="radio" name="col" value="topic" checked> Theme</label>
      <label><input type="radio" name="col" value="pull"> JIBS or SMJ</label></fieldset>
    <fieldset><legend>Show papers from</legend>
      <label><input type="checkbox" value="ib" checked> IB journals</label>
      <label><input type="checkbox" value="other" checked> Other journals</label></fieldset>
    <div><div class="yr"><span>Up to</span><span id="yrv"></span></div>
      <input type="range" id="yr" min="${D.y0}" max="${D.y1}" value="${D.y1}" aria-label="Show papers published up to this year"></div>`;
  box.append(ctl);
  const tip = Object.assign(document.createElement("div"), { className: "tip" });
  const card = Object.assign(document.createElement("div"), { className: "card" });
  const zoom = Object.assign(document.createElement("div"), { className: "zoom", innerHTML: `<button aria-label="Zoom in">+</button><button aria-label="Zoom out">−</button>` });
  box.append(tip, card, zoom);

  let colourBy = "topic", maxYear = D.y1, groups = new Set(["ib", "other"]);
  const visible = i => YR[i] <= maxYear && groups.has(G[J[i]] === "ib_anchor" || G[J[i]] === "ib_corpus" ? "ib" : "other");

  // ---- colours: theme palette from data, pull = diverging IB..strategy
  const topicCol = D.topics.map(t => t.colour);
  const pullCol = [];
  const mix = (a, b, t) => { const h = s => [1, 3, 5].map(k => parseInt(s.slice(k, k + 2), 16)); const A = h(a), B = h(b), M = [204, 209, 205];
    const c = t < 0 ? A.map((v, k) => M[k] + (v - M[k]) * -t) : B.map((v, k) => M[k] + (v - M[k]) * t);
    return `rgb(${c.map(Math.round).join(",")})`; };
  for (let k = 0; k <= 20; k++) pullCol.push(mix(IB, ST, (k - 10) / 10));

  // ---- view transform: data coords 0..65535 -> screen
  let W, H, dpr, scale, tx, ty;
  function resize() {
    dpr = window.devicePixelRatio || 1; W = box.clientWidth; H = box.clientHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    if (scale === undefined) { scale = Math.min(W, H) / 65535 * 0.92; tx = (W - 65535 * scale) / 2; ty = (H - 65535 * scale) / 2; }
    draw();
  }
  const sx = i => X[i] * scale + tx, sy = i => Y[i] * scale + ty;

  let hot = -1, picked = -1, raf = 0;
  function draw() {
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(() => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      const r = Math.max(1.2, Math.min(4, scale * 400));
      const buckets = new Map();
      for (let i = 0; i < N; i++) {
        if (!visible(i)) continue;
        const c = colourBy === "topic" ? topicCol[T[i]] : pullCol[Math.round((P[i] + 100) / 10)];
        let b = buckets.get(c); if (!b) buckets.set(c, b = []);
        b.push(i);
      }
      ctx.globalAlpha = 0.75;
      for (const [c, idx] of buckets) {
        ctx.fillStyle = c;
        for (const i of idx) ctx.fillRect(sx(i) - r / 2, sy(i) - r / 2, r, r);
      }
      ctx.globalAlpha = 1;
      // labels: regions when zoomed out, topics when zoomed in
      const zoomed = scale > (Math.min(W, H) / 65535) * 2.2;
      const labs = zoomed ? D.topics : D.regions;
      ctx.font = zoomed ? "500 12px Sans, sans-serif" : "600 15px Serif, serif";
      ctx.textAlign = "center"; ctx.lineJoin = "round";
      const placed = [];
      const hit = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
      for (const l of labs) {
        const x = l.cx * scale + tx;
        let y = l.cy * scale + ty;
        if (x < -50 || y < -20 || x > W + 50 || y > H + 20) continue;
        const tw = ctx.measureText(l.label).width, lh = zoomed ? 16 : 24;
        let box = null;
        for (const dy of [0, lh, -lh, 2 * lh, -2 * lh]) {
          const b = { x0: x - tw / 2 - 3, x1: x + tw / 2 + 3, y0: y + dy - lh + 4, y1: y + dy + 4 };
          if (!placed.some(p => hit(p, b))) { box = b; y += dy; break; }
        }
        if (!box) continue;
        placed.push(box);
        ctx.lineWidth = 4; ctx.strokeStyle = "rgba(236,239,235,.9)"; ctx.strokeText(l.label, x, y);
        ctx.fillStyle = "#17212B"; ctx.fillText(l.label, x, y);
      }
      for (const [i, w] of [[hot, 1.5], [picked, 2.5]]) if (i >= 0) {
        ctx.beginPath(); ctx.arc(sx(i), sy(i), r + 3, 0, 7); ctx.lineWidth = w; ctx.strokeStyle = "#17212B"; ctx.stroke();
      }
    });
  }

  // ---- spatial grid for hit testing (built once in data space)
  const CELL = 1024, grid = new Map();
  for (let i = 0; i < N; i++) { const k = (X[i] >> 10) * 64 + (Y[i] >> 10); (grid.get(k) || grid.set(k, []).get(k)).push(i); }
  function nearest(mx, my) {
    const dx = (mx - tx) / scale, dy = (my - ty) / scale, rad = 8 / scale;
    let best = -1, bd = rad * rad;
    for (let gx = (dx - rad) >> 10; gx <= (dx + rad) >> 10; gx++)
      for (let gy = (dy - rad) >> 10; gy <= (dy + rad) >> 10; gy++)
        for (const i of grid.get(gx * 64 + gy) || []) {
          if (!visible(i)) continue;
          const d = (X[i] - dx) ** 2 + (Y[i] - dy) ** 2; if (d < bd) { bd = d; best = i; }
        }
    return best;
  }

  // ---- paper metadata, loaded in chunks on demand
  const meta = new Map();
  async function info(i) {
    const s = Math.floor(i / D.chunk);
    if (!meta.has(s)) meta.set(s, fetch(`/static/map/meta/${s}.json`).then(r => r.json()));
    return (await meta.get(s))[i - s * D.chunk];   // [title, authors, doi]
  }
  const esc = s => (s || "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const jname = i => D.journals[J[i]].abbr;

  // ---- interaction
  let drag = null;
  canvas.addEventListener("pointerdown", e => { drag = { x: e.clientX, y: e.clientY, tx, ty, moved: false }; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener("pointermove", async e => {
    const b = canvas.getBoundingClientRect(), mx = e.clientX - b.left, my = e.clientY - b.top;
    if (drag) {
      const ddx = e.clientX - drag.x, ddy = e.clientY - drag.y;
      if (Math.abs(ddx) + Math.abs(ddy) > 3) drag.moved = true;
      tx = drag.tx + ddx; ty = drag.ty + ddy; tip.style.display = "none"; draw(); return;
    }
    const i = nearest(mx, my);
    if (i !== hot) { hot = i; draw(); }
    if (i < 0) { tip.style.display = "none"; return; }
    const m = await info(i); if (hot !== i) return;
    tip.innerHTML = `<b>${esc(m[0])}</b>${jname(i)}, ${YR[i]}`;
    tip.style.display = "block";
    tip.style.left = Math.min(mx + 14, W - tip.offsetWidth - 8) + "px";
    tip.style.top = Math.min(my + 14, H - tip.offsetHeight - 8) + "px";
  });
  canvas.addEventListener("pointerup", async e => {
    const wasDrag = drag && drag.moved; drag = null;
    if (wasDrag) return;
    picked = hot; draw();
    if (picked < 0) { card.style.display = "none"; return; }
    const m = await info(picked);
    card.innerHTML = `<button aria-label="Close">×</button><h3>${esc(m[0])}</h3>
      <div>${esc(m[1])}</div><div class="meta">${D.journals[J[picked]].name}, ${YR[picked]}. ${esc(D.topics[T[picked]].label)}</div>
      ${m[2] ? `<p><a href="${esc(m[2])}" target="_blank" rel="noopener">Read at the publisher</a></p>` : ""}`;
    card.style.display = "block";
    card.querySelector("button").onclick = () => { card.style.display = "none"; picked = -1; draw(); };
  });
  canvas.addEventListener("pointerleave", () => { hot = -1; tip.style.display = "none"; draw(); });
  function zoomAt(f, mx = W / 2, my = H / 2) {
    const ns = Math.max(Math.min(W, H) / 65535 * 0.5, Math.min(scale * f, Math.min(W, H) / 65535 * 40));
    tx = mx - (mx - tx) * ns / scale; ty = my - (my - ty) * ns / scale; scale = ns; draw();
  }
  canvas.addEventListener("wheel", e => { e.preventDefault(); const b = canvas.getBoundingClientRect(); zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - b.left, e.clientY - b.top); }, { passive: false });
  const [zin, zout] = zoom.querySelectorAll("button");
  zin.onclick = () => zoomAt(1.6); zout.onclick = () => zoomAt(1 / 1.6);
  ctl.addEventListener("change", e => {
    if (e.target.name === "col") colourBy = e.target.value;
    else if (e.target.type === "checkbox") e.target.checked ? groups.add(e.target.value) : groups.delete(e.target.value);
    draw();
  });
  const yr = ctl.querySelector("#yr"), yrv = ctl.querySelector("#yrv");
  yr.addEventListener("input", () => { maxYear = +yr.value; yrv.textContent = maxYear; draw(); });
  yrv.textContent = maxYear;
  new ResizeObserver(resize).observe(box);
})();
