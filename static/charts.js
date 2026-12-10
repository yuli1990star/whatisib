// Chapter charts: line charts with highlighting, a stacked area for growth, a dumbbell for topic change.
// Each chart exposes update(hl) so scroll steps can change what is emphasised.
(() => {
  const HL = ["#4E79A7", "#F28E2B", "#59A14F"], GREY = "#C9CECB";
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
      g.append("path").attr("d", line(pts)).attr("fill", "none").attr("stroke", "transparent").attr("stroke-width", 14).style("cursor", "pointer")
        .on("mousemove", e => { const xv = d3.pointer(e, g.node())[0]; const i = d3.minIndex(xs, v => Math.abs(x(v) - xv)); const v = cfg.series[k][i];
          showTip(e, `<b>${cfg.names[k] || k}</b><br>${cfg.window ? winLabel(xs[i]) : xs[i]}: ${fmt(v)}`); paths[k].attr("stroke-width", 3.5); })
        .on("mouseleave", () => { hideTip(); update(current); });
      dots[k] = g.append("g").selectAll("circle").data(pts.filter(d => d[1] != null)).join("circle")
        .attr("cx", d => x(d[0])).attr("cy", d => y(d[1])).attr("r", 3.5).attr("stroke", "#fff").attr("stroke-width", 1.5)
        .on("mousemove", (e, d) => showTip(e, `<b>${cfg.names[k] || k}</b><br>${cfg.window ? winLabel(d[0]) : d[0]}: ${fmt(d[1])}`))
        .on("mouseleave", hideTip);
      const last = pts.filter(d => d[1] != null).pop();
      labs[k] = { y: y(last[1]), el: g.append("text").attr("class", "lab").attr("x", w + 10).text(cfg.compact ? "" : (cfg.names[k] || k)) };
    });
    // crosshair: hover anywhere in the plot to read every series at that point
    const xh = g.append("line").attr("y1", 0).attr("y2", h).attr("stroke", "#17212B").attr("stroke-dasharray", "2,3").attr("opacity", 0).style("pointer-events", "none");
    g.insert("rect", ":first-child").attr("width", w).attr("height", h).attr("fill", "transparent")
      .on("mousemove", e => {
        const xv = d3.pointer(e, g.node())[0], i = d3.minIndex(xs, v => Math.abs(x(v) - xv));
        xh.attr("x1", x(xs[i])).attr("x2", x(xs[i])).attr("opacity", 0.5);
        const yv = d3.pointer(e, g.node())[1];
        const ks = keys.filter(k => cfg.series[k][i] != null);
        if (!ks.length) return;
        const k = ks.reduce((a, b) => Math.abs(y(cfg.series[b][i]) - yv) < Math.abs(y(cfg.series[a][i]) - yv) ? b : a);
        showTip(e, `<b>${cfg.names[k] || k}</b><br>${cfg.window ? winLabel(xs[i]) : xs[i]}: ${fmt(cfg.series[k][i])}`);
      }).on("mouseleave", () => { xh.attr("opacity", 0); hideTip(); });
    // spread the visible end labels so they never overlap
    function spread(vis) {
      const order = vis.slice().sort((a, b) => labs[a].y - labs[b].y);
      let prev = -Infinity;
      order.forEach(k => { const yy = Math.max(labs[k].y, prev + 15); prev = yy; labs[k].el.attr("y", yy + 4); });
    }
    let current = cfg.hl;
    function update(hl) {
      current = hl;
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

  // ---------- stacked area (counts or shares), categorical colours, legend, highlight dims the rest ----------
  const CAT = ["#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948", "#B07AA1", "#FF9DA7", "#9C755F", "#BAB0AC"];
  window.WIB_CAT = CAT;
  function stack(svgEl, cfg, legendEl) {
    const W = cfg.tall ? 1100 : 760, H = cfg.tall ? 460 : 360, m = { t: 14, r: 16, b: 30, l: 44 };
    const w = W - m.l - m.r, h = H - m.t - m.b;
    const svg = d3.select(svgEl), g = frame(svg, W, H, m);
    const keys = Object.keys(cfg.series), xs = cfg.x;
    const rows = xs.map((xv, i) => Object.assign({ x: xv }, ...keys.map(k => ({ [k]: cfg.series[k][i] ?? 0 }))));
    const st = d3.stack().keys(keys).offset(cfg.normalize ? d3.stackOffsetExpand : d3.stackOffsetNone)(rows);
    const x = d3.scaleLinear().domain(d3.extent(xs)).range([0, w]);
    const y = d3.scaleLinear().domain([0, cfg.normalize ? 1 : d3.max(st[st.length - 1], d => d[1])]).nice().range([h, 0]);
    const yf = cfg.normalize ? d3.format(".0%") : d3.format(",");
    g.append("g").attr("class", "ax").call(d3.axisLeft(y).ticks(5).tickFormat(yf).tickSize(0)).call(s => s.select(".domain").remove()).selectAll("text").attr("dx", -6);
    g.append("g").attr("class", "ax").attr("transform", `translate(0,${h})`).call(d3.axisBottom(x).tickFormat(d3.format("d")).ticks(8).tickSize(4));
    const area = d3.area().x(d => x(d.data.x)).y0(d => y(d[0])).y1(d => y(d[1])).curve(d3.curveMonotoneX);
    const col = i => (cfg.colours && cfg.colours[i]) || CAT[i % CAT.length];
    const paths = st.map((s, i) => g.append("path").attr("d", area(s)).attr("fill", col(i)).attr("stroke", "#fff").attr("stroke-width", 1).style("cursor", "pointer"));
    let current = cfg.hl;
    paths.forEach((p, i) => p.on("mousemove", e => {
        const xv = x.invert(d3.pointer(e, g.node())[0]); const r = rows.reduce((a, b) => Math.abs(b.x - xv) < Math.abs(a.x - xv) ? b : a);
        const tot = keys.reduce((s, k) => s + r[k], 0), v = r[keys[i]];
        showTip(e, `<b>${keys[i]}</b><br>${cfg.window ? winLabel(r.x) : r.x}: ${cfg.normalize ? ((v / (tot || 1)) * 100).toFixed(1) + "% of IB papers" : v.toLocaleString("en") + " papers"}` +
          (cfg.links && cfg.links[i] ? "<br><span style=\"opacity:.75\">Click to open</span>" : ""));
        xh.attr("x1", x(r.x)).attr("x2", x(r.x)).attr("opacity", 0.6);
        paths.forEach((q, j) => q.attr("opacity", j === i ? 1 : 0.35));
      }).on("mouseleave", () => { hideTip(); xh.attr("opacity", 0); update(current); })
        .on("click", () => { if (cfg.links && cfg.links[i]) location.href = cfg.links[i]; }));
    const xh = g.append("line").attr("y1", 0).attr("y2", h).attr("stroke", "#17212B").attr("stroke-dasharray", "2,3").attr("opacity", 0).style("pointer-events", "none");
    if (legendEl) legendEl.innerHTML = cfg.areas ? cfg.areas.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("")
      : keys.map((k, i) => `<span data-k="${i}"><i style="background:${col(i)}"></i>${k}</span>`).join("");
    const fmtv = v => cfg.normalize ? (v * 100).toFixed(1) + "%" : v.toLocaleString("en");
    const marks = g.append("g").attr("opacity", 0);
    (cfg.launches || []).forEach(([yr, name]) => {
      const gx = marks.append("g").attr("transform", `translate(${x(yr)},0)`);
      gx.append("line").attr("y1", 0).attr("y2", h).attr("stroke", "#17212B").attr("stroke-dasharray", "2,3");
      gx.append("text").attr("class", "lab hl").attr("transform", "rotate(-90)").attr("x", -4).attr("y", -5).attr("text-anchor", "end").text(name);
    });
    function update(hl) {
      current = hl;
      hl = hl || [];
      const focus = hl.filter(k => keys.includes(k));
      paths.forEach((p, i) => p.transition().duration(350).attr("opacity", !focus.length || focus.includes(keys[i]) ? 1 : 0.18));
      if (legendEl && !cfg.areas) legendEl.querySelectorAll("span").forEach(sp => sp.style.opacity = !focus.length || focus.includes(keys[+sp.dataset.k]) ? 1 : 0.4);
      marks.transition().duration(350).attr("opacity", hl.includes("launches") ? 1 : 0);
    }
    update(cfg.hl);
    return { update };
  }

  // ---------- columns: one value per window ----------
  function bars(svgEl, cfg) {
    const W = 760, H = 320, m = { t: 22, r: 16, b: 30, l: 44 };
    const w = W - m.l - m.r, h = H - m.t - m.b;
    const svg = d3.select(svgEl), g = frame(svg, W, H, m);
    const key = Object.keys(cfg.series)[0], vals = cfg.series[key];
    const x = d3.scaleBand().domain(cfg.x).range([0, w]).padding(0.28);
    const y = d3.scaleLinear().domain([0, d3.max(vals)]).nice().range([h, 0]);
    g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(4).tickSize(-w).tickFormat("")).call(s => s.select(".domain").remove());
    g.append("g").attr("class", "ax").call(d3.axisLeft(y).ticks(4).tickFormat(d3.format(".0%")).tickSize(0)).call(s => s.select(".domain").remove()).selectAll("text").attr("dx", -6);
    g.append("g").attr("class", "ax").attr("transform", `translate(0,${h})`).call(d3.axisBottom(x).tickSize(0)).selectAll("text").attr("dy", "1em");
    const r = 4;
    const bar = (d, i) => { const x0 = x(cfg.x[i]), bw = x.bandwidth(), y0 = y(d), hh = h - y0;
      return `M${x0},${h}V${y0 + r}Q${x0},${y0} ${x0 + r},${y0}H${x0 + bw - r}Q${x0 + bw},${y0} ${x0 + bw},${y0 + r}V${h}Z`; };
    const bs = g.selectAll("path.b").data(vals).join("path").attr("class", "b").attr("d", (d, i) => d == null ? "" : bar(d, i)).attr("fill", cfg.colour || "#257de0")
      .on("mousemove", (e, d) => showTip(e, `<b>${cfg.window ? winLabel(cfg.x[vals.indexOf(d)]) : ""}</b><br>${key}: ${pct(d)}`)).on("mouseleave", hideTip);
    g.selectAll("text.v").data(vals).join("text").attr("class", "lab").attr("text-anchor", "middle")
      .attr("x", (d, i) => x(cfg.x[i]) + x.bandwidth() / 2).attr("y", d => y(d) - 6).text(d => d == null ? "" : pct(d));
    function update() {}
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


  // ---------- events: one row per event, a diamond at the event year, circles for the IB papers that study it ----------
  function events(svgEl, cfg, legendEl) {
    const rows = cfg.rows, W = 980, rowH = rows.length > 20 ? 21 : 24, m = { t: 30, r: 54, b: 16, l: 330 };
    svgEl.classList.add("tall");
    const H = m.t + m.b + rows.length * rowH;
    const w = W - m.l - m.r, svg = d3.select(svgEl), g = frame(svg, W, H, m);
    const cats = cfg.cats, CC = ["#E15759", "#4E79A7", "#59A14F", "#F28E2B", "#B07AA1", "#76B7B2"];
    const col = c => CC[cats.indexOf(c) % CC.length];
    const x = d3.scaleLinear().domain([cfg.y0, cfg.y1 + 1]).range([0, w]);
    const maxN = d3.max(rows, r => d3.max(Object.values(r.by_year).concat([0]))) || 1;
    const rad = d3.scaleSqrt().domain([0, maxN]).range([0, 9]);
    g.append("g").attr("class", "grid").call(d3.axisTop(x).ticks(8).tickFormat("").tickSize(-rows.length * rowH)).call(s => s.select(".domain").remove());
    g.append("g").attr("class", "ax").call(d3.axisTop(x).ticks(8).tickFormat(d3.format("d")).tickSize(0)).call(s => s.select(".domain").remove()).selectAll("text").attr("dy", "-.3em");
    const G = g.append("g").selectAll("g").data(rows).join("g").attr("transform", (r, i) => `translate(0,${i * rowH + rowH / 2})`);
    G.append("rect").attr("x", -m.l).attr("y", -rowH / 2).attr("width", W).attr("height", rowH).attr("fill", "transparent");
    G.append("line").attr("x1", 0).attr("x2", w).attr("stroke", "#E4E7E4");
    G.append("text").attr("class", "lab").attr("x", -12).attr("y", 4).attr("text-anchor", "end").text(r => r.label);
    G.filter(r => r.year >= cfg.y0).append("path").attr("d", r => `M${x(r.year + 0.5)},-7l5,7l-5,7l-5,-7z`).attr("fill", "#17212B");
    G.each(function (r) {
      d3.select(this).selectAll("circle").data(Object.entries(r.by_year)).join("circle")
        .attr("cx", d => x(+d[0] + 0.5)).attr("r", d => Math.max(2.2, rad(d[1]))).attr("fill", col(r.cat)).attr("fill-opacity", .75)
        .attr("stroke", "#fff").attr("stroke-width", 1);
    });
    G.append("text").attr("class", "lab num").attr("x", w + 10).attr("y", 4).text(r => r.n);
    G.on("mousemove", (e, r) => showTip(e, `<b>${r.label}</b> (${r.year})<br>${r.n ? `${r.n} IB paper${r.n > 1 ? "s" : ""} study it; first in ${r.first}, most in ${r.peak}.` : "No IB paper in our data studies it."}` +
        (r.ex.length ? `<br><br>${r.ex.map(t => "\u2022 " + t).join("<br>")}` : ""))).on("mouseleave", hideTip);
    g.append("text").attr("class", "lab").attr("x", w + 10).attr("y", -12).text("Papers");
    if (legendEl) legendEl.innerHTML = cats.filter(c => rows.some(r => r.cat === c)).map(c => `<span><i style="background:${col(c)}"></i>${c}</span>`).join("");
    function update(hl) {
      hl = hl || [];
      const on = r => !hl.length || hl.includes(r.cat) || hl.includes(r.label);
      G.transition().duration(350).attr("opacity", r => on(r) ? 1 : 0.22);
      G.select("text.lab").classed("hl", r => hl.length && on(r));
    }
    update(cfg.hl);
    return { update };
  }

  // ---------- ranked: the most cited papers, grouped (for example by decade), bars coloured by area ----------
  function ranked(svgEl, cfg, legendEl) {
    if (legendEl && cfg.legend) legendEl.innerHTML = cfg.legend.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("");
    const rows = cfg.rows, W = 980, rowH = 23, gap = 22, m = { t: 10, r: 60, b: 10, l: 260 };
    const groups = [...new Set(rows.map(r => r.decade))];
    let yy = 0; const pos = rows.map((r, i) => { if (i === 0 || r.decade !== rows[i - 1].decade) yy += gap; const v = yy; yy += rowH; return v; });
    const H = m.t + m.b + yy, w = W - m.l - m.r, svg = d3.select(svgEl), g = frame(svg, W, H, m);
    svgEl.classList.add("tall");
    const x = d3.scaleLinear().domain([0, d3.max(rows, r => r.n)]).range([0, w]);
    groups.forEach(d => { const i = rows.findIndex(r => r.decade === d);
      g.append("text").attr("class", "lab grp").attr("x", -m.l).attr("y", pos[i] - 6).attr("font-weight", 600).text(`Published in the ${d}`); });
    const G = g.append("g").selectAll("g").data(rows).join("g").attr("transform", (r, i) => `translate(0,${pos[i]})`).style("cursor", "pointer");
    G.append("text").attr("class", "lab").attr("x", -10).attr("y", rowH / 2 + 4).attr("text-anchor", "end").text(r => `${r.label}, ${r.journal}`);
    G.append("rect").attr("y", 4).attr("height", rowH - 8).attr("rx", 3).attr("width", r => x(r.n)).attr("fill", r => r.colour);
    G.append("text").attr("class", "lab num").attr("x", r => x(r.n) + 6).attr("y", rowH / 2 + 4).text(r => r.n.toLocaleString("en"));
    G.on("mousemove", (e, r) => showTip(e, `<b>${r.title}</b><br>${r.label}, ${r.journal}<br>Cited by ${r.n.toLocaleString("en")} IB papers on the map. Click to open.`))
      .on("mouseleave", hideTip).on("click", (e, r) => { if (r.doi) window.open(r.doi, "_blank", "noopener"); });
    function update(hl) {
      hl = hl || [];
      G.transition().duration(350).attr("opacity", r => !hl.length || hl.includes(r.decade) ? 1 : 0.2);
    }
    update(cfg.hl);
    return { update };
  }

  // ---------- diverging bars: change in share between two periods, coloured by area ----------
  function diverge(svgEl, cfg, legendEl) {
    const rows = cfg.rows, W = 980, rowH = 24, m = { t: 30, r: 70, b: 10, l: 330 };
    const H = m.t + m.b + rows.length * rowH, w = W - m.l - m.r, svg = d3.select(svgEl), g = frame(svg, W, H, m);
    svgEl.classList.add("tall");
    const ext = d3.max(rows, r => Math.abs(r.change));
    const x = d3.scaleLinear().domain([-ext, ext]).nice().range([0, w]);
    g.append("g").attr("class", "grid").call(d3.axisTop(x).ticks(6).tickSize(-rows.length * rowH).tickFormat("")).call(s => s.select(".domain").remove());
    g.append("g").attr("class", "ax").call(d3.axisTop(x).ticks(6).tickFormat(v => (v > 0 ? "+" : "") + (v * 100).toFixed(1) + " pts").tickSize(0)).call(s => s.select(".domain").remove());
    g.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", 0).attr("y2", rows.length * rowH).attr("stroke", "#17212B");
    const G = g.append("g").selectAll("g").data(rows).join("g").attr("transform", (r, i) => `translate(0,${i * rowH})`).style("cursor", "pointer");
    G.append("text").attr("class", "lab").attr("x", -12).attr("y", rowH / 2 + 4).attr("text-anchor", "end").text(r => r.label);
    G.append("rect").attr("y", 4).attr("height", rowH - 8).attr("rx", 3).attr("x", r => x(Math.min(0, r.change))).attr("width", r => Math.abs(x(r.change) - x(0))).attr("fill", r => r.colour);
    G.on("mousemove", (e, r) => showTip(e, `<b>${r.label}</b><br>${cfg.p0}: ${pct(r.early)}<br>${cfg.p1}: ${pct(r.late)}<br>Change: ${(r.change > 0 ? "+" : "") + (r.change * 100).toFixed(1)} points<br>Area: ${r.area}<br><span style="opacity:.75">Click to open the topic</span>`))
      .on("mouseleave", hideTip).on("click", (e, r) => { location.href = r.link; });
    if (legendEl && cfg.legend) legendEl.innerHTML = cfg.legend.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("");
    function update(hl) {
      const which = (hl || ["all"])[0] || "all";
      G.transition().duration(350).attr("opacity", r => which === "all" || (which === "rise") === (r.change > 0) ? 1 : 0.2);
    }
    update(cfg.hl);
    return { update };
  }
  const R = { lines, stack, dumbbell, bars, events, ranked, diverge };
  window.WIBcharts = R;

  // ---------- wire up scroll-driven sections ----------
  const data = JSON.parse(document.getElementById("chdata")?.textContent || "{}");
  document.querySelectorAll(".scrolly").forEach(sec => {
    const cfg = data[sec.dataset.key];
    if (!cfg) return;
    const trig = [...sec.querySelectorAll(".trigger")];
    const sub = sec.querySelector(".subtitle"), subP = sub.querySelector("p"), subK = sub.querySelector(".k");
    cfg.hl = JSON.parse(trig[0]?.dataset.hl || "[]");
    const chart = R[cfg.kind](sec.querySelector("svg"), cfg, sec.querySelector(".legend"));
    let cur = 0;
    const show = i => {
      if (i === cur) return; cur = i;
      sub.classList.add("swap");
      setTimeout(() => { subP.innerHTML = trig[i].dataset.text; subK.textContent = `${i + 1} / ${trig.length}`; sub.classList.remove("swap"); }, 160);
      chart.update(JSON.parse(trig[i].dataset.hl || "[]"));
    };
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) show(trig.indexOf(e.target)); }),
      { rootMargin: "-50% 0px -50% 0px" });
    trig.forEach(t => io.observe(t));
  });
})();
