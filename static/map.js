// Semantic map: canvas scatter of every mapped IB paper. Pan, zoom, hover, click.
// On the full map page (#mapbar present): filters, search, colour modes, year slider.
(async () => {
  const box = document.getElementById("map");
  if (!box) return;
  const canvas = box.querySelector("canvas");
  let D;
  try { D = await (await fetch("/static/map/points.json")).json(); } catch { return; }
  box.querySelector(".pending")?.remove();
  let GR = null; fetch("/static/map/groups.json").then(r => r.json()).then(j => { GR = j; });
  // citations among mapped papers: CSR offsets (o) and targets (e); in-degree and citing lists derived here
  let CT = null, IND = null, INO = null, INE = null, citeOn = true;
  fetch("/static/map/cites.json").then(r => r.json()).then(c => {
    const n = D.n + (D.ne || 0); IND = new Int32Array(n);
    for (const t of c.e) IND[t]++;
    INO = new Int32Array(n + 1); for (let i = 0; i < n; i++) INO[i + 1] = INO[i] + IND[i];
    INE = new Int32Array(c.e.length); const fill = INO.slice(0, n);
    for (let s = 0; s < D.n; s++) for (let k = c.o[s]; k < c.o[s + 1]; k++) INE[fill[c.e[k]]++] = s;
    placeRefs(c); buildGrid(); CT = c; draw();
  }).catch(() => {});
  const refsOf = i => CT && i < D.n ? CT.e.slice(CT.o[i], CT.o[i + 1]) : [];
  const nRefs = i => CT && i < D.n ? CT.o[i + 1] - CT.o[i] : 0;
  const citersOf = i => INE ? INE.slice(INO[i], INO[i + 1]) : [];
  const regionOf = D.topics.map(t => t.region);
  const N = D.n, YR = D.yr, J = D.j, T = D.t, P = D.p, F = D.f || [];
  const NE = D.ne || 0, NT = N + NE;   // reference nodes (books, other outlets) follow the IB papers
  // pull the areas apart (each paper moves away from the centre along the line to its area's centre), then rescale to the data range
  const X = new Float64Array(NT), Y = new Float64Array(NT);
  {
    const ac = {}, g0 = [0, 0], SP = 0.8;
    for (let i = 0; i < N; i++) { const r = regionOf[T[i]]; (ac[r] = ac[r] || [0, 0, 0]); ac[r][0] += D.x[i]; ac[r][1] += D.y[i]; ac[r][2]++; g0[0] += D.x[i]; g0[1] += D.y[i]; }
    g0[0] /= N; g0[1] /= N;
    for (let i = 0; i < N; i++) { const a = ac[regionOf[T[i]]]; X[i] = D.x[i] + SP * (a[0] / a[2] - g0[0]); Y[i] = D.y[i] + SP * (a[1] / a[2] - g0[1]); }
    for (let i = N; i < NT; i++) { X[i] = D.x[i]; Y[i] = D.y[i]; }
    let lo = Infinity, hi = -Infinity; for (let i = 0; i < N; i++) { lo = Math.min(lo, X[i], Y[i]); hi = Math.max(hi, X[i], Y[i]); }
    const k = 65000 / (hi - lo); for (let i = 0; i < NT; i++) { X[i] = Math.max(0, Math.min(65535, (X[i] - lo) * k + 200)); Y[i] = Math.max(0, Math.min(65535, (Y[i] - lo) * k + 200)); }
    // labels at the median of their papers, so a few strays do not pull them off the cluster
    const med = a => { a.sort((p, q) => p - q); return a[a.length >> 1]; };
    const lab = (arr, key, id) => arr.forEach((l, k2) => { const xs = [], ys = []; const want = id(l, k2);
      for (let i = 0; i < N; i++) if (key(i) === want) { xs.push(X[i]); ys.push(Y[i]); } if (xs.length) { l.cx = med(xs); l.cy = med(ys); } });
    lab(D.topics, i => T[i], (l, k2) => k2); lab(D.regions, i => regionOf[T[i]], l => l.k);
  }
  // reference nodes sit where the papers that cite them sit (once the citations have loaded)
  const placeRefs = c => { const sx_ = new Float64Array(NT), sy_ = new Float64Array(NT), sn = new Int32Array(NT);
    for (let s2 = 0; s2 < N; s2++) for (let k = c.o[s2]; k < c.o[s2 + 1]; k++) { const t = c.e[k]; if (t >= N) { sx_[t] += X[s2]; sy_[t] += Y[s2]; sn[t]++; } }
    for (let t = N; t < NT; t++) if (sn[t]) { X[t] = sx_[t] / sn[t]; Y[t] = sy_[t] / sn[t]; } };
  const G = D.journals.map(j => j.group);
  const ctx = canvas.getContext("2d");
  const bar = document.getElementById("mapbar");
  const tip = Object.assign(document.createElement("div"), { className: "tip" });
  const card = Object.assign(document.createElement("div"), { className: "card" });
  const zoom = Object.assign(document.createElement("div"), { className: "zoom", innerHTML: `<button aria-label="Zoom in">+</button><button aria-label="Zoom out">−</button>` });
  box.append(tip, card, zoom);
  const mlist = bar ? Object.assign(document.createElement("div"), { className: "mcited" }) : null;
  if (mlist) box.append(mlist);

  // ---- state
  let colourBy = "topic", maxYear = D.y1, minYear = D.y0, flagMask = 0, query = null, matches = null;
  let jsel = null;      // null: every journal; otherwise the set of journal indices to show
  const isIBj = k => G[k] === "ib_anchor" || G[k] === "ib_corpus";
  const visible = i => i >= N ? (citeOn && !flagMask && !matches && !jsel && YR[i] <= maxYear) : YR[i] <= maxYear && YR[i] >= minYear && (!jsel || jsel.has(J[i])) && (!flagMask || (F[i] & flagMask)) && (!matches || matches.has(i));

  // ---- controls
  if (bar) {
    bar.innerHTML = `
      <input type="search" id="mq" placeholder="Search titles, abstracts, authors or institutions" aria-label="Search titles, abstracts, authors or institutions">
      <fieldset><legend>Show</legend>
        <label class="chip"><input type="checkbox" data-flag="1"> High impact</label>
        <label class="chip"><input type="checkbox" data-flag="8"> Rising topics</label>
        <label class="chip"><input type="checkbox" data-flag="4"> Recent (2020+)</label></fieldset>
      <details class="jfilter" id="mjr"><summary>Journals: <b id="mjrl">all</b></summary>
        <div class="jpanel"><div class="jquick"><button type="button" data-q="all" aria-pressed="true">All</button><button type="button" data-q="ib">IB journals</button><button type="button" data-q="other">Other journals</button><button type="button" data-q="none">Clear all</button></div>
        ${D.journals.map((j, k) => [j, k]).sort((a, b) => a[0].name.localeCompare(b[0].name)).map(([j, k]) => `<label><input type="checkbox" class="mjb" value="${k}" checked> ${j.name}</label>`).join("")}</div></details>
      <fieldset><legend>Citations</legend>
        <label class="chip"><input type="checkbox" id="cites" checked> Size by citations, links on hover</label></fieldset>
      <span class="count-pill" id="mcount"></span>`;
  } else {
    const ctl = document.createElement("div");
    ctl.className = "mapctl";
    ctl.innerHTML = `<div><div class="yr"><span>Up to</span><span id="yrv">${D.y1}</span></div>
      <input type="range" id="yr" min="${D.y0}" max="${D.y1}" value="${D.y1}" aria-label="Show papers published up to this year"></div>`;
    box.append(ctl);
  }

  // ---- colours
  const topicCol = D.topics.map(t => t.colour);
  const css = getComputedStyle(document.documentElement);
  const IB = "#1F4E79", ST = "#B7701B";
  const hex = s => [1, 3, 5].map(k => parseInt(s.slice(k, k + 2), 16));
  const mix = (a, b, t) => { const A = hex(a), B = hex(b), M = [204, 209, 205];
    const c = t < 0 ? A.map((v, k) => M[k] + (v - M[k]) * -t) : B.map((v, k) => M[k] + (v - M[k]) * t);
    return `rgb(${c.map(Math.round).join(",")})`; };
  const pullCol = []; for (let k = 0; k <= 20; k++) pullCol.push(mix(IB, ST, (k - 10) / 10));
  const yearCol = []; for (let k = 0; k <= 20; k++) { const t = k / 20; yearCol.push(`rgb(${Math.round(214 - 190 * t)},${Math.round(226 - 150 * t)},${Math.round(236 - 115 * t)})`); }
  const colour = i => colourBy === "topic" ? topicCol[T[i]] : colourBy === "pull" ? pullCol[Math.round((P[i] + 100) / 10)]
    : yearCol[Math.round((YR[i] - D.y0) / (D.y1 - D.y0) * 20)];

  // ---- view
  // the map is stretched across (up to 1.7 times) so it fills a wide window
  let W, H, dpr, scale, tx, ty, AX = 1, FIT = 1;
  const q_ = (A, p) => { const s2 = Float64Array.from(A.subarray(0, N)).sort(); return s2[Math.floor(p * (s2.length - 1))]; };
  const bx0 = q_(X, 0.0005), bx1 = q_(X, 0.9995), by0 = q_(Y, 0.0005), by1 = q_(Y, 0.9995);
  function fit() {
    AX = Math.max(1, Math.min(1.7, (W / H) * (by1 - by0) / (bx1 - bx0)));
    scale = Math.min(W / ((bx1 - bx0) * AX), H / (by1 - by0)) * 0.94; FIT = scale;
    tx = W / 2 - (bx0 + bx1) / 2 * scale * AX; ty = H / 2 - (by0 + by1) / 2 * scale;
  }
  function resize() { dpr = devicePixelRatio || 1; W = box.clientWidth; H = box.clientHeight; canvas.width = W * dpr; canvas.height = H * dpr; if (scale === undefined) fit(); draw(); }
  const sx = i => X[i] * scale * AX + tx, sy = i => Y[i] * scale + ty;
  let hot = -1, picked = -1, raf = 0, hotG = null, pickG = null;
  const base = () => FIT;
  const paperMode = () => scale > base() * 4;
  const level = () => scale > base() * 2.2 ? "topic" : "region";
  const groupOf = i => level() === "topic" ? "t" + T[i] : "r" + regionOf[T[i]];
  function draw() {
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(() => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
      const r = Math.max(1.6, Math.min(5, scale * 420));
      const ghost = [], buckets = new Map(); let n = 0;
      for (let i = 0; i < N; i++) {
        if (!visible(i)) { ghost.push(i); continue; }
        n++; const c = colour(i); let b = buckets.get(c); if (!b) buckets.set(c, b = []); b.push(i);
      }
      if (ghost.length < N) { ctx.fillStyle = "rgba(160,168,164,.18)"; for (const i of ghost) ctx.fillRect(sx(i) - r / 2, sy(i) - r / 2, r, r); }
      const fg = !paperMode() ? (hotG || pickG) : null;
      const sized = citeOn && IND, pm = paperMode();
      const rad = i => sized ? r * (1 + Math.min(pm ? 4 : 2.2, Math.sqrt(IND[i]) / (pm ? 4 : 6))) : r;
      const focus = pm ? (picked >= 0 ? picked : hot) : -1;
      const linked = new Set();
      if (focus >= 0 && citeOn && CT) {
        const fx = sx(focus), fy = sy(focus);
        ctx.lineWidth = 1;
        for (const [list, col] of [[refsOf(focus), "rgba(78,121,167,.45)"], [citersOf(focus), "rgba(242,142,43,.5)"]]) {
          ctx.strokeStyle = col; ctx.beginPath();
          for (const j of list) { if (!visible(j)) continue; linked.add(j); ctx.moveTo(fx, fy); ctx.lineTo(sx(j), sy(j)); }
          ctx.stroke();
        }
      }
      for (const [c, idx] of buckets) { ctx.fillStyle = c;
        for (const i of idx) {
          ctx.globalAlpha = fg && groupOf(i) !== fg ? 0.12 : focus >= 0 && citeOn && CT ? (i === focus || linked.has(i) ? 0.95 : 0.18) : 0.85;
          const rr = rad(i);
          if (pm && sized) { ctx.beginPath(); ctx.arc(sx(i), sy(i), rr / 2, 0, 7); ctx.fill(); }
          else ctx.fillRect(sx(i) - rr / 2, sy(i) - rr / 2, rr, rr);
        } }
      ctx.globalAlpha = 1;
      // reference nodes: hollow circles
      ctx.lineWidth = 1.2; ctx.strokeStyle = "#17212B"; ctx.fillStyle = "rgba(255,255,255,.85)";
      if (pm) for (let i = N; i < NT; i++) { if (!visible(i)) continue;
        ctx.globalAlpha = fg ? 0.15 : focus >= 0 && CT ? (i === focus || linked.has(i) ? 0.95 : 0.15) : 0.75;
        ctx.beginPath(); ctx.arc(sx(i), sy(i), rad(i) / 2, 0, 7); ctx.fill(); ctx.stroke(); }
      ctx.globalAlpha = 1;
      // most cited papers in the current view: list in the corner, labels on the map when zoomed in to papers
      if (mlist && sized) {
        const inView = [];
        for (let i = 0; i < NT; i++) { if (!visible(i)) continue; const x = sx(i), y = sy(i); if (x >= 0 && y >= 0 && x <= W && y <= H) inView.push(i); }
        inView.sort((a, b) => IND[b] - IND[a]);
        const top = inView.slice(0, 8);
        mlist.innerHTML = `<h4>Most cited in this view</h4><p class="meta">Citations from other papers on the map</p><ol>${top.map(i => `<li><button data-i="${i}">${esc(CT.lb[i])}</button> <span class="meta">${IND[i].toLocaleString("en")}</span></li>`).join("")}</ol>`;
        if (pm) {
          ctx.font = "600 11px Sans, sans-serif"; ctx.textAlign = "left"; ctx.lineJoin = "round";
          for (const i of inView.slice(0, 12)) { const x = sx(i) + rad(i) / 2 + 3, y = sy(i) + 4;
            ctx.lineWidth = 3; ctx.strokeStyle = "rgba(246,247,244,.9)"; ctx.strokeText(CT.lb[i], x, y); ctx.fillStyle = "#17212B"; ctx.fillText(CT.lb[i], x, y); }
        }
      }
      const cnt = document.getElementById("mcount"); if (cnt) cnt.textContent = `${n.toLocaleString("en")} papers shown`;
      // labels: areas when zoomed out, topics when zoomed in
      const zoomed = scale > FIT * 2.2;
      const labs = zoomed ? D.topics : D.regions;
      ctx.font = zoomed ? "500 12px Sans, sans-serif" : "600 15px Serif, serif";
      ctx.textAlign = "center"; ctx.lineJoin = "round";
      const placed = [], hit = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
      for (const l of labs) {
        let x = l.cx * scale * AX + tx; let y = l.cy * scale + ty;
        if (x < -50 || y < -20 || x > W + 50 || y > H + 20) continue;
        const tw = ctx.measureText(l.label).width, lh = zoomed ? 16 : 24; let box_ = null;
        x = Math.max(tw / 2 + 6, Math.min(W - tw / 2 - 6, x));      // keep labels of clusters at the edge inside the map
        for (const dy of [0, lh, -lh, 2 * lh, -2 * lh]) {
          const b = { x0: x - tw / 2 - 3, x1: x + tw / 2 + 3, y0: y + dy - lh + 4, y1: y + dy + 4 };
          if (!placed.some(p => hit(p, b))) { box_ = b; y += dy; break; }
        }
        if (!box_) continue; placed.push(box_);
        ctx.lineWidth = 4; ctx.strokeStyle = "rgba(236,239,235,.92)"; ctx.strokeText(l.label, x, y);
        ctx.fillStyle = "#17212B"; ctx.fillText(l.label, x, y);
      }
      if (paperMode()) for (const [i, lw] of [[hot, 1.5], [picked, 2.5]]) if (i >= 0) { ctx.beginPath(); ctx.arc(sx(i), sy(i), rad(i) / 2 + 3, 0, 7); ctx.lineWidth = lw; ctx.strokeStyle = "#17212B"; ctx.stroke(); }
    });
  }

  // ---- hit testing grid
  const grid = new Map();
  function buildGrid() { grid.clear(); for (let i = 0; i < NT; i++) { const k = (X[i] >> 10) * 64 + (Y[i] >> 10); (grid.get(k) || grid.set(k, []).get(k)).push(i); } }
  buildGrid();
  function nearest(mx, my, px = 9, ibOnly = !paperMode()) {   // reference nodes are drawn and picked only when zoomed in
    const dx = (mx - tx) / (scale * AX), dy = (my - ty) / scale, rad = px / scale, radx = rad / AX; let best = -1, bd = rad * rad;
    for (let gx = (dx - radx) >> 10; gx <= (dx + radx) >> 10; gx++) for (let gy = (dy - rad) >> 10; gy <= (dy + rad) >> 10; gy++)
      for (const i of grid.get(gx * 64 + gy) || []) { if (!visible(i) || (ibOnly && i >= N)) continue; const d = ((X[i] - dx) * AX) ** 2 + (Y[i] - dy) ** 2; if (d < bd) { bd = d; best = i; } }
    return best;
  }

  // ---- metadata chunks
  const meta = new Map();
  const chunk = s => { if (!meta.has(s)) meta.set(s, fetch(`/static/map/meta/${s}.json`).then(r => r.json())); return meta.get(s); };
  async function info(i) {
    if (i >= N) { const x = CT.xm[i - N]; return [x[0], x[1], x[3], null, false, x[2], x[4]]; }
    const s = Math.floor(i / D.chunk); return (await chunk(s))[i - s * D.chunk]; }
  const srcOf = (i, m) => i >= N ? `${esc(m[5] || m[6])}, ${YR[i]}` : `${D.journals[J[i]].abbr}, ${YR[i]}`;
  const esc = s => (s || "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ---- pointer
  let drag = null; const ptrs = new Map(); let pinch = null;
  canvas.addEventListener("pointerdown", e => { ptrs.set(e.pointerId, [e.clientX, e.clientY]); canvas.setPointerCapture(e.pointerId);
    if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]) }; drag = null; }
    else drag = { x: e.clientX, y: e.clientY, tx, ty, moved: false }; });
  canvas.addEventListener("pointermove", async e => {
    const bb = canvas.getBoundingClientRect(), mx = e.clientX - bb.left, my = e.clientY - bb.top;
    if (ptrs.has(e.pointerId)) ptrs.set(e.pointerId, [e.clientX, e.clientY]);
    if (pinch && ptrs.size === 2) { const [a, b] = [...ptrs.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      zoomAt(d / pinch.d, (a[0] + b[0]) / 2 - bb.left, (a[1] + b[1]) / 2 - bb.top); pinch.d = d; return; }
    if (drag) { const ddx = e.clientX - drag.x, ddy = e.clientY - drag.y; if (Math.abs(ddx) + Math.abs(ddy) > 3) drag.moved = true;
      if (drag.moved) { tx = drag.tx + ddx; ty = drag.ty + ddy; tip.style.display = "none"; draw(); return; } }
    const i = nearest(mx, my, paperMode() ? 9 : 18);
    if (!paperMode()) {
      const gk = i >= 0 ? groupOf(i) : null;
      if (gk !== hotG) { hotG = gk; draw(); }
      if (!gk || !GR) { tip.style.display = "none"; canvas.style.cursor = ""; return; }
      const gd = gk[0] === "t" ? GR.topics[+gk.slice(1)] : GR.regions[+gk.slice(1)];
      canvas.style.cursor = "pointer";
      tip.innerHTML = `<b>${esc(gd.label)}</b>${gd.n.toLocaleString("en")} papers. Click for details; zoom in to see single papers.`;
      tip.style.display = "block";
      tip.style.left = Math.min(mx + 14, W - tip.offsetWidth - 8) + "px"; tip.style.top = Math.min(my + 14, H - tip.offsetHeight - 8) + "px";
      return;
    }
    canvas.style.cursor = "";
    if (i !== hot) { hot = i; draw(); }
    if (i < 0 || i === picked) { tip.style.display = "none"; return; }
    const m = await info(i); if (hot !== i) return;
    tip.innerHTML = `<b>${esc(m[0])}</b>${srcOf(i, m)}` + (i >= N ? `<br>${esc(m[6])}, not on the map itself` : "") + (IND ? `<br>Cited by ${IND[i].toLocaleString("en")} papers on the map; cites ${nRefs(i)}. <span style="color:#F9B26B">Orange</span> lines lead to citing papers, <span style="color:#9BB8D8">blue</span> to cited ones.` : ""); tip.style.display = "block";
    tip.style.left = Math.min(mx + 14, W - tip.offsetWidth - 8) + "px"; tip.style.top = Math.min(my + 14, H - tip.offsetHeight - 8) + "px";
  });
  canvas.addEventListener("pointerup", async e => {
    ptrs.delete(e.pointerId); if (ptrs.size < 2) pinch = null;
    const wasDrag = drag && drag.moved; drag = null; if (wasDrag) return;
    const bb = canvas.getBoundingClientRect();
    if (!paperMode()) {
      const i = nearest(e.clientX - bb.left, e.clientY - bb.top, 18);
      if (i < 0 || !GR) { pickG = null; panel.style.display = "none"; draw(); return; }
      pickG = groupOf(i); openPanel(pickG); draw(); return;
    }
    hot = nearest(e.clientX - bb.left, e.clientY - bb.top, 9);
    picked = hot; draw(); if (picked < 0) { card.style.display = "none"; return; }
    const m = await info(picked), t = picked < N ? D.topics[T[picked]] : null;
    const authors = m[3] ? m[3].map(([n, id]) => id ? `<a href="/scholars/${id}/">${esc(n)}</a>` : esc(n)).join(", ") + (m[4] ? " et al." : "") : esc(m[1]);
    card.innerHTML = `<button aria-label="Close">\u00d7</button><h3>${esc(m[0])}</h3><div>${authors}</div>
      <div class="meta">${t ? `${D.journals[J[picked]].name}, ${YR[picked]}. Topic: <a href="/themes/${t.slug}/">${esc(t.label)}</a>` : `${esc(m[5] || "")} ${YR[picked]}. A ${esc(m[6])} cited by at least 20 IB papers, placed where the papers that cite it sit.`}</div>
      ${IND ? `<div class="meta">Cited by ${IND[picked].toLocaleString("en")} papers on the map${picked < N ? `; cites ${nRefs(picked)} of them` : ""}.</div>` : ""}
      ${m[2] ? `<p style="margin:.5rem 0 0"><a href="${esc(m[2])}" target="_blank" rel="noopener">Read at the publisher</a></p>` : ""}`;
    card.style.display = "block"; card.querySelector("button").onclick = () => { card.style.display = "none"; picked = -1; draw(); };
  });
  canvas.addEventListener("pointerleave", () => { hot = -1; hotG = null; tip.style.display = "none"; draw(); });

  // ---- group panel
  const panel = Object.assign(document.createElement("aside"), { className: "gpanel" });
  box.append(panel);
  function spark(vals) {
    const w = 300, h = 64, ok = vals.map((v, i) => [i, v]).filter(d => d[1] != null), top = Math.max(...ok.map(d => d[1])) || 1;
    const X = i => 6 + i * (w - 12) / (vals.length - 1), Y = v => h - 16 - v / top * (h - 26);
    const pts = ok.map(([i, v]) => `${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join(" ");
    const lab = (i, a) => `<text x="${X(i)}" y="${h - 2}" font-size="10" text-anchor="${a}" fill="#5B6670">${GR.windows[i]}</text>`;
    const last = ok[ok.length - 1];
    return `<svg viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="Share of IB papers by five-year window"><polyline points="${pts}" fill="none" stroke="#257de0" stroke-width="2"/>` +
      `<circle cx="${X(last[0])}" cy="${Y(last[1])}" r="3" fill="#257de0"/><text x="${X(last[0]) - 4}" y="${Y(last[1]) - 6}" font-size="11" text-anchor="end" fill="#17212B">${(last[1] * 100).toFixed(1)}%</text>` +
      lab(ok[0][0], "start") + lab(last[0], "end") + `</svg>`;
  }
  function openPanel(gk) {
    const isT = gk[0] === "t", gd = isT ? GR.topics[+gk.slice(1)] : GR.regions[+gk.slice(1)];
    const li = a => a.map(x => `<li>${x}</li>`).join("");
    panel.innerHTML = `<button class="x" aria-label="Close">\u00d7</button>
      <p class="meta">${isT ? "Topic" : "Area"}</p><h3>${esc(gd.label)}</h3>
      <p class="meta">${gd.n.toLocaleString("en")} papers on the map${isT ? `. <a href="/themes/${gd.slug}/">Open the theme page</a>` : ""}</p>
      <h4>Share of IB papers over time</h4>${spark(gd.trend)}
      ${!isT ? `<h4>Topics</h4><ul class="plain">${li(gd.topics.map(t => `<a href="/themes/${t[1]}/">${esc(t[0])}</a> <span class="meta">${t[2]}</span>`))}</ul>` : ""}
      <h4>Most cited papers</h4><ul class="plain">${li(gd.papers.map(p => `${p[4] ? `<a href="${esc(p[4])}" target="_blank" rel="noopener">${esc(p[0])}</a>` : esc(p[0])}<br><span class="meta">${esc(p[1])}. ${esc(p[2])}, ${p[3]}. Cited ${p[5].toLocaleString("en")} times.</span>`))}</ul>
      <h4>Most active scholars</h4><ul class="plain">${li(gd.authors.map(a => `${a[1] ? `<a href="/scholars/${a[1]}/">${esc(a[0])}</a>` : esc(a[0])} <span class="meta">${a[2]} papers</span>`))}</ul>
      <h4>Main journals</h4><p class="meta">${gd.journals.map(j => `${j[0]} (${j[1]})`).join(", ")}</p>
      ${gd.theories.length ? `<h4>Theories named most</h4><p class="meta">${gd.theories.map(t => `${esc(t[0])} (${(t[1] * 100).toFixed(0)}%)`).join(", ")}</p>` : ""}`;
    panel.style.display = "block";
    panel.querySelector(".x").onclick = () => { panel.style.display = "none"; pickG = null; draw(); };
  }
  function zoomAt(f, mx = W / 2, my = H / 2) { const base = FIT;
    const ns = Math.max(base * 0.5, Math.min(scale * f, base * 40)); tx = mx - (mx - tx) * ns / scale; ty = my - (my - ty) * ns / scale; scale = ns; draw(); }
  canvas.addEventListener("wheel", e => { e.preventDefault(); const bb = canvas.getBoundingClientRect(); zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - bb.left, e.clientY - bb.top); }, { passive: false });
  const [zin, zout] = zoom.querySelectorAll("button"); zin.onclick = () => zoomAt(1.6); zout.onclick = () => zoomAt(1 / 1.6);

  // ---- control events
  const root = bar || box;
  // journals: several at once
  function syncMJ() {
    const bx = [...root.querySelectorAll(".mjb")], on = bx.filter(x => x.checked).map(x => +x.value);
    jsel = on.length === bx.length ? null : new Set(on);
    const l = root.querySelector("#mjrl"); if (l) l.textContent = !jsel ? "all" : on.length === 0 ? "none" : on.length === 1 ? D.journals[on[0]].name : `${on.length} selected`;
  }
  root.querySelectorAll("#mjr .jquick button").forEach(bt => bt.addEventListener("click", () => {
    const q = bt.dataset.q;
    root.querySelectorAll(".mjb").forEach(x => x.checked = q !== "none" && (q === "all" || (q === "ib") === isIBj(+x.value)));
    root.querySelectorAll("#mjr .jquick button").forEach(x => x.setAttribute("aria-pressed", x === bt)); syncMJ(); draw(); }));
  root.addEventListener("change", e => {
    const t = e.target;
    if (t.name === "col") colourBy = t.value;
    if (t.dataset.flag) flagMask = [...root.querySelectorAll("[data-flag]:checked")].reduce((a, c) => a | +c.dataset.flag, 0);
    if (t.classList && t.classList.contains("mjb")) { root.querySelectorAll("#mjr .jquick button").forEach(x => x.setAttribute("aria-pressed", "false")); syncMJ(); }
    if (t.id === "cites") { citeOn = t.checked; if (mlist) mlist.style.display = citeOn ? "" : "none"; }
    draw();
  });
  const yr = root.querySelector("#yr"); if (yr) yr.addEventListener("input", () => { maxYear = +yr.value; root.querySelector("#yrv").textContent = maxYear; draw(); });
  const q = root.querySelector("#mq");
  if (q && window.WIBsuggest) WIBsuggest(q, fetch("/static/home/terms.json").then(r => r.json()));
  if (q) {
    let all = null, timer;
    q.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(async () => {
      const s = q.value.trim().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
      if (s.length < 3) { matches = null; draw(); return; }
      if (!all) { const nch = Math.ceil(N / D.chunk), [mm, sj] = await Promise.all([Promise.all([...Array(nch).keys()].map(chunk)), fetch("/static/home/search.json").then(r => r.json()).catch(() => null)]);
        all = mm.flat().map((m, i) => (m[0] + " " + m[1] + " " + (m[5] || "") + (sj && sj.tg[i] ? " | " + sj.tg[i].map(k => sj.vocab[k]).join(" | ") : "")).normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase()); }
      matches = new Set(); all.forEach((t, i) => { if (s.split(/\s+/).every(w => t.includes(w))) matches.add(i); }); draw();
    }, 200); });
  }
  // click a paper in the "most cited" list: zoom to it and open its card
  function focusPaper(i) {
    scale = Math.max(scale, base() * 6); tx = W / 2 - X[i] * scale * AX; ty = H / 2 - Y[i] * scale; hot = i;
    canvas.dispatchEvent(new PointerEvent("pointerup", { clientX: canvas.getBoundingClientRect().left + W / 2, clientY: canvas.getBoundingClientRect().top + H / 2, pointerId: 99 }));
  }
  if (mlist) mlist.addEventListener("click", e => { const b = e.target.closest("button[data-i]"); if (b) focusPaper(+b.dataset.i); });
  new ResizeObserver(resize).observe(box);
  const qi = new URLSearchParams(location.search).get("i");
  if (qi !== null && +qi >= 0 && +qi < N) setTimeout(() => focusPaper(+qi), 300);
})();
