// Home page story: hero dots, map that grows year by year, area cards, full picture, zoom to topics.
(async () => {
  const H = JSON.parse(document.getElementById("homedata").textContent);
  const P = await (await fetch("/static/map/points.json")).json();
  const N = P.n, X = P.x, Y = P.y, YR = P.yr, T = P.t;
  const areaCol = H.areas.reduce((m, a) => (m[a.k] = a.colour, m), {});
  const regionOf = P.topics.map(t => t.region);
  const colOf = i => areaCol[regionOf[T[i]]];

  // ---------- canvas helper: fit the map into a box ----------
  function painter(canvas, pad = 0.06, rot = false, XY = null, stretch = 1) {
    // fit the map's extent into the canvas; rot turns it a quarter so a tall map fills a wide stage;
    // stretch lets the two axes scale differently (up to that ratio) so the map can fill the stage
    const ctx = canvas.getContext("2d");
    const XX = XY ? XY[0] : X, YY = XY ? XY[1] : Y;
    const U = rot ? YY : XX, V = rot ? Array.from(XX, v => 65535 - v) : YY;
    const q = (A, p) => { const s = Float64Array.from(A).sort(); return s[Math.floor(p * (s.length - 1))]; };
    const u0 = q(U, 0.004), u1 = q(U, 0.996), v0 = q(V, 0.004), v1 = q(V, 0.996);
    let W, Hh, su, sv, tx, ty, dpr;
    function size() {
      dpr = devicePixelRatio || 1; W = canvas.clientWidth; Hh = canvas.clientHeight;
      canvas.width = W * dpr; canvas.height = Hh * dpr;
      su = W * (1 - 2 * pad) / (u1 - u0); sv = Hh * (1 - 2 * pad) / (v1 - v0);
      const lo = Math.min(su, sv); su = Math.min(su, lo * stretch); sv = Math.min(sv, lo * stretch);
      tx = (W - (u1 - u0) * su) / 2 - u0 * su; ty = (Hh - (v1 - v0) * sv) / 2 - v0 * sv;
    }
    size();
    return {
      ctx, size, get W() { return W; }, get H() { return Hh; },
      px: i => U[i] * su + tx, py: i => V[i] * sv + ty,
      ux: (u, v) => (rot ? v : u) * su + tx, uy: (u, v) => (rot ? 65535 - u : v) * sv + ty,
      clear() { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, Hh); },
    };
  }

  // ---------- hero: faint field of dots behind the title ----------
  const hc = document.getElementById("herodots");
  if (hc) {
    const p = painter(hc, -0.15);
    const draw = () => { p.size(); p.clear(); p.ctx.globalAlpha = 0.45;
      for (let i = 0; i < N; i++) { p.ctx.fillStyle = colOf(i); p.ctx.beginPath(); p.ctx.arc(p.px(i), p.py(i), 1.6, 0, 7); p.ctx.fill(); } };
    draw(); addEventListener("resize", draw);
  }

  // ---------- subtitle-driven stories ----------
  function story(root, onStep) {
    const trig = [...root.querySelectorAll(".trigger")];
    const sub = root.querySelector(".subtitle"), sp = sub.querySelector("p"), sk = sub.querySelector(".k");
    let cur = -1;
    const show = i => {
      if (i === cur) return; cur = i;
      sub.classList.add("swap");
      setTimeout(() => { sp.innerHTML = trig[i].dataset.text; sk.textContent = `${i + 1} / ${trig.length}`; sub.classList.remove("swap"); }, 150);
      onStep(trig[i], i);
    };
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) show(trig.indexOf(e.target)); }), { rootMargin: "-50% 0px -50% 0px" });
    trig.forEach(t => io.observe(t));
    show(0);
  }

  // ---------- citation map: the field grows year by year, citation links light up as papers appear ----------
  const ms = document.getElementById("mapstory");
  if (ms) {
    const CT = await (await fetch("/static/map/cites.json")).json();
    const body = document.getElementById("mapbody"), yEl = document.getElementById("myear");
    const web = body.querySelector("canvas.web"), dots = body.querySelector("canvas.dots");
    // pull the areas apart: each paper moves away from the map's centre along the line to its area's centre,
    // so areas separate while papers keep their places within an area; reference nodes sit among their citers
    const NT0 = N + (P.ne || 0), EX = new Float64Array(NT0), EY = new Float64Array(NT0);
    const ac = {}, gx = [0, 0];
    for (let i = 0; i < N; i++) { const r = regionOf[T[i]]; (ac[r] = ac[r] || [0, 0, 0]); ac[r][0] += X[i]; ac[r][1] += Y[i]; ac[r][2]++; gx[0] += X[i]; gx[1] += Y[i]; }
    // areas move further apart across the screen than up and down, so the map fills a wide stage (the map is turned a quarter: Y runs across)
    gx[0] /= N; gx[1] /= N; const SPREAD = 1.7, SPREAD_ACROSS = 2.8;
    // offset of each area from its own place; then areas whose centres still sit too close are pushed apart
    const AK = Object.keys(ac).map(Number), OFF = {};
    for (const r of AK) OFF[r] = [SPREAD * (ac[r][0] / ac[r][2] - gx[0]), SPREAD_ACROSS * (ac[r][1] / ac[r][2] - gx[1])];
    const EXTRA = {}; AK.forEach(r => EXTRA[r] = [0, 0]);
    { const cen = r => [ac[r][0] / ac[r][2] + OFF[r][0] + EXTRA[r][0], ac[r][1] / ac[r][2] + OFF[r][1] + EXTRA[r][1]];
      const DMIN = 9000;
      for (let it = 0; it < 300; it++) for (const a of AK) for (const b of AK) { if (a >= b) continue;
        const A = cen(a), B = cen(b), dx = (A[0] - B[0]) * 1.4, dy = A[1] - B[1], d = Math.hypot(dx, dy) || 1;
        if (d < DMIN) { const f = (DMIN - d) / d * 0.08, wa = ac[b][2] / (ac[a][2] + ac[b][2]), wb = 1 - wa;
          EXTRA[a][0] += dx / 1.4 * f * wa; EXTRA[a][1] += dy * f * wa; EXTRA[b][0] -= dx / 1.4 * f * wb; EXTRA[b][1] -= dy * f * wb; } } }
    for (let i = 0; i < N; i++) { const r = regionOf[T[i]]; EX[i] = X[i] + OFF[r][0] + EXTRA[r][0]; EY[i] = Y[i] + OFF[r][1] + EXTRA[r][1]; }
    { const sx = new Float64Array(NT0), sy = new Float64Array(NT0), sn = new Int32Array(NT0);
      for (let s = 0; s < N; s++) for (let k = CT.o[s]; k < CT.o[s + 1]; k++) { const t = CT.e[k]; if (t >= N) { sx[t] += EX[s]; sy[t] += EY[s]; sn[t]++; } }
      for (let t = N; t < NT0; t++) { EX[t] = sn[t] ? sx[t] / sn[t] : X[t]; EY[t] = sn[t] ? sy[t] / sn[t] : Y[t]; } }
    // each reference node moves with the area that cites it most
    const REFR = new Int16Array(NT0 - N).fill(-1), RX0 = EX.slice(N), RY0 = EY.slice(N);
    { const cnt = new Map();
      for (let s2 = 0; s2 < N; s2++) for (let k = CT.o[s2]; k < CT.o[s2 + 1]; k++) { const t = CT.e[k]; if (t >= N) { const key = t * 64 + regionOf[T[s2]]; cnt.set(key, (cnt.get(key) || 0) + 1); } }
      const best = new Int32Array(NT0 - N); for (const [key, v] of cnt) { const t = Math.floor(key / 64), r = key % 64; if (v > best[t - N]) { best[t - N] = v; REFR[t - N] = r; } } }
    const pw = painter(web, 0.03, true, [EX, EY], 1.5), pd = painter(dots, 0.03, true, [EX, EY], 1.5), wc = pw.ctx, dc = pd.ctx;
    // area names on the map
    // each area name is a link to that area's page
    const pills = H.areas.map(a => { const el = document.createElement("a"); el.className = "pill pilllink"; el.textContent = a.label; el.href = `/areas/${a.slug}/`;
      el.style.background = "rgba(255,255,255,.93)"; el.style.color = "#17212B"; el.style.border = `2px solid ${a.colour}`; body.append(el);
      return { el, k: a.k }; });
    // during the history, areas take the places their papers had reached by then; pills follow their area
    const CUR = {}; AK.forEach(r => CUR[r] = [OFF[r][0] + EXTRA[r][0], OFF[r][1] + EXTRA[r][1]]);
    const placePills = (vis) => pills.forEach(({ el, k }) => { const c = ac[k]; if (!c) return;
      if (vis && !vis[k]) { el.style.opacity = 0; return; } el.style.opacity = 1;
      const cx = (vis ? vis[k][0] / vis[k][2] : c[0] / c[2]) + CUR[k][0], cy = (vis ? vis[k][1] / vis[k][2] : c[1] / c[2]) + CUR[k][1];
      const bw = body.clientWidth, bh = body.clientHeight, hw = el.offsetWidth / 2 + 6, hh = el.offsetHeight / 2 + 6;
      el.style.left = Math.max(hw, Math.min(bw - hw, pd.ux(cx, cy))) + "px"; el.style.top = Math.max(hh, Math.min(bh - hh, pd.uy(cx, cy))) + "px"; });
    const moveAreas = (vis, rate) => {
      let g0 = 0, g1 = 0, n = 0; for (const r of AK) if (vis[r]) { g0 += vis[r][0]; g1 += vis[r][1]; n += vis[r][2]; }
      if (!n) return; g0 /= n; g1 /= n;
      // halfway between where the areas stood that year and where they end up, so the map moves but stays in frame
      for (const r of AK) { const fin = [OFF[r][0] + EXTRA[r][0], OFF[r][1] + EXTRA[r][1]];
        const dyn = vis[r] ? [SPREAD * (vis[r][0] / vis[r][2] - g0) + EXTRA[r][0], SPREAD_ACROSS * (vis[r][1] / vis[r][2] - g1) + EXTRA[r][1]] : fin;
        const tgt = [(dyn[0] + fin[0]) / 2, (dyn[1] + fin[1]) / 2];
        CUR[r][0] += (tgt[0] - CUR[r][0]) * rate; CUR[r][1] += (tgt[1] - CUR[r][1]) * rate; }
      for (let i = 0; i < N; i++) { const r = regionOf[T[i]]; EX[i] = X[i] + CUR[r][0]; EY[i] = Y[i] + CUR[r][1]; }
      for (let t = N; t < EX.length; t++) { const r = REFR[t - N]; if (r < 0) continue;
        EX[t] = RX0[t - N] + CUR[r][0] - OFF[r][0] - EXTRA[r][0]; EY[t] = RY0[t - N] + CUR[r][1] - OFF[r][1] - EXTRA[r][1]; }
    };
    const resetAreas = () => { AK.forEach(r => { CUR[r] = [OFF[r][0] + EXTRA[r][0], OFF[r][1] + EXTRA[r][1]]; });
      for (let i = 0; i < N; i++) { const r = regionOf[T[i]]; EX[i] = X[i] + CUR[r][0]; EY[i] = Y[i] + CUR[r][1]; }
      for (let t = N; t < EX.length; t++) { EX[t] = RX0[t - N]; EY[t] = RY0[t - N]; } };
    const nudge = () => { const bs = pills.map(p => p.el.getBoundingClientRect());
      for (let a = 0; a < pills.length; a++) for (let c = 0; c < a; c++) { const A = pills[a].el.getBoundingClientRect(), C = pills[c].el.getBoundingClientRect();
        if (A.left < C.right && C.left < A.right && A.top < C.bottom && C.top < A.bottom) pills[a].el.style.top = (parseFloat(pills[a].el.style.top) + (A.top >= C.top ? 1 : -1) * (A.bottom - A.top + 4)) + "px"; } };
    requestAnimationFrame(nudge);
    placePills();
    const tip = Object.assign(document.createElement("div"), { className: "tip" });
    const card = Object.assign(document.createElement("div"), { className: "card" });
    body.append(tip, card);
    const playBtn = document.getElementById("mplay");
    const NT = N + (P.ne || 0);   // reference nodes (books, other outlets) follow the IB papers
    const IND = new Int32Array(NT); for (const t of CT.e) IND[t]++;
    const INO = new Int32Array(NT + 1); for (let i = 0; i < NT; i++) INO[i + 1] = INO[i] + IND[i];
    const INE = new Int32Array(CT.e.length); { const f = INO.slice(0, NT); for (let s = 0; s < N; s++) for (let k = CT.o[s]; k < CT.o[s + 1]; k++) INE[f[CT.e[k]]++] = s; }
    const refs = i => i < N ? CT.e.slice(CT.o[i], CT.o[i + 1]) : [];
    const nRefs = i => i < N ? CT.o[i + 1] - CT.o[i] : 0;
    const citers = i => INE.subarray(INO[i], INO[i + 1]);
    const order = [...Array(NT).keys()].sort((a, b) => YR[a] - YR[b] || a - b);
    const y0 = P.y0, y1 = P.y1;
    let mode = "all", year = y1, born = NT, indNow = IND.slice(), flashes = [], focus = -1, hot = -1, picked = -1, raf = 0, playing = false, t0 = 0;
    const rOf = (i, ind) => Math.max(1.4, Math.min(16, 1.2 + Math.sqrt(ind[i]) * 0.55)) * Math.max(0.8, pd.W / 1100);
    const rgba = (hex, a) => { const c = d3.rgb(hex); return `rgba(${c.r},${c.g},${c.b},${a})`; };

    // the faint web of every citation among the papers born so far
    function drawWeb(upTo) {
      pw.clear(); wc.lineWidth = 0.5;
      const byCol = new Map();
      for (let k = 0; k < upTo; k++) { const s = order[k], c = colOf(s); let a = byCol.get(c); if (!a) byCol.set(c, a = []); a.push(s); }
      for (const [c, list] of byCol) { wc.strokeStyle = rgba(c, 0.035); wc.beginPath();
        for (const s of list) for (let k = CT.o[s]; k < CT.o[s + 1]; k++) { const t = CT.e[k]; wc.moveTo(pw.px(s), pw.py(s)); wc.lineTo(pw.px(t), pw.py(t)); }
        wc.stroke(); }
    }
    function addToWeb(s) {
      wc.lineWidth = 0.5; wc.strokeStyle = rgba(colOf(s), 0.035); wc.beginPath();
      for (let k = CT.o[s]; k < CT.o[s + 1]; k++) { const t = CT.e[k]; wc.moveTo(pw.px(s), pw.py(s)); wc.lineTo(pw.px(t), pw.py(t)); }
      wc.stroke();
    }
    function links(i, strong) {
      dc.lineWidth = strong ? 1 : 0.8;
      dc.strokeStyle = "rgba(242,142,43,.55)"; dc.beginPath();
      for (const s of citers(i)) { if (YR[s] > year) continue; dc.moveTo(pd.px(i), pd.py(i)); dc.lineTo(pd.px(s), pd.py(s)); } dc.stroke();
      dc.strokeStyle = "rgba(78,121,167,.6)"; dc.beginPath();
      for (const t of refs(i)) { dc.moveTo(pd.px(i), pd.py(i)); dc.lineTo(pd.px(t), pd.py(t)); } dc.stroke();
    }
    function drawDots(now) {
      pd.clear();
      const fx = focus >= 0 ? focus : (picked >= 0 ? picked : hot);
      const near = new Set();
      if (fx >= 0) { for (const s of citers(fx)) near.add(s); for (const t of refs(fx)) near.add(t); }
      // flashes: citation links of papers that just appeared
      for (const f of flashes) { const a = 1 - (now - f.t) / 900; if (a <= 0) continue;
        dc.lineWidth = 0.9; dc.strokeStyle = rgba(colOf(f.s), 0.5 * a); dc.beginPath();
        for (let k = CT.o[f.s]; k < CT.o[f.s + 1]; k++) { const t = CT.e[k]; dc.moveTo(pd.px(f.s), pd.py(f.s)); dc.lineTo(pd.px(t), pd.py(t)); }
        dc.stroke(); }
      flashes = flashes.filter(f => now - f.t < 900);
      if (fx >= 0) links(fx, true);
      for (let k = 0; k < born; k++) { const i = order[k]; if (i >= N && IND[i] < 60 && i !== fx && !near.has(i)) continue;
        dc.globalAlpha = fx >= 0 ? (i === fx || near.has(i) ? 0.95 : 0.15) : (YR[i] > year - 2 && mode === "grow" ? 0.95 : 0.7);
        dc.beginPath(); dc.arc(pd.px(i), pd.py(i), rOf(i, indNow), 0, 7);
        if (i < N) { dc.fillStyle = colOf(i); dc.fill(); } else { dc.fillStyle = "rgba(255,255,255,.85)"; dc.fill(); dc.lineWidth = 1.2; dc.strokeStyle = "#17212B"; dc.stroke(); } }
      dc.globalAlpha = 1;
      // labels for the most cited papers so far
      const top = []; for (let k = 0; k < born; k++) top.push(order[k]);
      top.sort((a, b) => indNow[b] - indNow[a]);
      dc.font = `600 ${Math.max(11, Math.min(13, pd.W / 90))}px Sans, sans-serif`; dc.lineJoin = "round";
      // label the most cited papers, skipping any label that would overlap one already placed
      const lab = fx >= 0 ? [fx] : top.slice(0, 14).filter(i => indNow[i] > 20);
      const placed = [];
      for (const i of lab) { const x = pd.px(i) + rOf(i, indNow) + 4, yy = pd.py(i) + 4, t = CT.lb[i], tw = dc.measureText(t).width;
        const bx = { x0: x - 2, x1: x + tw + 2, y0: yy - 13, y1: yy + 4 };
        if (placed.some(p => p.x0 < bx.x1 && bx.x0 < p.x1 && p.y0 < bx.y1 && bx.y0 < p.y1) || placed.length >= 8) continue;
        placed.push(bx);
        dc.lineWidth = 3.5; dc.strokeStyle = "rgba(255,255,255,.92)"; dc.strokeText(t, x, yy); dc.fillStyle = "#17212B"; dc.fillText(t, x, yy); }
      if (fx >= 0) { dc.beginPath(); dc.arc(pd.px(fx), pd.py(fx), rOf(fx, indNow) + 3, 0, 7); dc.lineWidth = 2; dc.strokeStyle = "#17212B"; dc.stroke(); }
      yEl.textContent = Math.floor(year);
    }
    function setAll() { cancelAnimationFrame(raf); playing = false; year = y1; born = NT; indNow = IND.slice(); flashes = []; resetAreas(); placePills(); requestAnimationFrame(nudge); drawWeb(NT); drawDots(performance.now()); playBtn.textContent = "Play the history"; }
    let VIS = {};
    function play() {
      cancelAnimationFrame(raf); playing = true; playBtn.textContent = "Pause";
      if (born >= NT) { year = y0; born = 0; indNow = new Int32Array(NT); VIS = {}; }
      pw.clear();     // the faint web is redrawn at the end; while areas move, only new citations flash
      t0 = performance.now() - (year - y0) / (y1 - y0 + 1) * 16000;
      const step = now => {
        year = Math.min(y1 + 0.999, y0 + (now - t0) / 16000 * (y1 - y0 + 1));
        while (born < NT && YR[order[born]] <= year) { const s = order[born++]; if (s >= N) continue;
          for (let k = CT.o[s]; k < CT.o[s + 1]; k++) indNow[CT.e[k]]++;
          const r = regionOf[T[s]]; (VIS[r] = VIS[r] || [0, 0, 0]); VIS[r][0] += X[s]; VIS[r][1] += Y[s]; VIS[r][2]++;
          flashes.push({ s, t: now }); }
        moveAreas(VIS, 0.05); placePills(VIS);
        drawDots(now);
        if (born >= NT && !flashes.length) { playing = false; playBtn.textContent = "Play again"; year = y1; setAll(); playBtn.textContent = "Play again"; return; }
        raf = requestAnimationFrame(step);
      };
      raf = requestAnimationFrame(step);
    }
    playBtn.onclick = () => { if (playing) { cancelAnimationFrame(raf); playing = false; playBtn.textContent = "Resume"; } else { mode = "grow"; focus = -1; play(); } };

    // hover and click on single papers
    const grid = new Map();
    for (let i = 0; i < N; i++) { const k = (X[i] >> 11) * 32 + (Y[i] >> 11); (grid.get(k) || grid.set(k, []).get(k)).push(i); }
    function nearest(mx, my) {
      let best = -1, bd = 1e9;
      for (let i = 0; i < NT; i++) { if (YR[i] > year) continue; const d = (pd.px(i) - mx) ** 2 + (pd.py(i) - my) ** 2, r = rOf(i, indNow) + 4; if (d < r * r && d < bd) { bd = d; best = i; } }
      return best;
    }
    const meta = new Map(), chunk = s => { if (!meta.has(s)) meta.set(s, fetch(`/static/map/meta/${s}.json`).then(r => r.json())); return meta.get(s); };
    const info = async i => { if (i >= N) { const x = CT.xm[i - N]; return [x[0], x[1], x[3], null, false, x[2], x[4]]; }
      const s = Math.floor(i / P.chunk); return (await chunk(s))[i - s * P.chunk]; };
    const src = (i, m) => i >= N ? `${esc(m[5] || m[6])}` : P.journals[P.j[i]].abbr;
    const esc = s => (s || "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    dots.addEventListener("pointermove", async e => {
      if (playing) return;
      const bb = dots.getBoundingClientRect(), mx = e.clientX - bb.left, my = e.clientY - bb.top, i = nearest(mx, my);
      if (i !== hot) { hot = i; drawDots(performance.now()); }
      dots.style.cursor = i >= 0 ? "pointer" : "";
      if (i < 0 || i === picked) { tip.style.display = "none"; return; }
      const m = await info(i); if (hot !== i) return;
      tip.innerHTML = `<b>${esc(m[0])}</b>${esc(CT.lb[i])}, ${src(i, m)}${i >= N ? ` (${esc(m[6])}, not on the map itself)` : ""}<br>Cited by ${IND[i].toLocaleString("en")} IB paper${IND[i] === 1 ? "" : "s"}${i < N ? `; cites ${nRefs(i)} of them` : ""}`;
      tip.style.display = "block";
      tip.style.left = Math.min(mx + 14, pd.W - tip.offsetWidth - 8) + "px"; tip.style.top = Math.min(my + 14, pd.H - tip.offsetHeight - 8) + "px";
    });
    dots.addEventListener("pointerleave", () => { hot = -1; tip.style.display = "none"; if (!playing) drawDots(performance.now()); });
    dots.addEventListener("click", async e => {
      if (playing) return;
      const bb = dots.getBoundingClientRect(), i = nearest(e.clientX - bb.left, e.clientY - bb.top);
      picked = i; focus = -1; tip.style.display = "none"; drawDots(performance.now());
      if (i < 0) { card.style.display = "none"; return; }
      const m = await info(i), t = i < N ? P.topics[T[i]] : null;
      const au = m[3] ? m[3].map(([n, id]) => id ? `<a href="/scholars/${id}/">${esc(n)}</a>` : esc(n)).join(", ") + (m[4] ? " et al." : "") : esc(m[1]);
      card.innerHTML = `<button aria-label="Close">\u00d7</button><h3>${esc(m[0])}</h3><div>${au}</div>
        <div class="meta">${t ? `${P.journals[P.j[i]].name}, ${YR[i]}. Topic: <a href="/themes/${t.slug}/">${esc(t.label)}</a>` : `${esc(m[5] || "")} ${YR[i]}. A ${esc(m[6])} cited by at least 20 IB papers, placed where the papers that cite it sit.`}</div>
        <div class="meta">Cited by ${IND[i].toLocaleString("en")} IB paper${IND[i] === 1 ? "" : "s"} (orange lines)${i < N ? `; cites ${nRefs(i)} of them (blue lines)` : ""}.</div>
        <p style="margin:.5rem 0 0">${m[2] ? `<a href="${esc(m[2])}" target="_blank" rel="noopener">Read at the publisher</a> \u00a0 ` : ""}<a href="/explore/map/?i=${i}">Open in the full map</a></p>`;
      card.style.display = "block"; card.querySelector("button").onclick = () => { card.style.display = "none"; picked = -1; drawDots(performance.now()); };
    });
    new ResizeObserver(() => { pw.size(); pd.size(); placePills(); requestAnimationFrame(nudge); if (!playing) { drawWeb(born); drawDots(performance.now()); } }).observe(body);
    story(ms, t => {
      const m = t.dataset.mode;
      if (m === "grow") { mode = "grow"; focus = -1; picked = -1; card.style.display = "none"; born = N; play(); return; }
      mode = m; if (playing || born < N) setAll();
      focus = m === "focus" ? +t.dataset.i : -1; drawDots(performance.now());
    });
  }

  // ---------- area cards ----------
  const years = H.years, tot = H.total;
  const share = a => a.counts.map((c, i) => tot[i] >= 30 ? c / tot[i] : null);
  const cards = document.getElementById("cards");
  let unit = "share";
  function spark(a) {
    const vals = unit === "share" ? share(a) : a.counts;
    const w = 220, h = 110, ok = vals.map((v, i) => [i, v]).filter(d => d[1] != null);
    const top = unit === "share" ? H.max_share : H.max_count;
    const xs = i => 2 + i * (w - 4) / (years.length - 1), ys = v => h - 4 - v / top * (h - 10);
    const line = ok.map(([i, v]) => `${xs(i).toFixed(1)},${ys(v).toFixed(1)}`).join(" ");
    const pk = ok.reduce((m, d) => d[1] > m[1] ? d : m, ok[0]);
    return { svg: `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${a.label} over time">
      <polygon points="${xs(ok[0][0])},${h - 4} ${line} ${xs(ok[ok.length - 1][0])},${h - 4}" fill="${a.colour}" opacity=".16"/>
      <polyline points="${line}" fill="none" stroke="${a.colour}" stroke-width="1.8" stroke-linejoin="round"/>
      <circle cx="${xs(pk[0])}" cy="${ys(pk[1])}" r="3" fill="${a.colour}"/></svg>`, peak: years[pk[0]], pv: pk[1] };
  }
  function renderCards() {
    cards.innerHTML = H.areas.map(a => {
      const sp = spark(a);
      const arrow = a.trend > 0.2 ? "↗" : a.trend < -0.2 ? "↘" : "→";
      const ac = a.trend > 0.2 ? "#3B8A3E" : a.trend < -0.2 ? "#C0392B" : "#5B6670";
      return `<a class="acard" href="/areas/${a.slug}/" data-l="${a.label}" style="color:${a.colour}">
        <div class="t"><span>${a.label}</span><span style="color:${ac}" aria-label="trend">${arrow}</span></div>
        <div class="n">${a.n.toLocaleString("en")} papers</div>${sp.svg}
        <div class="f"><span>Peak: ${sp.peak}</span><span>${unit === "share" ? (sp.pv * 100).toFixed(1) + "% of IB papers" : sp.pv + " papers"}</span></div></a>`;
    }).join("");
  }
  if (cards) {
    renderCards();
    const cs = document.getElementById("cardstory");
    cs.querySelectorAll(".toggle button").forEach(b => b.onclick = () => {
      unit = b.dataset.u; cs.querySelectorAll(".toggle button").forEach(x => x.classList.toggle("on", x === b));
      const keep = [...cards.querySelectorAll(".acard.on")].map(c => c.dataset.l); renderCards(); hl(keep);
    });
    const hl = labels => {
      cards.classList.toggle("focus", labels.length > 0);
      cards.querySelectorAll(".acard").forEach(c => c.classList.toggle("on", labels.includes(c.dataset.l)));
    };
    story(cs, t => hl(JSON.parse(t.dataset.hl || "[]")));
  }

  // ---------- full picture and zoom ----------
  const C = window.WIBcharts;
  const full = {}; H.areas.forEach(a => full[a.label] = a.counts);
  C.stack(document.getElementById("fullpic"), { x: years, series: full, normalize: true, colours: H.areas.map(a => a.colour),
    links: H.areas.map(a => `/areas/${a.slug}/`), tall: true }, document.getElementById("fullleg"));
})();
