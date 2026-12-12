/* Home page: a turning globe of the institutions printed on IB papers, lit up in the year of their first paper.
   After a reader searches on the first screen, it shows only the institutions behind the matching papers. */
(async function () {
  const sec = document.getElementById('globesec'); if (!sec) return;
  const [world, G, P] = await Promise.all([fetch('/static/vendor/countries-110m.json').then(r => r.json()), fetch('/static/home/globe.json').then(r => r.json()),
    fetch('/static/map/points.json').then(r => r.json())]);
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const land = topojson.feature(world, world.objects.land), grat = d3.geoGraticule10();
  const I = G.inst, NI = I.length, N = P.n, COLS = G.cont.map(c => c[1]);
  const cv = document.getElementById('globecv'), ctx = cv.getContext('2d');
  const big = document.getElementById('gbig'), sent = document.getElementById('gsent'), nw = document.getElementById('gnew'), mode = document.getElementById('gmode');
  const scrub = document.getElementById('gscrub'), btn = document.getElementById('gplay');
  document.getElementById('gleg').innerHTML = G.cont.map(([k, c]) => `<span><i style="background:${c}"></i>${k}</span>`).join('');
  const fmt = d3.format(',');
  // per institution: first year and papers per year, for a set of papers
  let first, byYear, Y0, Y1 = d3.max(P.yr.slice(0, N)) - 1, label = '';
  function build(papers) {
    first = new Int16Array(NI).fill(9999); byYear = Array.from({ length: NI }, () => new Map());
    for (const p of papers) {
      const y = P.yr[p]; if (y > Y1) continue;
      for (const k of G.pi[p]) { if (y < first[k]) first[k] = y; byYear[k].set(y, (byYear[k].get(y) || 0) + 1); }
    }
    Y0 = Math.max(1970, d3.min(first) || 1970);
    scrub.min = Y0; scrub.max = Y1;
  }
  const cum = (k, y) => { let s = 0; for (const [yy, n] of byYear[k]) if (yy <= y) s += n; return s; };
  let hov = false, lastMove = 0, W, H, proj, path, rot = [-10, -22], t, playing = false, last = null, dragging = false, visible = false, started = false, shown = -1;
  function size() {
    const r = cv.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1);
    W = r.width; H = r.height; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    proj = d3.geoOrthographic().scale(Math.min(W, H) * .46).translate([W / 2, H / 2]).clipAngle(90).precision(.4);
    path = d3.geoPath(proj, ctx);
  }
  function draw() {
    const y = Math.min(Y1, Math.floor(t)), frac = playing ? t - Math.floor(t) : 1;
    proj.rotate(rot); ctx.clearRect(0, 0, W, H);
    ctx.beginPath(); path({ type: 'Sphere' }); ctx.fillStyle = '#EAF0F4'; ctx.fill();
    ctx.beginPath(); path(grat); ctx.strokeStyle = 'rgba(31,78,121,.08)'; ctx.lineWidth = .7; ctx.stroke();
    ctx.beginPath(); path(land); ctx.fillStyle = '#D6DCD8'; ctx.fill();
    ctx.beginPath(); path({ type: 'Sphere' }); ctx.strokeStyle = 'rgba(23,33,43,.25)'; ctx.lineWidth = 1; ctx.stroke();
    const c = [-rot[0], -rot[1]], fresh = [];
    for (let k = 0; k < NI; k++) {
      if (first[k] > y) continue;
      const ll = [I[k][1], I[k][0]]; if (d3.geoDistance(ll, c) > 1.55) continue;
      const p = proj(ll), n = cum(k, y);
      ctx.beginPath(); ctx.arc(p[0], p[1], 1.4 + Math.sqrt(n) * .75, 0, 7);
      ctx.fillStyle = I[k][3] >= 0 ? COLS[I[k][3]] : '#888'; ctx.globalAlpha = .72; ctx.fill(); ctx.globalAlpha = 1;
      if (first[k] === y && playing) fresh.push([p, k]);
    }
    for (const [p, k] of fresh) { ctx.beginPath(); ctx.arc(p[0], p[1], 3 + frac * 14, 0, 7); ctx.strokeStyle = d3.color(I[k][3] >= 0 ? COLS[I[k][3]] : '#888').copy({ opacity: .9 * (1 - frac) }).toString(); ctx.lineWidth = 1.6; ctx.stroke(); }
  }
  function update() {
    const y = Math.min(Y1, Math.floor(t)); if (y === shown) return; shown = y;
    let k = 0; const fr = [];
    for (let j = 0; j < NI; j++) { if (first[j] <= y) k++; if (first[j] === y) fr.push(j); }
    fr.sort((a, b) => cum(b, y) - cum(a, y));
    big.textContent = fmt(k); scrub.value = y;
    sent.innerHTML = label ? `institutions had published IB papers that mention &ldquo;${label}&rdquo; by ${y}` : `institutions had published IB research by ${y}`;
    nw.innerHTML = fr.length ? `<b>${fr.length} new</b> in ${y}, including ${fr.slice(0, 2).map(j => I[j][2]).join(' and ')}` : '';
  }
  function frame(now) {
    if (last == null) last = now; const dt = Math.min(64, now - last); last = now;
    if (visible) {
      if (playing) { t = Math.min(Y1 + .999, t + dt / (label ? 380 : 520)); if (t >= Y1 + .999) { playing = false; btn.textContent = 'Replay'; } }
      if (!dragging && !reduce && !(hov && performance.now() - lastMove > 120)) rot[0] += dt * .006;
      update(); draw();
    }
    requestAnimationFrame(frame);
  }
  function restart(papers, q) {
    label = q; build(papers); t = reduce ? Y1 : Y0; shown = -1;
    playing = !reduce && visible; btn.textContent = playing ? 'Pause' : 'Play';
    mode.innerHTML = q ? `Showing the ${fmt(papers.length)} ${papers.length === 1 ? 'paper' : 'papers'} that mention &ldquo;${q.replace(/</g, '&lt;')}&rdquo;. <button type="button" id="gall">Show all IB papers</button>` : 'Showing all IB papers on the map. Search on the first screen to see who writes about a topic.';
    const ga = document.getElementById('gall'); if (ga) ga.onclick = () => restart(d3.range(N), '');
  }
  btn.onclick = () => { if (!playing && t >= Y1) t = Y0; playing = !playing; btn.textContent = playing ? 'Pause' : 'Play'; };
  scrub.oninput = () => { t = +scrub.value; playing = false; btn.textContent = 'Play'; };
  d3.select(cv).call(d3.drag().on('start', () => { dragging = true; }).on('drag', e => { const k = 75 / proj.scale(); rot = [rot[0] + e.dx * k * 1.6, Math.max(-70, Math.min(70, rot[1] - e.dy * k * 1.6))]; }).on('end', () => { dragging = false; }));
  const tip = document.createElement('div'); tip.className = 'tip arcs-tip'; document.body.appendChild(tip);
  cv.addEventListener('mouseenter', () => { hov = true; lastMove = performance.now(); });
  cv.addEventListener('mousemove', e => {
    hov = true; lastMove = performance.now();
    if (dragging) return;
    const b = cv.getBoundingClientRect(), x = e.clientX - b.left, yy = e.clientY - b.top, y = Math.min(Y1, Math.floor(t)), c = [-rot[0], -rot[1]];
    let best = -1, bd = 8;
    for (let k = 0; k < NI; k++) { if (first[k] > y) continue; const ll = [I[k][1], I[k][0]]; if (d3.geoDistance(ll, c) > 1.5) continue; const p = proj(ll), d = Math.hypot(p[0] - x, p[1] - yy); if (d < bd) { bd = d; best = k; } }
    if (best < 0) { tip.style.display = 'none'; return; }
    const n = cum(best, y);
    tip.innerHTML = `<b>${I[best][2]}</b>${n} ${label ? 'matching ' : 'IB '}${n === 1 ? 'paper' : 'papers'} by ${y}; first in ${first[best]}`;
    tip.style.display = 'block'; tip.style.left = (e.clientX + 14) + 'px'; tip.style.top = (e.clientY + 10) + 'px';
  });
  cv.addEventListener('mouseleave', () => { hov = false; tip.style.display = 'none'; });
  addEventListener('wib:search', e => { const h = e.detail.hit; if (!h || !h.length) restart(d3.range(N), ''); else restart(h, e.detail.q); });
  new IntersectionObserver(es => {
    visible = es[0].isIntersecting;
    if (visible && !started) { started = true; if (!reduce) { t = Y0; playing = true; btn.textContent = 'Pause'; } }
  }, { threshold: .35 }).observe(cv);
  size(); addEventListener('resize', size);
  restart(d3.range(N), '');
  requestAnimationFrame(frame);
})();
