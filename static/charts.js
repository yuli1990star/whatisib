// Chapter charts: line charts with highlighting, a stacked area for growth, a dumbbell for topic change.
// Each chart exposes update(hl) so scroll steps can change what is emphasised.
(() => {
  const HL = ["#2F6DB5", "#B7701B", "#169C83"], GREY = "#BFC5C1";
  const tip = document.getElementById("tipbox");
  const showTip = (e, html) => { tip.innerHTML = html; tip.style.display = "block";
    const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8), y = Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8);
    tip.style.left = x + "px"; tip.style.top = y + "px"; };
  const hideTip = () => { tip.style.display = "none"; };
  const pct = v => v == null ? "" : (v * 100).toFixed(v < 0.1 ? 1 : 0) + "%";
  const dec = v => v == null ? "" : v.toFixed(3);
  const winLabel = w => `${w} to ${w + 4}`;

  function frame(svg, W, H, m) {
    svg.attr("viewBox", `0 0 ${W} ${H}`).attr("class", "chart");
    return svg.append("g").attr("transform", `translate(${m.l},${m.t})`);
  }

  // ---------- multi-line with highlight and direct end labels ----------
  function lines(svgEl, cfg) {
    const W = cfg.compact ? 360 : 760, H = cfg.compact ? 220 : 380, m = { t: 14, r: cfg.compact ? 16 : 190, b: 30, l: 48 };
    const w = W - m.l - m.r, h = H - m.t - m.b;
    const svg = d3.select(svgEl), g = frame(svg, W, H, m);
    const keys = Object.keys(cfg.series), xs = cfg.x;
    const fmt = cfg.fmt === "pct" ? pct : dec;
    const all = keys.flatMap(k => cfg.series[k]).filter(v => v != null);
    let lo = d3.min(all), hi = d3.max(all);
    if (cfg.fmt === "pct") lo = 0; else { const pad = (hi - lo) * 0.08; lo -= pad; hi += pad; }
    if (cfg.ymax != null) hi = cfg.ymax;
    const x = d3.scalePoint().domain(xs).range([0, w]);
    const y = d3.scaleLinear().domain([lo, hi]).nice().range([h, 0]);
    g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(5).tickSize(-w).tickFormat("")).call(s => s.select(".domain").remove());
    g.append("g").attr("class", "ax").call(d3.axisLeft(y).ticks(5).tickFormat(cfg.fmt === "pct" ? d3.format(".0%") : d3.format(".2f")).tickSize(0)).call(s => s.select(".domain").remove()).selectAll("text").attr("dx", -6);
    g.append("g").attr("class", "ax").attr("transform", `translate(0,${h})`).call(d3.axisBottom(x).tickFormat((v, i) => cfg.compact && i % 3 ? "" : String(v)).tickSize(4));
    const line = d3.line().defined(d => d[1] != null).x(d => x(d[0])).y(d => y(d[1])).curve(d3.curveMonotoneX);
    const paths = {}, dots = {}, labs = {};
    keys.forEach(k => {
      const pts = xs.map((v, i) => [v, cfg.series[k][i]]);
      paths[k] = g.append("path").attr("fill", "none").attr("stroke-linejoin", "round").attr("d", line(pts));
      dots[k] = g.append("g").selectAll("circle").data(pts.filter(d => d[1] != null)).join("circle")
        .attr("cx", d => x(d[0])).attr("cy", d => y(d[1])).attr("r", 3.5).attr("stroke", "#fff").attr("stroke-width", 1.5)
        .on("mousemove", (e, d) => showTip(e, `<b>${cfg.names[k] || k}</b><br>${cfg.window ? winLabel(d[0]) : d[0]}: ${fmt(d[1])}`))
        .on("mouseleave", hideTip);
      const last = pts.filter(d => d[1] != null).pop();
      labs[k] = { y: y(last[1]), el: g.append("text").attr("class", "lab").attr("x", w + 10).text(cfg.compact ? "" : (cfg.names[k] || k)) };
    });
    // spread the visible end labels so they never overlap
    function spread(vis) {
      const order = vis.slice().sort((a, b) => labs[a].y - labs[b].y);
      let prev = -Infinity;
      order.forEach(k => { const yy = Math.max(labs[k].y, prev + 15); prev = yy; labs[k].el.attr("y", yy + 4); });
    }
    function update(hl) {
      hl = (hl || []).filter(k => keys.includes(k));
      const few = keys.length <= 3;
      const col = k => hl.includes(k) ? HL[hl.indexOf(k) % HL.length] : (!hl.length && few ? HL[keys.indexOf(k)] : GREY);
      const vis = cfg.labelAll === false ? hl : keys;
      keys.forEach(k => {
        const on = hl.includes(k);
        paths[k].transition().duration(350).attr("stroke", col(k)).attr("stroke-width", on ? 3 : (few ? 2.2 : 1.4));
        dots[k].transition().duration(350).attr("fill", col(k)).attr("r", on ? 4 : (few ? 3 : 0));
        labs[k].el.classed("hl", on).attr("display", vis.includes(k) ? null : "none");
        if (on) paths[k].raise();
      });
      hl.forEach(k => dots[k].raise());
      spread(vis);
    }
    update(cfg.hl);
    return { update };
  }

  // ---------- stacked area for yearly growth ----------
  function stack(svgEl, cfg) {
    const W = 760, H = 360, m = { t: 14, r: 150, b: 30, l: 44 };
    const w = W - m.l - m.r, h = H - m.t - m.b;
    const svg = d3.select(svgEl), g = frame(svg, W, H, m);
    const keys = Object.keys(cfg.series);
    const rows = cfg.years.map((yv, i) => Object.assign({ year: yv }, ...keys.map(k => ({ [k]: cfg.series[k][i] }))))
      .filter(r => r.year < cfg.partial);
    const st = d3.stack().keys(keys)(rows);
    const x = d3.scaleLinear().domain(d3.extent(rows, r => r.year)).range([0, w]);
    const y = d3.scaleLinear().domain([0, d3.max(st[st.length - 1], d => d[1])]).nice().range([h, 0]);
    g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(5).tickSize(-w).tickFormat("")).call(s => s.select(".domain").remove());
    g.append("g").attr("class", "ax").call(d3.axisLeft(y).ticks(5).tickSize(0)).call(s => s.select(".domain").remove()).selectAll("text").attr("dx", -6);
    g.append("g").attr("class", "ax").attr("transform", `translate(0,${h})`).call(d3.axisBottom(x).tickFormat(d3.format("d")).ticks(8).tickSize(4));
    const area = d3.area().x(d => x(d.data.year)).y0(d => y(d[0])).y1(d => y(d[1])).curve(d3.curveMonotoneX);
    const fills = ["#2F6DB5", "#B7701B"];
    const paths = st.map((s, i) => g.append("path").attr("d", area(s)).attr("fill", fills[i]).attr("stroke", "#fff").attr("stroke-width", 1));
    st.forEach((s, i) => { const d = s[s.length - 1]; g.append("text").attr("class", "lab hl").attr("x", w + 10).attr("y", y((d[0] + d[1]) / 2) + 4).text(keys[i]); });
    const hit = g.append("rect").attr("width", w).attr("height", h).attr("fill", "transparent");
    hit.on("mousemove", e => { const yr = Math.round(x.invert(d3.pointer(e)[0])); const r = rows.find(r => r.year === yr); if (!r) return;
      showTip(e, `<b>${yr}</b><br>${keys.map(k => `${k}: ${r[k]}`).join("<br>")}`); }).on("mouseleave", hideTip);
    const marks = g.append("g");
    (cfg.launches || []).forEach(([yr, name]) => {
      const gx = marks.append("g").attr("transform", `translate(${x(yr)},0)`);
      gx.append("line").attr("y1", 0).attr("y2", h).attr("stroke", "#17212B").attr("stroke-dasharray", "2,3");
      gx.append("text").attr("class", "lab").attr("transform", "rotate(-90)").attr("x", -4).attr("y", -4).attr("text-anchor", "end").text(name);
    });
    function update(hl) {
      hl = hl || [];
      paths.forEach((p, i) => p.transition().duration(350).attr("opacity", !hl.length || hl.includes(keys[i]) ? 1 : 0.25));
      marks.transition().duration(350).attr("opacity", hl.includes("launches") ? 1 : 0);
    }
    update(cfg.hl);
    return { update };
  }

  // ---------- dumbbell: early vs late share for selected topics ----------
  function dumbbell(svgEl, cfg) {
    const rows = cfg.rows, W = 760, rowH = 26, m = { t: 26, r: 30, b: 28, l: 300 };
    const H = m.t + m.b + rows.length * rowH + 14;
    const w = W - m.l - m.r, svg = d3.select(svgEl), g = frame(svg, W, H, m);
    const x = d3.scaleLinear().domain([0, d3.max(rows, r => Math.max(r.early, r.late))]).nice().range([0, w]);
    g.append("g").attr("class", "grid").call(d3.axisTop(x).ticks(5).tickSize(-(rows.length * rowH + 14)).tickFormat("")).call(s => s.select(".domain").remove());
    g.append("g").attr("class", "ax").call(d3.axisTop(x).ticks(5).tickFormat(d3.format(".0%")).tickSize(0)).call(s => s.select(".domain").remove());
    const yy = (i, r) => i * rowH + (r.kind === "rise" ? 14 : 0) + rowH / 2;
    const G = g.append("g").selectAll("g").data(rows).join("g").attr("transform", (r, i) => `translate(0,${yy(i, r)})`);
    G.append("text").attr("class", "lab").attr("x", -12).attr("y", 4).attr("text-anchor", "end").text(r => r.label);
    G.append("line").attr("x1", r => x(r.early)).attr("x2", r => x(r.late)).attr("stroke-width", 2.5);
    G.append("circle").attr("cx", r => x(r.early)).attr("r", 5).attr("fill", "#fff").attr("stroke", "#8A938F").attr("stroke-width", 2);
    G.append("circle").attr("class", "late").attr("cx", r => x(r.late)).attr("r", 6);
    G.on("mousemove", (e, r) => showTip(e, `<b>${r.label}</b><br>1995 to 2004: ${pct(r.early)}<br>2015 to 2024: ${pct(r.late)}`)).on("mouseleave", hideTip);
    const key = g.append("g").attr("transform", `translate(0,${rows.length * rowH + 34})`).attr("class", "lab");
    key.append("circle").attr("cx", 4).attr("cy", -4).attr("r", 5).attr("fill", "#fff").attr("stroke", "#8A938F").attr("stroke-width", 2);
    key.append("text").attr("x", 14).text("1995 to 2004");
    key.append("circle").attr("cx", 120).attr("cy", -4).attr("r", 6).attr("fill", "#17212B");
    key.append("text").attr("x", 132).text("2015 to 2024");
    svg.attr("viewBox", `0 0 ${W} ${H + 20}`);
    function update(hl) {
      const which = (hl || ["all"])[0];
      G.transition().duration(350).attr("opacity", r => which === "all" || r.kind === which ? 1 : 0.25);
      G.select("line").attr("stroke", r => r.kind === "rise" ? HL[0] : HL[1]);
      G.select("circle.late").attr("fill", r => r.kind === "rise" ? HL[0] : HL[1]);
      G.select("text").classed("hl", r => which !== "all" && r.kind === which);
    }
    update(cfg.hl);
    return { update };
  }

  const R = { lines, stack, dumbbell };
  window.WIBcharts = R;

  // ---------- wire up scroll-driven sections ----------
  const data = JSON.parse(document.getElementById("chdata")?.textContent || "{}");
  document.querySelectorAll(".scrolly").forEach(sec => {
    const cfg = data[sec.dataset.key];
    if (!cfg) return;
    const steps = [...sec.querySelectorAll(".step")];
    cfg.hl = JSON.parse(steps[0]?.dataset.hl || "[]");
    const chart = R[cfg.kind](sec.querySelector("svg"), cfg);
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return;
      steps.forEach(s => s.classList.toggle("on", s === e.target));
      chart.update(JSON.parse(e.target.dataset.hl || "[]"));
    }), { rootMargin: "-45% 0px -45% 0px" });
    steps.forEach(s => io.observe(s));
  });
})();
