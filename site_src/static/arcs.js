/* Chapter 4: arcs between countries whose researchers wrote an IB paper together, year by year. */
(async function () {
  const fig = document.getElementById('arcsfig'); if (!fig) return;
  const [world, data] = await Promise.all([fetch('/static/vendor/countries-110m.json').then(r => r.json()), fetch('/static/arcs.json').then(r => r.json())]);
  const Y0 = Math.max(1980, data.y0), Y1 = data.y1, MS = 650;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const yrs = data.years, C = data.countries;
  const feats = topojson.feature(world, world.objects.countries).features.filter(f => f.id !== '010');
  const byNum = new Map(feats.map(f => [String(f.id).padStart(3, '0'), f]));
  // the year each pair was first linked
  const first = new Map();
  for (let y = data.y0; y <= Y1; y++) for (const [a, b] of (yrs[y] || { pairs: [] }).pairs) if (!first.has(a + b)) first.set(a + b, y);
  const cv = document.getElementById('arccv'), ctx = cv.getContext('2d');
  const yrEl = document.getElementById('arcyr'), sent = document.getElementById('arcsent'), scrub = document.getElementById('arcscrub'), btn = document.getElementById('arcplay');
  scrub.min = Y0; scrub.max = Y1; scrub.value = Y0;
  document.getElementById('arcleg').innerHTML = data.continents.map(([k, c]) => `<span><i style="background:${c}"></i>${k}</span>`).join('');
  let W, H, proj, land, pos = {};
  const mainPoly = f => {
    if (f.geometry.type !== 'MultiPolygon') return f;
    let best = null, ba = -1;
    for (const c of f.geometry.coordinates) { const g = { type: 'Polygon', coordinates: c }, a = d3.geoArea(g); if (a > ba) { ba = a; best = g; } }
    return best;
  };
  function size() {
    const r = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1);
    W = r.width; H = r.height; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    proj = d3.geoEqualEarth().fitExtent([[8, 8], [W - 8, H - 8]], { type: 'FeatureCollection', features: feats });
    const off = document.createElement('canvas'); off.width = cv.width; off.height = cv.height;
    const o = off.getContext('2d'); o.setTransform(dpr, 0, 0, dpr, 0, 0);
    o.fillStyle = '#1B2A38'; o.strokeStyle = '#0E1822'; o.lineWidth = .6;
    const p2 = d3.geoPath(proj, o);
    for (const f of feats) { o.beginPath(); p2(f); o.fill(); o.stroke(); }
    land = off; pos = {};
    for (const [c, m] of Object.entries(C)) {
      let ll = m.ll ? [m.ll[1], m.ll[0]] : null;
      if (!ll && m.num && byNum.get(m.num)) ll = d3.geoCentroid(mainPoly(byNum.get(m.num)));
      if (ll) pos[c] = proj(ll);
    }
  }
  const arcPts = (a, b) => {
    const [x1, y1] = a, [x2, y2] = b, dx = x2 - x1, dy = y2 - y1, d = Math.hypot(dx, dy) || 1;
    const k = Math.min(.32, 40 / (d + 1) + .18);
    let nx = -dy / d, ny = dx / d; if (ny > 0) { nx = -nx; ny = -ny; }
    return [x1, y1, (x1 + x2) / 2 + nx * d * k, (y1 + y2) / 2 + ny * d * k, x2, y2];
  };
  const q = (p, s) => { const u = 1 - s; return [u * u * p[0] + 2 * u * s * p[2] + s * s * p[4], u * u * p[1] + 2 * u * s * p[3] + s * s * p[5]]; };
  const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`; };
  function arc(a, b, alpha, w) {
    const p = arcPts(pos[a], pos[b]);
    const g = ctx.createLinearGradient(p[0], p[1], p[4], p[5]);
    g.addColorStop(0, rgba(C[a].colour, alpha)); g.addColorStop(1, rgba(C[b].colour, alpha));
    ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.quadraticCurveTo(p[2], p[3], p[4], p[5]);
    ctx.strokeStyle = g; ctx.lineWidth = w; ctx.stroke();
  }
  let t = reduce ? Y1 : Y0, playing = false, last = null, started = false;
  const pulses = [];
  function spawn(y) {
    const d = yrs[y]; if (!d || reduce) return;
    for (const [a, b, n] of d.pairs) {
      if (!pos[a] || !pos[b]) continue;
      for (let k = 0; k < Math.min(n, 5); k++) { const rev = Math.random() < .5; pulses.push({ p: arcPts(pos[a], pos[b]), s: -Math.random() * .6, v: .8 + Math.random() * .5, rev, col: C[rev ? a : b].colour }); }
    }
  }
  function frame(now) {
    if (playing) {
      if (last == null) last = now;
      const dt = Math.min(64, now - last); last = now;
      const prev = Math.floor(t); t = Math.min(Y1 + .999, t + dt / MS);
      if (Math.floor(t) !== prev) { spawn(Math.floor(t)); update(); }
      if (t >= Y1 + .999) { playing = false; btn.textContent = 'Replay'; }
    } else last = null;
    draw();
    requestAnimationFrame(frame);
  }
  function draw() {
    const y = Math.min(Y1, Math.floor(t)), frac = playing ? t - Math.floor(t) : 0;
    ctx.clearRect(0, 0, W, H); ctx.drawImage(land, 0, 0, W, H);
    ctx.globalCompositeOperation = 'lighter';
    for (let back = 2; back >= 0; back--) {
      const d = yrs[y - back]; if (!d) continue;
      const fade = back === 0 ? 1 : back === 1 ? .4 : .15;
      for (const [a, b, n] of d.pairs) {
        if (!pos[a] || !pos[b]) continue;
        const isNew = back === 0 && first.get(a + b) === y;
        if (isNew) continue;
        arc(a, b, Math.min(.7, .12 + .07 * n) * fade, Math.min(3, .6 + Math.sqrt(n) * .4));
      }
    }
    const d = yrs[y], fresh = new Set();
    if (d) for (const [a, b] of d.pairs) if (first.get(a + b) === y && pos[a] && pos[b]) { arc(a, b, .95, 2.2); fresh.add(a); fresh.add(b); }
    for (let i = pulses.length - 1; i >= 0; i--) {
      const P = pulses[i]; if (playing) P.s += .015 * P.v;
      if (P.s > 1) { pulses.splice(i, 1); continue; }
      if (P.s < 0) continue;
      const [x, yy] = q(P.p, P.rev ? 1 - P.s : P.s);
      ctx.beginPath(); ctx.arc(x, yy, 1.8, 0, 7); ctx.fillStyle = rgba(P.col, .95); ctx.fill();
    }
    ctx.globalCompositeOperation = 'source-over';
    if (d) for (const [c, n] of Object.entries(d.nodes)) {
      const p = pos[c]; if (!p) continue;
      ctx.beginPath(); ctx.arc(p[0], p[1], 1.6 + Math.sqrt(n) * 1.1, 0, 7);
      ctx.fillStyle = C[c].colour; ctx.fill(); ctx.lineWidth = 1; ctx.strokeStyle = '#0E1822'; ctx.stroke();
    }
    // names of countries linked to a new partner this year
    const la = playing ? Math.min(1, 1.6 * (1 - frac) + .2) : 1;
    ctx.font = '600 12px Sans, system-ui, sans-serif'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    const boxes = [];
    const order = [...fresh].sort((a, b) => (d.nodes[b] || 0) - (d.nodes[a] || 0));
    for (const c of order) {
      const p = pos[c], r = 1.6 + Math.sqrt(d.nodes[c] || 0) * 1.1, tw = ctx.measureText(C[c].name).width;
      let x = p[0] + r + 4, yy = p[1];
      if (x + tw > W - 4) x = p[0] - r - 4 - tw;
      const box = [x - 2, yy - 8, x + tw + 2, yy + 8];
      if (boxes.some(b => !(box[2] < b[0] || box[0] > b[2] || box[3] < b[1] || box[1] > b[3]))) continue;
      boxes.push(box);
      ctx.strokeStyle = `rgba(14,24,34,${.9 * la})`; ctx.lineWidth = 4; ctx.strokeText(C[c].name, x, yy);
      ctx.fillStyle = `rgba(255,255,255,${la})`; ctx.fillText(C[c].name, x, yy);
    }
  }
  const fmt = d3.format(',');
  function update() {
    const y = Math.min(Y1, Math.floor(t)), d = yrs[y];
    yrEl.textContent = y; scrub.value = y;
    if (!d) { sent.textContent = ''; return; }
    const nn = d.pairs.filter(([a, b]) => first.get(a + b) === y).length;
    sent.innerHTML = `<b>${fmt(d.xb)} of ${fmt(d.n)}</b> IB papers (${Math.round(100 * d.xb / Math.max(1, d.n))}%) had authors in more than one country or region, linking <b>${Object.keys(d.nodes).length}</b> of them.` +
      (nn ? ` <b>${nn}</b> ${nn === 1 ? 'pair was' : 'pairs were'} linked for the first time.` : '');
  }
  btn.onclick = () => { if (!playing && t >= Y1) { t = Y0; pulses.length = 0; } playing = !playing; btn.textContent = playing ? 'Pause' : 'Play'; update(); };
  scrub.oninput = () => { t = +scrub.value; playing = false; btn.textContent = 'Play'; pulses.length = 0; spawn(t); update(); };
  const tip = document.createElement('div'); tip.className = 'tip arcs-tip'; document.body.appendChild(tip);
  cv.addEventListener('mousemove', e => {
    const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top, y = Math.min(Y1, Math.floor(t)), d = yrs[y];
    let best = null, bd = 14;
    if (d) for (const c of Object.keys(d.nodes)) { const p = pos[c]; if (!p) continue; const dd = Math.hypot(p[0] - mx, p[1] - my); if (dd < bd) { bd = dd; best = c; } }
    if (!best) { tip.style.display = 'none'; return; }
    const part = d.pairs.filter(([a, b]) => a === best || b === best).slice(0, 5).map(([a, b, n]) => `${C[a === best ? b : a].name} ${n}`);
    tip.innerHTML = `<b>${C[best].name}</b>, ${y}<br>${d.nodes[best]} IB ${d.nodes[best] === 1 ? 'paper' : 'papers'} with an author here${part.length ? '<br>Co-authored with: ' + part.join(', ') : ''}`;
    tip.style.display = 'block'; tip.style.left = (e.clientX + 14) + 'px'; tip.style.top = (e.clientY + 10) + 'px';
  });
  cv.addEventListener('mouseleave', () => { tip.style.display = 'none'; });
  size(); addEventListener('resize', size);
  if (reduce) btn.textContent = 'Play';
  update(); requestAnimationFrame(frame);
  // start playing the first time the figure scrolls into view
  new IntersectionObserver((es, ob) => { if (es[0].isIntersecting && !started && !reduce) { started = true; playing = true; btn.textContent = 'Pause'; spawn(Y0); ob.disconnect(); } }, { threshold: .5 }).observe(cv);
})();
