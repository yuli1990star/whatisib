/* Home page first screen: the papers spell out the question, then settle on the map; readers search the field.
   Search covers titles in full and abstracts through keyword tags (a fixed list of research terms; no abstract text). */
(async function () {
  const hero = document.getElementById('shero'); if (!hero) return;
  const box = document.getElementById('sheromap'), cv = document.getElementById('sherocv'), ctx = cv.getContext('2d');
  const q = document.getElementById('sq'), res = document.getElementById('sres');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  // listen from the start, so typing before the data arrive is not lost
  const st = { ready: false, typed: false, stop: null };
  q.addEventListener('input', () => { st.typed = true; if (st.stop) st.stop(); if (st.ready) search(q.value, true); });
  if (window.WIBsuggest) WIBsuggest(q, fetch('/static/home/terms.json').then(r => r.json()));
  const P = await fetch('/static/map/points.json').then(r => r.json());
  const SP = fetch('/static/home/search.json').then(r => r.json());
  try { await document.fonts.load('italic 500 100px Serif'); } catch (e) {}
  const N = P.n, TOP = P.topics, col = i => TOP[P.t[i]].colour;
  const fold = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const DEC = [1970, 1980, 1990, 2000, 2010, 2020], decTot = DEC.map(d => P.yr.slice(0, N).filter(y => y >= d && y < d + 10).length);
  const byCol = d3.group(d3.range(N), col);
  let W, H, S = null, TL = null, TG = null;
  const mx = new Float32Array(N), my = new Float32Array(N), tx = new Float32Array(N), ty = new Float32Array(N), sx0 = new Float32Array(N), sy0 = new Float32Array(N);
  let hit = null, hitSet = null, glow = 1, phase = reduce ? 'map' : 'scatter', t0 = 0, tlab = [], pending = null;
  const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  SP.then(d => {
    S = d; TL = d.ti.map(t => ' ' + fold(t[0]) + ' ');
    TG = d.tg.map(ids => ' ' + ids.map(k => d.vocab[k]).join(' | ') + ' ');
    if (pending != null) { search(pending.v, pending.user); pending = null; }
  });
  function layout() {
    const r = hero.getBoundingClientRect(), b = box.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1);
    W = r.width; H = r.height; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const bx = b.left - r.left, by = b.top - r.top, bw = b.width, bh = b.height;
    const xe = d3.extent(P.x.slice(0, N)), ye = d3.extent(P.y.slice(0, N)), k = Math.min((bw - 20) / (xe[1] - xe[0]), (bh - 20) / (ye[1] - ye[0]));
    const ox = bx + (bw - k * (xe[1] - xe[0])) / 2, oy = by + (bh - k * (ye[1] - ye[0])) / 2;
    for (let i = 0; i < N; i++) { mx[i] = ox + (P.x[i] - xe[0]) * k; my[i] = oy + (P.y[i] - ye[0]) * k; }
    TOP.forEach(tp => { tp.px = ox + (tp.cx - xe[0]) * k; tp.py = oy + (tp.cy - ye[0]) * k; });
    // the question, written in dots
    const ow = Math.round(W), oh = Math.round(Math.min(H, innerHeight)), off = document.createElement('canvas'); off.width = ow; off.height = oh;
    const o = off.getContext('2d'), lines = ow > 900 ? ['What is International', 'Business?'] : ['What is', 'International', 'Business?'];
    o.font = 'italic 500 100px Serif, Georgia, serif';
    const fs = Math.min(100 * (ow * .86) / Math.max(...lines.map(s => o.measureText(s).width)), oh / (lines.length * 1.25));
    o.font = `italic 500 ${fs}px Serif, Georgia, serif`; o.textBaseline = 'middle'; o.fillStyle = '#000';
    const lh = fs * 1.05, y0 = oh / 2 - (lines.length - 1) * lh / 2, lx = (ow - o.measureText(lines[0]).width) / 2;
    lines.forEach((s, k) => o.fillText(s, lx, y0 + k * lh));
    const img = o.getImageData(0, 0, ow, oh).data, pts = [], st = Math.max(2, Math.round(fs / 30));
    for (let y = 0; y < oh; y += st) for (let x = 0; x < ow; x += st) if (img[(y * ow + x) * 4 + 3] > 128) pts.push([x, y]);
    d3.shuffle(pts);
    for (let i = 0; i < N; i++) { const p = pts[i % pts.length] || [W / 2, H / 2]; tx[i] = p[0] + (Math.random() - .5) * st; ty[i] = p[1] + (Math.random() - .5) * st; sx0[i] = Math.random() * W; sy0[i] = Math.random() * H; }
  }
  function dots(xf, yf, alpha, r) {
    for (const [c, ids] of byCol) { ctx.fillStyle = c; ctx.globalAlpha = alpha; for (const i of ids) ctx.fillRect(xf(i) - r / 2, yf(i) - r / 2, r, r); }
    ctx.globalAlpha = 1;
  }
  function frame(now) {
    if (!t0) t0 = now;
    const s = (now - t0) / 1000;
    if (phase === 'scatter') {
      ctx.clearRect(0, 0, W, H);
      const e = ease(Math.min(1, s / 1.4));
      dots(i => sx0[i] + (tx[i] - sx0[i]) * e, i => sy0[i] + (ty[i] - sy0[i]) * e, .25 + .6 * e, 2);
      if (s > 2.7) { phase = 'fly'; t0 = now; }
      return requestAnimationFrame(frame);
    }
    if (phase === 'fly') {
      ctx.clearRect(0, 0, W, H);
      const sp = i => ease(Math.min(1, Math.max(0, (s - .5 * (tx[i] / W)) / 1.2)));
      dots(i => tx[i] + (mx[i] - tx[i]) * sp(i), i => ty[i] + (my[i] - ty[i]) * sp(i), .8, 2);
      if (s > .6) hero.classList.remove('intro');
      if (s > 1.75) { phase = 'map'; startDemo(); }
      return requestAnimationFrame(frame);
    }
    drawMap();
    if (glow < 1) { glow = Math.min(1, glow + .07); requestAnimationFrame(frame); }
  }
  function drawMap() {
    ctx.clearRect(0, 0, W, H);
    if (!hit) return dots(i => mx[i], i => my[i], .75, 2);
    ctx.fillStyle = 'rgba(150,158,156,.28)';
    for (let i = 0; i < N; i++) if (!hitSet.has(i)) ctx.fillRect(mx[i] - 1, my[i] - 1, 2, 2);
    const g = glow;
    for (const i of hit) { ctx.beginPath(); ctx.arc(mx[i], my[i], 7 * g, 0, 7); ctx.fillStyle = col(i); ctx.globalAlpha = .16 * g; ctx.fill(); }
    ctx.globalAlpha = 1; ctx.strokeStyle = '#fff'; ctx.lineWidth = 1;
    for (const i of hit) { ctx.beginPath(); ctx.arc(mx[i], my[i], 3.2, 0, 7); ctx.fillStyle = col(i); ctx.globalAlpha = g; ctx.fill(); ctx.stroke(); }
    ctx.globalAlpha = 1;
    ctx.textAlign = 'center'; ctx.lineJoin = 'round'; ctx.font = '600 12.5px Sans, sans-serif';
    for (const { tp, n } of tlab) {
      const lab = `${tp.label} (${n})`;
      ctx.strokeStyle = `rgba(246,247,244,${.95 * g})`; ctx.lineWidth = 5; ctx.strokeText(lab, tp.px, tp.py - 12);
      ctx.fillStyle = d3.color(tp.colour).darker(1.1).copy({ opacity: g }).toString(); ctx.fillText(lab, tp.px, tp.py - 12);
    }
  }
  const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  function search(v, user) {
    const phrase = fold(v);
    if (!S && phrase) { pending = { v, user }; return; }
    if (phrase.length < 2) { hit = null; tlab = []; res.innerHTML = ''; if (phase === 'map') drawMap(); if (user) emit(null, ''); return; }
    const k = ' ' + phrase;
    hit = []; for (let i = 0; i < N; i++) if (TL[i].includes(k) || TG[i].includes(k)) hit.push(i);
    hitSet = new Set(hit);
    const byT = d3.rollups(hit, a => a.length, i => P.t[i]).sort((a, b) => b[1] - a[1]), lim = W > 900 ? 4 : 3, placed = [];
    tlab = [];
    for (const [t, n] of byT) {
      if (tlab.length >= lim || n < Math.max(2, hit.length * .06)) break;
      const tp = TOP[t];
      if (placed.some(p => Math.abs(p[0] - tp.px) < 170 && Math.abs(p[1] - tp.py) < 18)) continue;
      placed.push([tp.px, tp.py]); tlab.push({ tp, n });
    }
    if (phase === 'map') { glow = 0; requestAnimationFrame(frame); }
    const by = DEC.map((d, j) => hit.filter(i => P.yr[i] >= d && P.yr[i] < d + 10).length / Math.max(1, decTot[j])), m = Math.max(...by, 1e-9);
    const recent = hit.slice().sort((a, b) => P.yr[b] - P.yr[a]).slice(0, 3);
    res.innerHTML = `<div class="count"><b>${hit.length.toLocaleString('en')}</b> ${hit.length === 1 ? 'paper mentions' : 'papers mention'} &ldquo;${esc(v.trim())}&rdquo; in the title or abstract</div>` +
      (hit.length ? `<div class="dech">Share of IB papers in each decade</div><div class="dec">${by.map((b, j) => `<div style="height:${Math.round(100 * b / m)}%" title="${DEC[j]}s: ${(100 * b).toFixed(1)}%"></div>`).join('')}</div><div class="decl">${DEC.map(d => `<span>${d}s</span>`).join('')}</div>
      <ol>${recent.map(i => `<li><i style="background:${col(i)}"></i><a href="https://doi.org/${S.ti[i][1]}" target="_blank" rel="noopener">${esc(S.ti[i][0])}</a><span class="y">${P.yr[i]}</span></li>`).join('')}</ol>` : '');
    if (user) emit(hit, v.trim());
  }
  // tell the globe below what the reader searched for (not the automatic examples)
  const emit = (h, v) => dispatchEvent(new CustomEvent('wib:search', { detail: { hit: h, q: v } }));
  const EX = ['geopolitics', 'cross-border', 'host country', 'global value chain', 'liability of foreignness', 'institutional voids', 'expatriate', 'sanctions', 'born global', 'subsidiary', 'China', 'corruption'];
  document.getElementById('stry').innerHTML = 'Try: ' + EX.slice(0, 6).map(e => `<button type="button">${e}</button>`).join(', ');
  document.querySelectorAll('#stry button').forEach(b => b.onclick = () => { stopDemo(); q.value = b.textContent; search(q.value, true); });
  let demo = !reduce, di = 0, timer = null;
  const stopDemo = () => { demo = false; clearTimeout(timer); };
  const startDemo = () => { if (demo && !st.typed) timer = setTimeout(() => typeOut(EX[0], 1), 600); };
  function typeOut(word, k) {
    if (!demo) return;
    q.value = word.slice(0, k);
    if (k < word.length) timer = setTimeout(() => typeOut(word, k + 1), 85);
    else { search(word, false); timer = setTimeout(erase, 3600); }
  }
  function erase() { if (!demo) return; q.value = ''; search('', false); di = (di + 1) % EX.length; timer = setTimeout(() => typeOut(EX[di], 1), 500); }
  q.addEventListener('focus', () => { if (demo) { stopDemo(); q.value = ''; search('', false); } });
  st.stop = stopDemo; st.ready = true;
  if (st.typed) { stopDemo(); search(q.value, true); }
  // stop the examples once the reader scrolls on
  new IntersectionObserver(es => { if (!es[0].isIntersecting && demo) { stopDemo(); q.value = ''; search('', false); } }, { threshold: .15 }).observe(hero);
  layout();
  addEventListener('resize', () => { layout(); if (phase === 'map') drawMap(); });
  if (reduce) { hero.classList.remove('intro'); drawMap(); }
  else requestAnimationFrame(frame);
})();
