// Home page story: hero dots, map that grows year by year, area cards, full picture, zoom to topics.
(async () => {
  const H = JSON.parse(document.getElementById("homedata").textContent);
  const P = await (await fetch("/static/map/points.json")).json();
  const N = P.n, X = P.x, Y = P.y, YR = P.yr, T = P.t;
  const areaCol = H.areas.reduce((m, a) => (m[a.k] = a.colour, m), {});
  const regionOf = P.topics.map(t => t.region);
  const colOf = i => areaCol[regionOf[T[i]]];

  // ---------- canvas helper: fit the map into a box ----------
  function painter(canvas, pad = 0.06) {
    const ctx = canvas.getContext("2d");
    let W, Hh, s, tx, ty, dpr;
    function size() {
      dpr = devicePixelRatio || 1; W = canvas.clientWidth; Hh = canvas.clientHeight;
      canvas.width = W * dpr; canvas.height = Hh * dpr;
      s = Math.min(W, Hh) / 65535 * (1 - 2 * pad); tx = (W - 65535 * s) / 2; ty = (Hh - 65535 * s) / 2;
    }
    size();
    return {
      ctx, size, get W() { return W; }, get H() { return Hh; },
      px: i => X[i] * s + tx, py: i => Y[i] * s + ty, sx: v => v * s + tx, sy: v => v * s + ty,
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

  // ---------- map that grows year by year ----------
  const ms = document.getElementById("mapstory");
  if (ms) {
    const body = document.getElementById("mapbody"), canvas = body.querySelector("canvas"), yEl = document.getElementById("myear");
    const p = painter(canvas, 0.05);
    const pills = P.regions.map(r => {
      const el = document.createElement("div"); el.className = "pill"; el.textContent = r.label;
      body.append(el); return { el, r };
    });
    const regionIdx = H.areas.reduce((m, a) => (m[a.label] = a.k, m), {});
    let year = P.y1, target = P.y1, raf = 0;
    function draw() {
      p.clear();
      const r = Math.max(1.8, Math.min(3.2, p.W / 420));
      const cnt = {};
      for (let i = 0; i < N; i++) {
        if (YR[i] > year) continue;
        const k = regionOf[T[i]]; cnt[k] = (cnt[k] || 0) + 1;
        p.ctx.globalAlpha = YR[i] > year - 3 ? 0.95 : 0.55;
        p.ctx.fillStyle = colOf(i); p.ctx.beginPath(); p.ctx.arc(p.px(i), p.py(i), r, 0, 7); p.ctx.fill();
      }
      p.ctx.globalAlpha = 1;
      pills.forEach(({ el, r: reg }) => {
        const k = regionIdx[reg.label];
        el.style.background = areaCol[k]; el.style.left = p.sx(reg.cx) + "px"; el.style.top = p.sy(reg.cy) + "px";
        el.style.opacity = (cnt[k] || 0) >= 15 ? 1 : 0;
      });
      yEl.textContent = Math.round(year);
    }
    function animate() {
      cancelAnimationFrame(raf);
      const step = () => { const d = target - year; if (Math.abs(d) < 0.3) { year = target; draw(); return; }
        year += d * 0.12; draw(); raf = requestAnimationFrame(step); };
      raf = requestAnimationFrame(step);
    }
    new ResizeObserver(() => { p.size(); draw(); }).observe(body);
    story(ms, t => { target = +t.dataset.year; animate(); });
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
  const zs = {}, zc = [], zl = [];
  H.areas.forEach(a => {
    const tops = H.topics.filter(t => t.k === a.k);
    tops.forEach((t, j) => {
      zs[t.label] = t.counts;
      const c = d3.hsl(a.colour); c.l = Math.min(0.85, Math.max(0.3, c.l + (j - (tops.length - 1) / 2) * (0.38 / Math.max(tops.length, 2))));
      zc.push(c.formatHex()); zl.push(`/themes/${t.slug}/`);
    });
  });
  C.stack(document.getElementById("zoompic"), { x: years, series: zs, normalize: true, colours: zc, links: zl, tall: true });
})();
