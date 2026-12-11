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
    const wide = cfg.pick || cfg.wideLabels, W = cfg.compact ? 360 : wide ? 880 : 760, H = cfg.compact ? 220 : 380, m = { t: 14, r: cfg.compact ? 16 : wide ? 280 : 190, b: 30, l: 48 };
    const w = W - m.l - m.r, h = H - m.t - m.b;
    const svg = d3.select(svgEl), g = frame(svg, W, H, m);
    const keys = Object.keys(cfg.series), xs = cfg.x;
    const fmt = cfg.fmt === "pct" ? pct : cfg.fmt === "int" ? (v => v == null ? "" : (v < 10 ? v.toFixed(1) : Math.round(v).toLocaleString("en")) + " papers") : dec;
    const all = keys.flatMap(k => cfg.series[k]).filter(v => v != null);
    let lo = d3.min(all), hi = d3.max(all);
    if (cfg.fmt === "pct" || cfg.fmt === "int") lo = 0; else { const pad = (hi - lo) * 0.08; lo -= pad; hi += pad; }
    if (cfg.ymax != null) hi = cfg.ymax;
    const x = d3.scalePoint().domain(xs).range([0, w]);
    const y = d3.scaleLinear().domain([lo, hi]).nice().range([h, 0]);
    g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(5).tickSize(-w).tickFormat("")).call(s => s.select(".domain").remove());
    g.append("g").attr("class", "ax").call(d3.axisLeft(y).ticks(5).tickFormat(cfg.fmt === "pct" ? d3.format(".0%") : cfg.fmt === "int" ? d3.format(",") : d3.format(".2f")).tickSize(0)).call(s => s.select(".domain").remove()).selectAll("text").attr("dx", -6);
    g.append("g").attr("class", "ax").attr("transform", `translate(0,${h})`).call(d3.axisBottom(x).tickFormat((v, i) => (cfg.compact && i % 3) || (cfg.tickEvery && v % cfg.tickEvery) ? "" : String(v)).tickSize(4));
    if (cfg.area && keys.length === 1) {
      const k0 = keys[0], pts0 = xs.map((v, i) => [v, cfg.series[k0][i]]).filter(d => d[1] != null);
      g.append("path").attr("d", d3.area().x(d => x(d[0])).y0(h).y1(d => y(d[1])).curve(d3.curveMonotoneX)(pts0)).attr("fill", HL[0]).attr("opacity", .15);
    }
    const line = d3.line().defined(d => d[1] != null).x(d => x(d[0])).y(d => y(d[1])).curve(d3.curveMonotoneX);
    const paths = {}, dots = {}, labs = {};
    keys.forEach(k => {
      const pts = xs.map((v, i) => [v, cfg.series[k][i]]);
      paths[k] = g.append("path").attr("fill", "none").attr("stroke-linejoin", "round").attr("d", line(pts));
      g.append("path").attr("d", line(pts)).attr("fill", "none").attr("stroke", "transparent").attr("stroke-width", 14).style("cursor", "pointer")
        .on("mousemove", e => { const xv = d3.pointer(e, g.node())[0]; const i = d3.minIndex(xs, v => Math.abs(x(v) - xv)); const v = cfg.series[k][i];
          showTip(e, `<b>${cfg.names[k] || k}</b><br>${cfg.window ? winLabel(xs[i]) : xs[i]}: ${fmt(v)}`); hoverLine(k); })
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
        hoverLine(k);
      }).on("mouseleave", () => { xh.attr("opacity", 0); hideTip(); update(current); });
    // only the line under the pointer is emphasised; every other line fades
    const KC = k => cfg.colours && cfg.colours[k] ? cfg.colours[k] : HL[0];
    function hoverLine(k) {
      keys.forEach(q => { paths[q].interrupt().attr("stroke", q === k ? KC(k) : GREY).attr("stroke-width", q === k ? 3.2 : 1.2).attr("opacity", q === k ? 1 : 0.5);
        dots[q].interrupt().attr("r", q === k ? 4 : 0).attr("fill", KC(k)); labs[q].el.classed("hl", q === k).attr("display", q === k || (cfg.labelAll !== false) ? null : "none"); });
      paths[k].raise();
    }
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
      const col = k => cfg.colours ? (hl.includes(k) || !hl.length ? KC(k) : GREY)
        : hl.includes(k) ? HL[hl.indexOf(k) % HL.length] : (!hl.length && few ? HL[keys.indexOf(k)] : GREY);
      const vis = cfg.labelAll === false ? hl : keys;
      keys.forEach(k => {
        const on = hl.includes(k);
        paths[k].transition().duration(350).attr("stroke", col(k)).attr("stroke-width", on ? 3 : (few ? 2.2 : 1.4)).attr("opacity", 1);
        dots[k].transition().duration(350).attr("fill", col(k)).attr("r", on ? 4 : (few ? 3 : 0));
        labs[k].el.classed("hl", on).attr("display", vis.includes(k) ? null : "none");
        if (on) paths[k].raise();
      });
      hl.forEach(k => dots[k].raise());
      spread(vis);
      if (pickEl) pickEl.querySelectorAll("button").forEach(b => b.setAttribute("aria-pressed", hl.includes(b.dataset.k)));
    }
    // a row of buttons, one per series: click to show or hide a line in colour
    let pickEl = null;
    if (cfg.pick) {
      const old = svgEl.parentNode.querySelector(".pick"); if (old) old.remove();
      pickEl = document.createElement("div"); pickEl.className = "pick";
      pickEl.innerHTML = keys.map(k => `<button data-k="${k}" aria-pressed="false"><i style="background:${KC(k)}"></i>${cfg.names[k] || k}</button>`).join("");
      svgEl.after(pickEl);
      pickEl.querySelectorAll("button").forEach(b => b.addEventListener("click", () => {
        const k = b.dataset.k, cur = (current || []).filter(q => keys.includes(q));
        update(cur.includes(k) ? cur.filter(q => q !== k) : cur.concat([k]));
      }));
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
    const yf = cfg.normalize || cfg.pct ? d3.format(".0%") : d3.format(",");
    g.append("g").attr("class", "ax").call(d3.axisLeft(y).ticks(5).tickFormat(yf).tickSize(0)).call(s => s.select(".domain").remove()).selectAll("text").attr("dx", -6);
    g.append("g").attr("class", "ax").attr("transform", `translate(0,${h})`).call(d3.axisBottom(x).tickFormat(d3.format("d")).ticks(8).tickSize(4));
    const area = d3.area().x(d => x(d.data.x)).y0(d => y(d[0])).y1(d => y(d[1])).curve(d3.curveMonotoneX);
    const col = i => (cfg.colours && cfg.colours[i]) || CAT[i % CAT.length];
    const paths = st.map((s, i) => g.append("path").attr("d", area(s)).attr("fill", col(i)).attr("stroke", "#fff").attr("stroke-width", 1).style("cursor", "pointer"));
    let current = cfg.hl;
    paths.forEach((p, i) => p.on("mousemove", e => {
        const xv = x.invert(d3.pointer(e, g.node())[0]); const r = rows.reduce((a, b) => Math.abs(b.x - xv) < Math.abs(a.x - xv) ? b : a);
        const tot = keys.reduce((s, k) => s + r[k], 0), v = r[keys[i]];
        showTip(e, `<b>${keys[i]}</b><br>${cfg.window ? winLabel(r.x) : r.x}: ${cfg.normalize ? ((v / (tot || 1)) * 100).toFixed(1) + "% of IB papers" : cfg.pct ? (v * 100).toFixed(1) + "% of IB papers" : Math.round(v).toLocaleString("en") + " papers"}` +
          (cfg.links && cfg.links[i] ? "<br><span style=\"opacity:.75\">Click to open</span>" : ""));
        xh.attr("x1", x(r.x)).attr("x2", x(r.x)).attr("opacity", 0.6);
        paths.forEach((q, j) => q.interrupt().attr("opacity", j === i ? 1 : 0.15));
        if (legendEl && !cfg.areas) legendEl.querySelectorAll("span").forEach(sp => sp.style.opacity = +sp.dataset.k === i ? 1 : 0.35);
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
      hl = (hl || []).flatMap(k => cfg.hlGroups && cfg.hlGroups[k] ? cfg.hlGroups[k] : [k]);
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
    const yy = (i, r) => i * rowH + (!cfg.single && r.kind === "rise" ? 14 : 0) + rowH / 2;
    const G = g.append("g").selectAll("g").data(rows).join("g").attr("transform", (r, i) => `translate(0,${yy(i, r)})`);
    G.append("text").attr("class", "lab").attr("x", -12).attr("y", 4).attr("text-anchor", "end").text(r => r.label);
    G.append("line").attr("x1", r => x(r.early)).attr("x2", r => x(r.late)).attr("stroke-width", 2.5);
    G.append("circle").attr("cx", r => x(r.early)).attr("r", 5).attr("fill", "#fff").attr("stroke", "#8A938F").attr("stroke-width", 2);
    G.append("circle").attr("class", "late").attr("cx", r => x(r.late)).attr("r", 6);
    const p0 = cfg.p0 || "1995 to 2004", p1 = cfg.p1 || "2015 to 2024";
    G.on("mousemove", (e, r) => showTip(e, `<b>${r.label}</b><br>${p0}: ${pct(r.early)}<br>${p1}: ${pct(r.late)}`)).on("mouseleave", hideTip);
    const key = g.append("g").attr("transform", `translate(0,${rows.length * rowH + 34})`).attr("class", "lab");
    key.append("circle").attr("cx", 4).attr("cy", -4).attr("r", 5).attr("fill", "#fff").attr("stroke", "#8A938F").attr("stroke-width", 2);
    key.append("text").attr("x", 14).text(p0);
    key.append("circle").attr("cx", 120).attr("cy", -4).attr("r", 6).attr("fill", "#17212B");
    key.append("text").attr("x", 132).text(p1);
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
    // each decade is a block with its own heading band; each paper has a bar (all IB citations) and a line (IB citations per year)
    const rows = cfg.rows, W = 1000, rowH = 27, head = 36, m = { t: 30, r: 70, b: 26, l: 280 };
    const groups = [...new Set(rows.map(r => r.decade))];
    // three columns: citations from IB papers, citations from everything else, and IB citations per year
    const SPW = 170, gapS = 22, w = W - m.l - m.r, colW = (w - SPW - gapS * 2 - 100) / 2, bw = colW;
    const ox = colW + 50 + gapS;
    let yy = 0; const pos = [], gpos = {};
    rows.forEach((r, i) => { if (i === 0 || r.decade !== rows[i - 1].decade) { yy += i ? 14 : 0; gpos[r.decade] = yy; yy += head; } pos.push(yy); yy += rowH; });
    const H = m.t + m.b + yy, svg = d3.select(svgEl), g = frame(svg, W, H, m);
    svgEl.classList.add("tall");
    const x = d3.scaleLinear().domain([0, d3.max(rows, r => r.n)]).range([0, bw]);
    const sx0 = ox + colW + 50 + gapS, yrs = d3.range(cfg.y0, cfg.y1 + 1);
    const sx = d3.scaleLinear().domain([cfg.y0, cfg.y1]).range([sx0, sx0 + SPW]);
    const xo = d3.scaleLinear().domain([0, d3.max(rows, r => Math.max(0, r.total - r.n)) || 1]).range([0, colW]);
    g.append("text").attr("class", "lab").attr("x", 0).attr("y", -14).attr("font-weight", 600).style("font-size", "13px").text("Cited by IB papers");
    g.append("text").attr("class", "lab").attr("x", ox).attr("y", -14).attr("font-weight", 600).style("font-size", "13px").text("Cited by other works");
    g.append("text").attr("class", "lab").attr("x", sx0).attr("y", -14).attr("font-weight", 600).style("font-size", "13px").text("IB citations per year");
    const GH = g.append("g").selectAll("g").data(groups).join("g").attr("transform", d => `translate(0,${gpos[d]})`);
    GH.append("rect").attr("x", -m.l).attr("width", W - m.r).attr("y", 4).attr("height", head - 10).attr("fill", "#EEF1EF").attr("rx", 3);
    GH.append("text").attr("x", -m.l + 12).attr("y", head / 2 + 4).attr("class", "grp").style("font-size", "16px").attr("font-weight", 700).attr("fill", "#17212B").text(d => `Published in the ${d}`);
    const G = g.append("g").selectAll("g").data(rows).join("g").attr("transform", (r, i) => `translate(0,${pos[i]})`).style("cursor", "pointer");
    G.append("rect").attr("x", -m.l).attr("width", W - m.r).attr("height", rowH).attr("fill", "transparent");
    G.append("text").attr("class", "lab").attr("x", -10).attr("y", rowH / 2 + 5).attr("text-anchor", "end").style("font-size", "14px").text(r => `${r.label}, ${r.journal}`);
    G.append("rect").attr("y", 6).attr("height", rowH - 12).attr("rx", 3).attr("width", r => x(r.n)).attr("fill", r => r.colour);
    G.append("text").attr("class", "lab num").attr("x", r => x(r.n) + 6).attr("y", rowH / 2 + 5).style("font-size", "13px").text(r => r.n.toLocaleString("en"));
    G.append("rect").attr("x", ox).attr("y", 6).attr("height", rowH - 12).attr("rx", 3).attr("width", r => xo(Math.max(0, r.total - r.n))).attr("fill", r => r.colour).attr("opacity", .35);
    G.append("text").attr("class", "lab num").attr("x", r => ox + xo(Math.max(0, r.total - r.n)) + 6).attr("y", rowH / 2 + 5).style("font-size", "13px").text(r => Math.max(0, r.total - r.n).toLocaleString("en"));
    G.append("line").attr("x1", sx0).attr("x2", sx0 + SPW).attr("y1", rowH - 3.5).attr("y2", rowH - 3.5).attr("stroke", "#D5DAD7");
    G.each(function (r) {
      // three-year rolling average, from the year of publication
      const sm = r.by.map((v, i) => { const z = [i - 1, i, i + 1].filter(q => q >= 0 && q < r.by.length && yrs[q] >= r.year); return d3.mean(z, q => r.by[q]); });
      const mx = d3.max(sm) || 1, sy = d3.scaleLinear().domain([0, mx]).range([rowH - 4, 3]);
      const pts = sm.map((v, i) => [yrs[i], v]).filter(d => d[0] >= r.year && d[1] != null);
      const sel = d3.select(this);
      sel.append("path").attr("d", d3.area().x(d => sx(d[0])).y0(rowH - 4).y1(d => sy(d[1])).curve(d3.curveMonotoneX)(pts)).attr("fill", r.colour).attr("opacity", .22);
      sel.append("path").attr("d", d3.line().x(d => sx(d[0])).y(d => sy(d[1])).curve(d3.curveMonotoneX)(pts)).attr("fill", "none").attr("stroke", r.colour).attr("stroke-width", 1.6);
      const pk = pts.reduce((a, b) => b[1] > a[1] ? b : a, pts[0] || [0, 0]);
      sel.append("text").attr("class", "lab num").attr("x", sx0 + SPW + 8).attr("y", rowH / 2 + 4).style("font-size", "12px").attr("fill", "#5B6670").text(pk[1] ? `peak ${pk[0]}` : "");
    });
    G.on("mousemove", (e, r) => {
        const xv = d3.pointer(e, g.node())[0];
        let extra = "";
        if (xv >= sx0 - 4 && xv <= sx0 + SPW + 4) { const yv = Math.round(sx.invert(Math.max(sx0, Math.min(sx0 + SPW, xv)))); extra = `<br>${yv}: cited by ${r.by[yv - cfg.y0] || 0} IB papers`; }
        showTip(e, `<b>${r.title}</b><br>${r.label}, ${r.journal}<br>Cited by ${r.n.toLocaleString("en")} IB papers on the map and ${Math.max(0, r.total - r.n).toLocaleString("en")} other works${extra}<br><span style="opacity:.75">Click to open the paper</span>`); })
      .on("mouseleave", hideTip).on("click", (e, r) => { if (r.doi) window.open(r.doi, "_blank", "noopener"); });
    g.append("g").attr("class", "ax").attr("transform", `translate(0,${yy + 4})`).call(d3.axisBottom(sx).tickValues([cfg.y0, 1990, 2005, cfg.y1]).tickFormat(d3.format("d")).tickSize(3));
    function update(hl) {
      hl = hl || [];
      G.transition().duration(350).attr("opacity", r => !hl.length || hl.includes(r.decade) ? 1 : 0.2);
      GH.transition().duration(350).attr("opacity", d => !hl.length || hl.includes(d) ? 1 : 0.35);
    }
    update(cfg.hl);
    return { update };
  }

  // ---------- diverging bars: change in share between two periods, coloured by area ----------
  // readers choose the two periods; the chart shows the topics whose share changed most between them, or all topics
  function diverge(svgEl, cfg, legendEl) {
    if (cfg.byYear && !svgEl._dv && !cfg.state) {
      const st = svgEl._dv = { a: cfg.a.slice(), b: cfg.b.slice(), all: false };
      const head = (svgEl.closest(".graphic") || svgEl.closest("section")).querySelector(".head") || svgEl.parentElement;
      const opts = [];
      for (let y = 1975; y <= 2015; y += 5) opts.push([y, y + 9]);
      for (let y = 1975; y <= 2020; y += 5) opts.push([y, y + 4]);
      opts.sort((p, q) => p[0] - q[0] || p[1] - q[1]);
      const sel = (id, v) => `<select id="${id}">${opts.map(o => `<option value="${o[0]}-${o[1]}"${o[0] === v[0] && o[1] === v[1] ? " selected" : ""}>${o[0]} to ${o[1]}</option>`).join("")}</select>`;
      const d = document.createElement("div"); d.className = "dvctl";
      d.innerHTML = `<label>Compare ${sel("dva", st.a)}</label><label>with ${sel("dvb", st.b)}</label>` +
        `<button class="dvall" data-v="all" type="button">See all 50 topics</button>`;
      head.append(d);
      const redraw = () => { svgEl.innerHTML = ""; diverge(svgEl, cfg, legendEl); };
      d.querySelector("#dva").onchange = e => { st.a = e.target.value.split("-").map(Number); redraw(); };
      d.querySelector("#dvb").onchange = e => { st.b = e.target.value.split("-").map(Number); redraw(); };
      // "All topics" opens a large view of all 50 topics over the page; the chart in the story keeps the largest changes
      d.querySelector('button[data-v="all"]').onclick = () => {
        const ov = document.createElement("div"); ov.className = "dvmodal"; ov.setAttribute("role", "dialog"); ov.setAttribute("aria-modal", "true");
        ov.innerHTML = `<div class="dvbox"><div class="dvhead"><b>Change in share of IB papers, ${st.a[0]} to ${st.a[1]} compared with ${st.b[0]} to ${st.b[1]}: all 50 topics</b>` +
          `<button class="dvclose" aria-label="Close">Close</button></div><div class="legend dvleg"></div><svg class="dvbig" role="img" aria-label="All 50 topics"></svg></div>`;
        document.body.append(ov); document.body.style.overflow = "hidden";
        const close = () => { ov.remove(); document.body.style.overflow = ""; document.removeEventListener("keydown", esc_); };
        const esc_ = e => { if (e.key === "Escape") close(); };
        ov.querySelector(".dvclose").onclick = close; ov.addEventListener("click", e => { if (e.target === ov) close(); }); document.addEventListener("keydown", esc_);
        diverge(ov.querySelector("svg"), Object.assign({}, cfg, { state: { a: st.a, b: st.b, all: true }, big: true, hl: ["all"] }), ov.querySelector(".dvleg"));
        ov.querySelector(".dvclose").focus();
      };
    }
    if (cfg.byYear) {
      const st = cfg.state || svgEl._dv, B = cfg.byYear, idx = p => B.years.map((y, i) => y >= p[0] && y <= p[1] ? i : -1).filter(i => i >= 0);
      const ia = idx(st.a), ib = idx(st.b), ta = d3.sum(ia, i => B.tot[i]), tb = d3.sum(ib, i => B.tot[i]);
      let rs = B.topics.map(t => { const e = d3.sum(ia, i => t.c[i]) / (ta || 1), l = d3.sum(ib, i => t.c[i]) / (tb || 1); return Object.assign({}, t, { early: e, late: l, change: l - e }); });
      rs.sort((p, q) => p.change - q.change);
      if (!st.all) rs = rs.slice(0, 10).concat(rs.slice(-10));
      cfg = Object.assign({}, cfg, { rows: rs, p0: `${st.a[0]} to ${st.a[1]}`, p1: `${st.b[0]} to ${st.b[1]}` });
      const t = cfg.state ? null : (svgEl.closest(".graphic") || svgEl.closest("section")); const hb = t && t.querySelector(".head b");
      if (hb) hb.textContent = `Change in share of IB papers, ${cfg.p0} compared with ${cfg.p1}`;
    }
    const rows = cfg.rows, W = 980, rowH = cfg.big ? 26 : 24, m = { t: 30, r: 70, b: 10, l: cfg.big ? 400 : 330 };
    const H = m.t + m.b + rows.length * rowH, w = W - m.l - m.r, svg = d3.select(svgEl), g = frame(svg, W, H, m);
    svgEl.classList.add("tall");
    const ext = d3.max(rows, r => Math.abs(r.change));
    const x = d3.scaleLinear().domain([-ext, ext]).nice().range([0, w]);
    g.append("g").attr("class", "grid").call(d3.axisTop(x).ticks(6).tickSize(-rows.length * rowH).tickFormat("")).call(s => s.select(".domain").remove());
    g.append("g").attr("class", "ax").call(d3.axisTop(x).ticks(6).tickFormat(v => (v > 0 ? "+" : "") + (v * 100).toFixed(1) + " pts").tickSize(0)).call(s => s.select(".domain").remove());
    g.append("line").attr("x1", x(0)).attr("x2", x(0)).attr("y1", 0).attr("y2", rows.length * rowH).attr("stroke", "#17212B");
    const G = g.append("g").selectAll("g").data(rows).join("g").attr("transform", (r, i) => `translate(0,${i * rowH})`).style("cursor", "pointer");
    G.append("text").attr("class", "lab").attr("x", -12).attr("y", rowH / 2 + 4).attr("text-anchor", "end").style("font-size", cfg.big ? "14px" : null).text(r => r.label);
    if (cfg.big) G.append("text").attr("class", "lab num").attr("x", r => r.change < 0 ? x(r.change) - 6 : x(r.change) + 6).attr("y", rowH / 2 + 4)
      .attr("text-anchor", r => r.change < 0 ? "end" : "start").style("font-size", "12px").attr("fill", "#5B6670").text(r => (r.change > 0 ? "+" : "") + (r.change * 100).toFixed(1));
    G.append("rect").attr("y", 4).attr("height", rowH - 8).attr("rx", 3).attr("x", r => x(Math.min(0, r.change))).attr("width", r => Math.abs(x(r.change) - x(0))).attr("fill", r => r.colour);
    G.on("mousemove", (e, r) => showTip(e, `<b>${r.label}</b><br>${cfg.p0}: ${pct(r.early)}<br>${cfg.p1}: ${pct(r.late)}<br>Change: ${(r.change > 0 ? "+" : "") + (r.change * 100).toFixed(1)} points<br>Area: ${r.area}<br><span style="opacity:.75">Click to open the topic</span>`))
      .on("mouseleave", hideTip).on("click", (e, r) => { location.href = r.link; });
    if (legendEl && cfg.legend) legendEl.innerHTML = cfg.legend.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("");
    function update(hl) {
      if (hl !== undefined) svgEl._dvHl = hl;
      const which = (svgEl._dvHl || ["all"])[0] || "all";
      G.transition().duration(350).attr("opacity", r => which === "all" || (which === "rise") === (r.change > 0) ? 1 : 0.2);
    }
    svgEl._dvUpdate = update;
    update(svgEl._dvHl === undefined ? cfg.hl : undefined);
    return { update: hl => svgEl._dvUpdate(hl) };
  }

  // ---------- chord: citations between areas; hover an area to see only its flows ----------
  function chordChart(svgEl, cfg, legendEl) {
    const W = 1000, H = 600, R = 225, svg = d3.select(svgEl);
    svg.attr("viewBox", `0 0 ${W} ${H}`).attr("class", "chart"); svgEl.classList.add("tall");
    const g = svg.append("g").attr("transform", `translate(${W / 2},${H / 2})`);
    const ch = d3.chord().padAngle(0.03).sortSubgroups(d3.descending)(cfg.matrix);
    const arc = d3.arc().innerRadius(R).outerRadius(R + 18), rib = d3.ribbon().radius(R - 2);
    const n = cfg.names.length, out = cfg.matrix.map(r => d3.sum(r)), inn = cfg.names.map((_, j) => d3.sum(cfg.matrix, r => r[j]));
    const ribbons = g.append("g").selectAll("path").data(ch).join("path").attr("d", rib)
      .attr("fill", d => cfg.colours[d.source.index]).attr("fill-opacity", .55).attr("stroke", "#fff").attr("stroke-width", .3);
    const grp = g.append("g").selectAll("g").data(ch.groups).join("g").style("cursor", "pointer");
    grp.append("path").attr("d", arc).attr("fill", d => cfg.colours[d.index]);
    // horizontal labels outside the ring, nudged apart on each side so small neighbouring areas stay readable
    const labs = ch.groups.map(d => { const a = (d.startAngle + d.endAngle) / 2; return { d, a, x: Math.sin(a) * (R + 30), y: -Math.cos(a) * (R + 30), right: a < Math.PI }; });
    [true, false].forEach(side => {
      const s = labs.filter(l => l.right === side).sort((p, q) => p.y - q.y);
      for (let i = 1; i < s.length; i++) if (s[i].y - s[i - 1].y < 16) s[i].y = s[i - 1].y + 16;
    });
    grp.each(function (d) {
      const l = labs.find(x => x.d === d), sel = d3.select(this);
      const ax = Math.sin(l.a) * (R + 20), ay = -Math.cos(l.a) * (R + 20);
      sel.append("path").attr("d", `M${ax},${ay}L${l.x},${l.y}`).attr("stroke", "#9AA3A0").attr("fill", "none");
      sel.append("text").attr("class", "lab").attr("x", l.x + (l.right ? 4 : -4)).attr("y", l.y).attr("dy", ".35em")
        .attr("text-anchor", l.right ? "start" : "end").text(cfg.names[d.index]);
    });
    const centre = g.append("text").attr("text-anchor", "middle").attr("class", "lab").style("paint-order", "stroke").attr("stroke", "#fff").attr("stroke-width", 5);
    const fmt = v => (v * 100).toFixed(0) + "%";
    function focus(k) {
      ribbons.interrupt().attr("fill-opacity", d => k == null ? .55 : (d.source.index === k || d.target.index === k ? .85 : .04));
      grp.interrupt().attr("opacity", d => k == null || d.index === k || cfg.matrix[k][d.index] || cfg.matrix[d.index][k] ? 1 : .3);
      centre.selectAll("*").remove();
      if (k == null) {
        const tot = d3.sum(out), self = d3.sum(cfg.names, (_, i) => cfg.matrix[i][i]);
        centre.append("tspan").attr("x", 0).attr("dy", "-.4em").text(`${fmt(1 - self / tot)} of citations cross areas`);
        centre.append("tspan").attr("x", 0).attr("dy", "1.4em").text(`${fmt(self / tot)} stay within one`);
      } else {
        centre.append("tspan").attr("x", 0).attr("dy", "-1.6em").attr("font-weight", 600).text(cfg.names[k]);
        centre.append("tspan").attr("x", 0).attr("dy", "1.5em").text(`${fmt(cfg.matrix[k][k] / out[k])} of its citations stay in the area`);
        centre.append("tspan").attr("x", 0).attr("dy", "1.4em").text(`cites other areas ${(out[k] - cfg.matrix[k][k]).toLocaleString("en")} times`);
        centre.append("tspan").attr("x", 0).attr("dy", "1.4em").text(`cited by other areas ${(inn[k] - cfg.matrix[k][k]).toLocaleString("en")} times`);
      }
    }
    let current = cfg.hl;
    grp.on("mouseenter", (e, d) => focus(d.index)).on("mouseleave", () => update(current));
    ribbons.on("mousemove", (e, d) => {
      const a = d.source.index, b = d.target.index;
      showTip(e, a === b ? `<b>${cfg.names[a]}</b><br>cites itself ${cfg.matrix[a][a].toLocaleString("en")} times` :
        `<b>${cfg.names[a]} \u2192 ${cfg.names[b]}</b>: ${cfg.matrix[a][b].toLocaleString("en")}<br><b>${cfg.names[b]} \u2192 ${cfg.names[a]}</b>: ${cfg.matrix[b][a].toLocaleString("en")}`);
      ribbons.interrupt().attr("fill-opacity", r => r === d ? .9 : .05);
    }).on("mouseleave", () => { hideTip(); update(current); });
    function update(hl) {
      current = hl; const k = (hl || []).length ? cfg.names.indexOf(hl[0]) : -1;
      focus(k >= 0 ? k : null);
    }
    update(cfg.hl);
    return { update };
  }

  // ---------- heat: rows by columns, sequential blue; hover a cell for its value ----------
  function heat(svgEl, cfg) {
    const rows = cfg.rows, cols = cfg.cols, cw = 66, ch = 30, m = { t: cfg.counts ? 110 : 170, r: 120, b: 10, l: 290 };
    const W = m.l + m.r + cols.length * cw, H = m.t + m.b + rows.length * ch, svg = d3.select(svgEl), g = frame(svg, W, H, m);
    svgEl.classList.add("tall");
    const num = cfg.unit === "number", vals = num ? cfg.counts.map((r, i) => r.map((n, j) => cfg.values[i][j] == null ? null : n)) : cfg.values;
    const vfmt = v => num ? Math.round(v).toLocaleString("en") : (v * 100).toFixed(v < 0.1 ? 1 : 0) + "%";
    const mx = d3.max(vals.flat().filter(v => v != null));
    const col = d3.scaleSequential(t => d3.interpolateRgb("#EEF3F8", "#1F4E79")(t)).domain([0, mx]);
    g.selectAll("text.c").data(cols).join("text").attr("class", "lab").attr("transform", (c, j) => `translate(${j * cw + cw / 2},${cfg.colColours ? -12 : -8}) rotate(-40)`)
      .text(c => c).style("cursor", cfg.colLinks ? "pointer" : null).on("click", (e, c) => { if (cfg.colLinks) location.href = cfg.colLinks[cols.indexOf(c)]; });
    // a coloured bar above each column when the columns are areas or other coloured groups
    if (cfg.colColours) g.selectAll("rect.cc").data(cols).join("rect").attr("x", (c, j) => j * cw).attr("y", -6).attr("width", cw - 2).attr("height", 5).attr("rx", 1.5)
      .attr("fill", (c, j) => cfg.colColours[j]);
    const R = g.append("g").selectAll("g").data(rows).join("g").attr("transform", (r, i) => `translate(0,${i * ch})`);
    R.append("text").attr("class", "lab").attr("x", -10).attr("y", ch / 2 + 4).attr("text-anchor", "end").text(r => r);
    R.each(function (r, i) {
      const cells = d3.select(this).selectAll("g").data(vals[i]).join("g").attr("transform", (v, j) => `translate(${j * cw},0)`);
      // with coloured columns, each column shades from white to its own colour
      const cf = (v, j) => v == null ? "#F3F4F2" : cfg.colColours ? d3.interpolateRgb("#F7F8F7", d3.color(cfg.colColours[j]).darker(0.6))(Math.sqrt(v / mx)) : col(v);
      const lum = c => { const r = d3.rgb(c); return 0.299 * r.r + 0.587 * r.g + 0.114 * r.b; };
      cells.append("rect").attr("width", cw - 2).attr("height", ch - 2).attr("rx", 3).attr("fill", (v, j) => cf(v, j));
      cells.append("text").attr("class", "lab num").attr("x", cw / 2 - 1).attr("y", ch / 2 + 4).attr("text-anchor", "middle")
        .style("fill", (v, j) => v != null && lum(cf(v, j)) < 140 ? "#fff" : "#17212B").text(v => v == null ? "" : vfmt(v));
      cells.on("mousemove", function (e, v) { const j = cells.nodes().indexOf(this);
          const sv = cfg.values[i][j];
          if (cfg.counts) showTip(e, `<b>${r}</b><br>${sv == null ? `${cols[j]}: too few to show` : cfg.tip.replace("{v}", (sv * 100).toFixed(1) + "%").replace("{n}", cfg.counts[i][j].toLocaleString("en")).replace("{col}", cols[j])}`);
          else showTip(e, `<b>${r}</b><br>${cols[j]}: ${v == null ? "no data" : (v * 100).toFixed(1) + "% of its papers, 2005 to 2024"}<br>${cfg.n[j].toLocaleString("en")} papers in the area`); })
        .on("mouseleave", hideTip);
    });
    function update(hl) { hl = hl || []; R.transition().duration(350).attr("opacity", r => !hl.length || hl.includes(r) ? 1 : 0.25); }
    update(cfg.hl);
    return { update };
  }

  // ---------- orbit: IB at the centre; each field sweeps an arc through time, nearer the centre when its papers overlap more with IB ----------
  function orbit(svgEl, cfg, legendEl) {
    const W = 1000, H = 640, R = 270, cx = W / 2, cy = H / 2 + 6, svg = d3.select(svgEl);
    svg.attr("viewBox", `0 0 ${W} ${H}`).attr("class", "chart"); svgEl.classList.add("tall");
    const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);
    const rad = o => R * (1 - Math.min(o, 0.5) / 0.5);
    for (let k = 0; k <= 4; k++) {
      const r = rad(k / 10);
      g.append("circle").attr("r", r).attr("fill", k === 4 ? "#F4F6F5" : "none").attr("stroke", "#D5DAD7").attr("stroke-dasharray", k ? "3,4" : null);
      g.append("text").attr("class", "lab").attr("x", 0).attr("y", -r + 4).attr("text-anchor", "middle").attr("fill", "#5B6670").attr("font-size", 11)
        .style("paint-order", "stroke").attr("stroke", "#fff").attr("stroke-width", 4).text(`${k} of 10`);
    }
    g.append("circle").attr("r", 7).attr("fill", "#17212B");
    g.append("text").attr("class", "lab hl").attr("y", 24).attr("text-anchor", "middle").text("IB journals");
    g.append("text").attr("class", "lab").attr("y", 40).attr("text-anchor", "middle").attr("font-size", 11).attr("fill", "#5B6670").text("5 of 10: cannot be told apart");
    const n = cfg.fields.length, nw = cfg.windows.length, span = 40 * Math.PI / 180;
    const pos = (f, i) => { const base = (f / n) * 2 * Math.PI - Math.PI / 2 + Math.PI / n, a = base - span / 2 + span * i / (nw - 1);
      const r = rad(cfg.fields[f].v[i]); return [Math.cos(a) * r, Math.sin(a) * r, a]; };
    const G = g.append("g").selectAll("g").data(cfg.fields).join("g").style("cursor", "pointer");
    G.each(function (fd, f) {
      const sel = d3.select(this), pts = fd.v.map((v, i) => v == null ? null : pos(f, i)).filter(Boolean);
      const base = (f / n) * 2 * Math.PI - Math.PI / 2 + Math.PI / n;
      sel.append("path").attr("d", d3.arc()({ innerRadius: 0, outerRadius: R + 6, startAngle: base - span / 2 - 0.05 + Math.PI / 2, endAngle: base + span / 2 + 0.05 + Math.PI / 2 }))
        .attr("fill", fd.colour).attr("opacity", .06);
      sel.append("path").attr("d", d3.line().curve(d3.curveCatmullRom)(pts.map(p => [p[0], p[1]]))).attr("fill", "none").attr("stroke", fd.colour).attr("stroke-width", 2.5);
      sel.selectAll("circle").data(fd.v.map((v, i) => ({ v, i })).filter(d => d.v != null)).join("circle")
        .attr("cx", d => pos(f, d.i)[0]).attr("cy", d => pos(f, d.i)[1]).attr("r", d => 3 + 4 * d.i / (nw - 1))
        .attr("fill", fd.colour).attr("stroke", "#fff").attr("stroke-width", 1.5)
        .on("mousemove", (e, d) => showTip(e, `<b>${fd.name}</b>, ${cfg.windows[d.i]}<br>Of the 10 papers most like an IB-journal paper, ${(d.v * 10).toFixed(1)} come from ${fd.key}`))
        .on("mouseleave", hideTip);
      const [x0, y0] = pos(f, 0), [x1, y1] = pos(f, nw - 1);
      sel.append("text").attr("class", "lab").attr("font-size", 10.5).attr("fill", "#5B6670").attr("x", x0).attr("y", y0).attr("dy", -9).attr("text-anchor", "middle").text(cfg.windows[0].slice(0, 4));
      sel.append("text").attr("class", "lab").attr("font-size", 10.5).attr("fill", "#5B6670").attr("x", x1).attr("y", y1).attr("dy", -10).attr("text-anchor", "middle").text(cfg.windows[nw - 1].slice(-4));
      const lx = Math.cos(base) * (R + 26), ly = Math.sin(base) * (R + 26);
      sel.append("text").attr("class", "lab fname").attr("x", lx).attr("y", ly).attr("dy", ".35em").attr("font-weight", 600)
        .attr("text-anchor", Math.abs(Math.cos(base)) < 0.2 ? "middle" : Math.cos(base) > 0 ? "start" : "end").text(fd.name);
    });
    G.on("mouseenter", (e, d) => focus([d.key])).on("mouseleave", () => update(current));
    function focus(hl) { G.interrupt().transition().duration(250).attr("opacity", d => !hl.length || hl.includes(d.key) ? 1 : 0.15); }
    let current = cfg.hl;
    function update(hl) { current = hl; focus((hl || []).filter(k => k !== "all")); }
    update(cfg.hl);
    return { update };
  }

  // ---------- bubble map: one circle per country or region, sized by its share, with a year slider ----------
  function loadScript(src) { return new Promise(r => { if (window.topojson) return r(); const e = document.createElement("script"); e.src = src; e.onload = r; document.head.append(e); }); }
  function bubblemap(svgEl, cfg, legendEl) {
    if (legendEl && cfg.legend) legendEl.innerHTML = cfg.legend.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("");
    const W = 1000, H = 520, svg = d3.select(svgEl), xs = cfg.x, num = cfg.unit === "number";
    svg.attr("viewBox", `0 0 ${W} ${H}`).attr("class", "chart"); svgEl.classList.add("tall");
    const proj = d3.geoNaturalEarth1().scale(200).translate([W / 2 - 10, H / 2 + 50]), path = d3.geoPath(proj);
    const gLand = svg.append("g"), gB = svg.append("g"), gL = svg.append("g");
    let yi = xs.length - 1, current = cfg.hl, B = null, timer = null;
    // the year control sits in the chart's heading
    const head = (svgEl.closest(".graphic") || svgEl.parentElement).querySelector(".head");
    let ctl = head.querySelector(".bmctl");
    if (!ctl) { ctl = document.createElement("div"); ctl.className = "bmctl"; head.append(ctl); }
    ctl.innerHTML = `<button type="button" class="bmplay">Play</button><input type="range" min="0" max="${xs.length - 1}" value="${yi}" aria-label="Year"><b class="bmyear">${xs[yi]}</b>`;
    const range = ctl.querySelector("input"), yb = ctl.querySelector(".bmyear"), pb = ctl.querySelector(".bmplay");
    const mx = d3.max(cfg.rows, r => d3.max(num ? r.n : r.share));
    const rad = d3.scaleSqrt().domain([0, mx]).range([0, 48]);
    loadScript("/static/vendor/topojson-client.min.js").then(() => d3.json("/static/vendor/countries-110m.json")).then(topo => {
      const feats = topojson.feature(topo, topo.objects.countries).features;
      gLand.selectAll("path").data(feats.filter(f => f.id !== "010")).join("path").attr("d", path).attr("fill", "#E7EAE8").attr("stroke", "#fff").attr("stroke-width", .5);
      // a country's circle sits on its largest piece of land (so France is not pulled into the Atlantic by French Guiana)
      const byId = new Map(feats.map(f => [String(f.id), f]));
      const centre = f => { if (f.geometry.type !== "MultiPolygon") return d3.geoCentroid(f);
        const parts = f.geometry.coordinates.map(c => ({ type: "Polygon", coordinates: c })); const big = parts.reduce((a, p) => d3.geoArea(p) > d3.geoArea(a) ? p : a); return d3.geoCentroid(big); };
      B = cfg.rows.map(r => { const f = r.num && byId.get(String(+r.num).padStart(3, "0")) || (r.num && byId.get(r.num));
        const ll = r.ll ? [r.ll[1], r.ll[0]] : f ? centre(f) : null; return ll ? Object.assign({}, r, { p: proj(ll) }) : null; }).filter(Boolean);
      draw();
    });
    function draw() {
      if (!B) return;
      const val = r => (num ? r.n : r.share)[yi];
      const data = B.filter(r => val(r) > 0).sort((a, b) => val(b) - val(a));
      const hl = (current || []).filter(k => k !== "all");
      gB.selectAll("circle").data(data, r => r.iso).join(en => en.append("circle").attr("cx", r => r.p[0]).attr("cy", r => r.p[1]).attr("r", 0))
        .attr("fill", r => r.colour).attr("fill-opacity", r => !hl.length || hl.includes(r.label) ? .72 : .15)
        .attr("stroke", "#fff").attr("stroke-width", 1).style("cursor", "pointer")
        .on("mousemove", (e, r) => showTip(e, `<b>${r.label}</b> (${r.cont})<br>${xs[yi]}: ${(r.share[yi] * 100).toFixed(1)}% of IB authorship, about ${r.n[yi] < 10 ? r.n[yi].toFixed(1) : Math.round(r.n[yi])} papers a year`))
        .on("mouseleave", hideTip)
        .transition().duration(timer ? 180 : 400).attr("r", r => Math.max(1.5, rad(val(r))));
      const lab = data.filter(r => hl.length ? hl.includes(r.label) : true).slice(0, hl.length ? 12 : 8);
      gL.selectAll("text").data(lab, r => r.iso).join("text").attr("text-anchor", "middle").style("font", "600 12px var(--sans)").style("paint-order", "stroke")
        .attr("stroke", "#fff").attr("stroke-width", 3).attr("fill", "#17212B").style("pointer-events", "none")
        .attr("x", r => r.p[0]).attr("y", r => r.p[1] + 4).text(r => `${r.label} ${num ? Math.round(r.n[yi]) : (r.share[yi] * 100).toFixed(0) + "%"}`);
      yb.textContent = xs[yi]; range.value = yi;
    }
    range.addEventListener("input", () => { yi = +range.value; stop(); draw(); });
    const stop = () => { if (timer) { clearInterval(timer); timer = null; pb.textContent = "Play"; } };
    pb.addEventListener("click", () => { if (timer) return stop(); if (yi >= xs.length - 1) yi = 0; pb.textContent = "Pause";
      timer = setInterval(() => { yi++; draw(); if (yi >= xs.length - 1) stop(); }, 260); });
    function update(hl) { current = hl; draw(); }
    return { update };
  }

  // ---------- bipartite: citing areas on the left, cited areas on the right; each band is citations from one to the other ----------
  function bipartite(svgEl, cfg, legendEl) {
    const n = cfg.names.length, M = cfg.matrix, W = 1000, H = 640, m = { t: 44, b: 16 }, nodeW = 16, gap = 10;
    const L = 270, Rx = W - 270 - nodeW, svg = d3.select(svgEl);
    svg.attr("viewBox", `0 0 ${W} ${H}`).attr("class", "chart"); svgEl.classList.add("tall");
    const out = M.map(r => d3.sum(r)), inn = cfg.names.map((_, j) => d3.sum(M, r => r[j])), tot = d3.sum(out);
    const k = (H - m.t - m.b - gap * (n - 1)) / tot;
    const ly = [], ry = []; let a = m.t, b = m.t;
    for (let i = 0; i < n; i++) { ly.push(a); a += out[i] * k + gap; ry.push(b); b += inn[i] * k + gap; }
    svg.append("text").attr("x", L + nodeW).attr("y", 22).attr("text-anchor", "end").style("font", "600 13px var(--sans)").attr("fill", "#17212B").text("Papers in this area cite");
    svg.append("text").attr("x", Rx).attr("y", 22).style("font", "600 13px var(--sans)").attr("fill", "#17212B").text("papers in this area");
    // band positions: within a left node, bands ordered by target; within a right node, by source
    const lo = ly.slice(), ro = ry.slice(), links = [];
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) if (M[i][j]) links.push({ i, j, v: M[i][j], w: M[i][j] * k });
    links.sort((p, q) => p.i - q.i || p.j - q.j).forEach(l => { l.y0 = lo[l.i] + l.w / 2; lo[l.i] += l.w; });
    links.slice().sort((p, q) => p.j - q.j || p.i - q.i).forEach(l => { l.y1 = ro[l.j] + l.w / 2; ro[l.j] += l.w; });
    const x0 = L + nodeW, x1 = Rx, mx = (x0 + x1) / 2;
    const P = svg.append("g").selectAll("path").data(links).join("path")
      .attr("d", l => `M${x0},${l.y0}C${mx},${l.y0} ${mx},${l.y1} ${x1},${l.y1}`).attr("fill", "none")
      .attr("stroke", l => cfg.colours[l.i]).attr("stroke-width", l => Math.max(0.6, l.w)).attr("stroke-opacity", .42).style("mix-blend-mode", "multiply")
      .on("mouseenter", (e, l0) => P.interrupt().attr("stroke-opacity", l => l === l0 ? .85 : .04))
      .on("mousemove", (e, l) => showTip(e, `<b>${cfg.names[l.i]}</b> cites <b>${cfg.names[l.j]}</b><br>${l.v.toLocaleString("en")} citations, ${(l.v / out[l.i] * 100).toFixed(1)}% of the citations made by ${cfg.names[l.i]}`))
      .on("mouseleave", () => { hideTip(); focus(current); });
    const node = (xs, ys, vals, side) => {
      const G = svg.append("g").selectAll("g").data(cfg.names).join("g").style("cursor", "pointer");
      G.append("rect").attr("x", xs).attr("y", (d, i) => ys[i]).attr("width", nodeW).attr("height", (d, i) => Math.max(1, vals[i] * k)).attr("rx", 2).attr("fill", (d, i) => cfg.colours[i]);
      G.append("text").attr("x", side === "l" ? xs - 8 : xs + nodeW + 8).attr("y", (d, i) => ys[i] + vals[i] * k / 2).attr("dy", ".35em")
        .attr("text-anchor", side === "l" ? "end" : "start").style("font", "500 13px var(--sans)").attr("fill", "#17212B").text(d => d);
      // a transition from a scroll step may still be running: stop it, or it would overwrite the highlight
      G.on("mouseenter", (e, d) => { const i = cfg.names.indexOf(d); P.interrupt().attr("stroke-opacity", l => (side === "l" ? l.i : l.j) === i ? .8 : .04);
          showTip(e, side === "l" ? `<b>${d}</b> makes ${out[i].toLocaleString("en")} citations; ${(M[i][i] / out[i] * 100).toFixed(0)}% stay within the area` :
            `<b>${d}</b> receives ${inn[i].toLocaleString("en")} citations, ${(inn[i] / tot * 100).toFixed(1)}% of all`); })
        .on("mouseleave", () => { hideTip(); focus(current); });
    };
    node(L, ly, out, "l"); node(Rx, ry, inn, "r");
    let current = cfg.hl;
    function focus(hl) {
      hl = (hl || []).filter(x => x && x !== "all"); const ix = hl.map(h => cfg.names.indexOf(h)).filter(i => i >= 0);
      P.interrupt().transition().duration(300).attr("stroke-opacity", l => !ix.length ? .42 : (ix.includes(l.i) || ix.includes(l.j)) ? .75 : .05);
    }
    function update(hl) { current = hl; focus(hl); }
    update(cfg.hl);
    return { update };
  }

  // ---------- multiples: one small panel per country or region, each on its own scale ----------
  function multiples(svgEl, cfg, legendEl) {
    if (legendEl && cfg.legend) legendEl.innerHTML = cfg.legend.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("");
    const num = cfg.unit === "number", rows = cfg.rows, NC = 4, pw = 236, ph = 118, gx = 22, gy = 30, W = NC * pw + (NC - 1) * gx + 20;
    const nr = Math.ceil(rows.length / NC), H = nr * (ph + gy) + 10, svg = d3.select(svgEl);
    svg.attr("viewBox", `0 0 ${W} ${H}`).attr("class", "chart"); svgEl.classList.add("tall");
    const xs = cfg.x, x = d3.scaleLinear().domain([xs[0], xs[xs.length - 1]]).range([0, pw - 70]);
    const val = r => num ? r.n : r.share, fmt = v => num ? (v < 10 ? v.toFixed(1) : Math.round(v)) : (v * 100).toFixed(1) + "%";
    const P = svg.append("g").attr("transform", "translate(10,4)").selectAll("g").data(rows).join("g")
      .attr("transform", (r, i) => `translate(${(i % NC) * (pw + gx)},${Math.floor(i / NC) * (ph + gy)})`);
    P.append("rect").attr("width", pw).attr("height", ph + 18).attr("rx", 6).attr("fill", "#fff").attr("stroke", "#E1E5E3");
    P.append("rect").attr("width", 5).attr("height", ph + 18).attr("rx", 2).attr("fill", r => r.colour);
    P.append("text").attr("x", 14).attr("y", 20).style("font", "600 14px var(--sans)").attr("fill", "#17212B").text(r => r.label);
    P.each(function (r) {
      const v = val(r), mx = d3.max(v) || 1, y = d3.scaleLinear().domain([0, mx]).range([ph - 6, 40]), sel = d3.select(this).append("g").attr("transform", "translate(14,0)");
      sel.append("path").attr("d", d3.area().x((d, i) => x(xs[i])).y0(ph - 6).y1(d => y(d)).curve(d3.curveMonotoneX)(v)).attr("fill", r.colour).attr("opacity", .18);
      sel.append("path").attr("d", d3.line().x((d, i) => x(xs[i])).y(d => y(d)).curve(d3.curveMonotoneX)(v)).attr("fill", "none").attr("stroke", r.colour).attr("stroke-width", 2);
      sel.append("line").attr("x1", 0).attr("x2", pw - 70).attr("y1", ph - 6).attr("y2", ph - 6).attr("stroke", "#C9CECB");
      const last = v[v.length - 1], first = v[0];
      sel.append("circle").attr("cx", x(xs[xs.length - 1])).attr("cy", y(last)).attr("r", 3).attr("fill", r.colour);
      sel.append("text").attr("x", x(xs[xs.length - 1]) + 6).attr("y", y(last) + 4).style("font", "600 12px var(--sans)").attr("fill", "#17212B").text(fmt(last));
      sel.append("text").attr("x", 0).attr("y", ph + 10).style("font", "11px var(--sans)").attr("fill", "#5B6670").text(xs[0]);
      sel.append("text").attr("x", pw - 70).attr("y", ph + 10).attr("text-anchor", "end").style("font", "11px var(--sans)").attr("fill", "#5B6670").text(xs[xs.length - 1]);
      sel.append("text").attr("x", 2).attr("y", y(first) < 52 ? y(first) + 14 : y(first) - 5).style("font", "11px var(--sans)").attr("fill", "#5B6670").text(fmt(first));
      // hover: value in each year
      const hv = sel.append("g").style("display", "none");
      hv.append("line").attr("y1", 30).attr("y2", ph - 6).attr("stroke", "#17212B").attr("stroke-dasharray", "2,2");
      sel.append("rect").attr("width", pw - 70).attr("y", 26).attr("height", ph - 28).attr("fill", "transparent")
        .on("mousemove", e => { const xv = d3.pointer(e)[0], i = d3.minIndex(xs, q => Math.abs(x(q) - xv));
          hv.style("display", null).attr("transform", `translate(${x(xs[i])},0)`);
          showTip(e, `<b>${r.label}</b> (${r.cont})<br>${xs[i]}: ${(r.share[i] * 100).toFixed(1)}% of IB authorship, about ${r.n[i] < 10 ? r.n[i].toFixed(1) : Math.round(r.n[i])} papers a year`); })
        .on("mouseleave", () => { hv.style("display", "none"); hideTip(); });
    });
    let current = cfg.hl;
    function update(hl) { current = hl; hl = (hl || []).filter(k => k !== "all");
      P.interrupt().transition().duration(300).attr("opacity", r => !hl.length || hl.includes(r.label) ? 1 : 0.3); }
    update(cfg.hl);
    return { update };
  }

  // ---------- bump: rank of each country by share of IB authorship, year by year ----------
  function bump(svgEl, cfg, legendEl) {
    if (legendEl && cfg.legend) legendEl.innerHTML = cfg.legend.map(([n, c]) => `<span><i style="background:${c}"></i>${n}</span>`).join("");
    const T = cfg.top, rowH = 40, W = 1080, m = { t: 16, r: 210, b: 30, l: 40 };
    const H = m.t + m.b + (T + 1) * rowH, w = W - m.l - m.r, h = (T + 1) * rowH;
    const svg = d3.select(svgEl), g = frame(svg, W, H, m); svgEl.classList.add("tall");
    const xs = cfg.x, x = d3.scalePoint().domain(xs).range([0, w]), y = r => (Math.min(r, T + 1) - 0.5) * rowH;
    g.append("rect").attr("x", 0).attr("width", w).attr("y", T * rowH).attr("height", rowH).attr("fill", "#F1F3F2");
    g.append("text").attr("class", "lab").attr("x", 6).attr("y", T * rowH + rowH / 2 + 4).attr("fill", "#5B6670").text(`Below ${T}th place`).attr("x", w - 6).attr("text-anchor", "end");
    for (let r = 1; r <= T; r++) g.append("text").attr("class", "lab num").attr("x", -10).attr("y", y(r) + 4).attr("text-anchor", "end").attr("fill", "#5B6670").text(r);
    g.append("g").attr("class", "ax").attr("transform", `translate(0,${h})`).call(d3.axisBottom(x).tickValues(xs.filter(v => v % 5 === 0)).tickSize(4));
    // a line is drawn only while the country is inside the top places; faint dashes show where it is below them
    const line = d3.line().defined(d => d <= T).x((d, i) => x(xs[i])).y(d => y(d)).curve(d3.curveMonotoneX);
    const lineAll = d3.line().x((d, i) => x(xs[i])).y(d => y(d)).curve(d3.curveMonotoneX);
    const G = g.append("g").selectAll("g").data(cfg.rows).join("g").style("cursor", "pointer");
    G.append("path").attr("d", r => lineAll(r.rank)).attr("fill", "none").attr("stroke", r => r.colour).attr("stroke-width", 1).attr("stroke-dasharray", "2,4").attr("opacity", .35);
    G.append("path").attr("class", "ln").attr("d", r => line(r.rank)).attr("fill", "none").attr("stroke", r => r.colour).attr("stroke-width", 2.5).attr("stroke-linejoin", "round");
    G.append("path").attr("d", r => lineAll(r.rank)).attr("fill", "none").attr("stroke", "transparent").attr("stroke-width", 14);
    G.selectAll("circle").data(r => r.rank.map((k, i) => ({ r, k, i })).filter(d => d.k <= T)).join("circle")
      .attr("cx", d => x(xs[d.i])).attr("cy", d => y(d.k)).attr("r", 2.6).attr("fill", d => d.r.colour);
    // label each country where its line ends inside the top places, or at its last year inside them
    G.append("text").attr("class", "lab").each(function (r) {
      let i = r.rank.length - 1; while (i > 0 && r.rank[i] > T) i--;
      const end = i === r.rank.length - 1;
      d3.select(this).attr("x", end ? w + 10 : x(xs[i])).attr("y", end ? y(r.rank[i]) + 4 : y(r.rank[i]) - 8).attr("text-anchor", end ? "start" : "middle")
        .attr("font-size", end ? null : 11).text(end ? `${r.label} ${(r.share[i] * 100).toFixed(1)}%` : r.label);
    });
    G.on("mousemove", function (e, r) {
        const xv = d3.pointer(e, g.node())[0], i = d3.minIndex(xs, v => Math.abs(x(v) - xv));
        showTip(e, `<b>${r.label}</b> (${r.cont})<br>${xs[i]}: ${r.rank[i] <= T ? r.rank[i] + (["st", "nd", "rd"][r.rank[i] - 1] || "th") + " place" : "place " + r.rank[i]}<br>` +
          `${(r.share[i] * 100).toFixed(1)}% of IB authorship, about ${r.n[i] < 10 ? r.n[i].toFixed(1) : Math.round(r.n[i])} papers a year`);
        focus([r.label]);
      }).on("mouseleave", () => { hideTip(); update(current); });
    function focus(hl) {
      G.interrupt().attr("opacity", r => !hl.length || hl.includes(r.label) ? 1 : 0.12);
      G.select(".ln").attr("stroke-width", r => hl.includes(r.label) ? 4 : 2.5);
      G.filter(r => hl.includes(r.label)).raise();
    }
    let current = cfg.hl;
    function update(hl) { current = hl; hl = (hl || []).filter(k => k !== "all"); focus(hl); }
    update(cfg.hl);
    return { update };
  }

  // ---------- rankbars: top items for one period at a time; scroll steps switch the period ----------
  function rankbars(svgEl, cfg) {
    const W = 980, rowH = 26, n = d3.max(Object.values(cfg.periods), r => r.length), m = { t: 24, r: 90, b: 10, l: 380 };
    const H = m.t + m.b + n * rowH, w = W - m.l - m.r, svg = d3.select(svgEl), g = frame(svg, W, H, m);
    svgEl.classList.add("tall");
    const mx = d3.max(Object.values(cfg.periods).flat(), d => d.v);
    const x = d3.scaleLinear().domain([0, mx]).nice().range([0, w]);
    g.append("g").attr("class", "ax").call(d3.axisTop(x).ticks(5).tickFormat(d3.format(".1%")).tickSize(0)).call(s => s.select(".domain").remove());
    const title = g.append("text").attr("class", "lab hl").attr("x", w).attr("y", n * rowH).attr("text-anchor", "end");
    const G = g.append("g");
    function draw(p) {
      const rows = cfg.periods[p];
      title.text(p);
      G.selectAll("g.r").data(rows, d => d.label).join(
        en => { const r = en.append("g").attr("class", "r").attr("transform", (d, i) => `translate(0,${i * rowH})`).attr("opacity", 0);
                r.append("text").attr("class", "lab").attr("x", -10).attr("y", rowH / 2 + 4).attr("text-anchor", "end");
                r.append("rect").attr("y", 4).attr("height", rowH - 8).attr("rx", 3).attr("fill", HL[0]);
                r.append("text").attr("class", "lab num v").attr("y", rowH / 2 + 4); return r; },
        up => up, ex => ex.transition().duration(300).attr("opacity", 0).remove())
        .on("mousemove", (e, d) => showTip(e, `<b>${d.label}</b><br>${p}: ${(d.v * 100).toFixed(2)}% of IB authorship (${d.n.toLocaleString("en")} author shares)`)).on("mouseleave", hideTip)
        .transition().duration(450).attr("opacity", 1).attr("transform", (d, i) => `translate(0,${i * rowH})`)
        .each(function (d, i) { const s = d3.select(this);
          s.select("text.lab").text(`${i + 1}. ${d.label}`);
          s.select("rect").transition().duration(450).attr("width", x(d.v));
          s.select("text.v").transition().duration(450).attr("x", x(d.v) + 6).text((d.v * 100).toFixed(1) + "%"); });
    }
    function update(hl) { const p = (hl || []).find(k => cfg.periods[k]) || cfg.order[cfg.order.length - 1]; draw(p); }
    update(cfg.hl);
    return { update };
  }

  // ---------- journal filter: charts that carry per-journal counts can be redrawn for any set of journals ----------
  function aggregate(cfg, sel) {
    const first = cfg.byJ[Object.keys(cfg.byJ)[0]], keys = Object.keys(first.s), n = first.tot.length;
    const sum = k => { const a = new Array(n).fill(0); sel.forEach(j => { const d = cfg.byJ[j]; if (d) (k ? d.s[k] : d.tot).forEach((v, i) => a[i] += v); }); return a; };
    const roll = (a, r) => a.map((_, i) => { let s = 0; for (let z = i - r; z <= i + r; z++) if (z >= 0 && z < n) s += a[z]; return s; });
    const tot = sum(null), out = {};
    keys.forEach(k => {
      let a = sum(k);
      if (cfg.share) { const r = cfg.roll || 0, t = roll(tot, r); a = roll(a, r).map((v, i) => t[i] >= 10 ? v / t[i] : null); }
      else if (cfg.smooth) a = roll(a, cfg.smooth).map(v => cfg.avg ? v / (2 * cfg.smooth + 1) : v);
      out[k] = a;
    });
    return out;
  }
  function journalFilter(head, cfg, onChange) {
    const js = Object.keys(cfg.jn);
    const d = document.createElement("details"); d.className = "jfilter";
    d.innerHTML = `<summary>Journals: <b>all</b></summary><div class="jpanel"><div class="jquick"><button data-q="all">All</button>` +
      Object.keys(cfg.jg).map(g => `<button data-q="${g}">${g}</button>`).join("") + `<button data-q="JIBS">JIBS only</button><button data-q="none">Clear all</button></div>` +
      `<div class="jlist">${js.map(j => `<label title="${cfg.jn[j]}"><input type="checkbox" value="${j}" checked> ${j}</label>`).join("")}</div></div>`;
    head.append(d);
    const boxes = [...d.querySelectorAll("input")], sum = d.querySelector("summary b");
    const fire = () => { const sel = boxes.filter(b => b.checked).map(b => b.value);
      sum.textContent = sel.length === js.length ? "all" : sel.length === 0 ? "none" : sel.length === 1 ? sel[0] : `${sel.length} selected`;
      if (sel.length) onChange(sel); };
    boxes.forEach(b => b.addEventListener("change", fire));
    d.querySelectorAll(".jquick button").forEach(bt => bt.addEventListener("click", () => {
      const q = bt.dataset.q, set = q === "all" ? js : q === "none" ? [] : (cfg.jg[q] || [q]);
      d.querySelectorAll(".jquick button").forEach(x => x.setAttribute("aria-pressed", x === bt));
      boxes.forEach(b => b.checked = set.includes(b.value)); fire(); }));
    d.querySelector('.jquick button[data-q="all"]').setAttribute("aria-pressed", "true");
  }
  // ---------- share or number: one control, the chart is redrawn in the chosen unit ----------
  function unitCfg(cfg, u) {
    if (cfg.kind === "stack") return Object.assign({}, cfg, { normalize: u === "share", pct: false, unit: u });
    if (cfg.kind === "heat" || cfg.kind === "multiples" || cfg.kind === "bubblemap") return Object.assign({}, cfg, { unit: u });
    if (cfg.kind === "lines") return Object.assign({}, cfg, { share: u === "share", smooth: cfg.roll || 0, avg: true, fmt: u === "share" ? "pct" : "int", unit: u });
    return cfg;
  }
  function unitToggle(head, cfg, onChange) {
    const d = document.createElement("div"); d.className = "utoggle"; d.setAttribute("role", "group"); d.setAttribute("aria-label", "Show as");
    d.innerHTML = `<span>Show</span><button data-u="share">Share</button><button data-u="number">Number</button>`;
    const t = head.querySelector("b"); if (t) t.after(d); else head.append(d);
    const bs = [...d.querySelectorAll("button")];
    const set = u => { bs.forEach(b => b.setAttribute("aria-pressed", b.dataset.u === u)); onChange(u); };
    bs.forEach(b => b.addEventListener("click", () => set(b.dataset.u)));
    bs.forEach(b => b.setAttribute("aria-pressed", b.dataset.u === (cfg.unit || "share")));
  }
  window.WIBunits = { unitCfg, unitToggle, aggregate, journalFilter };
  const R = { bubblemap, bipartite, multiples, orbit, bump, lines, stack, dumbbell, bars, events, ranked, diverge, chord: chordChart, heat, rankbars };
  window.WIBcharts = R;

  // ---------- wire up scroll-driven sections ----------
  const data = JSON.parse(document.getElementById("chdata")?.textContent || "{}");
  document.querySelectorAll(".scrolly").forEach(sec => {
    const cfg = data[sec.dataset.key];
    if (!cfg) return;
    const trig = [...sec.querySelectorAll(".trigger")];
    const sub = sec.querySelector(".subtitle"), subP = sub.querySelector("p"), subK = sub.querySelector(".k");
    cfg.hl = JSON.parse(trig[0]?.dataset.hl || "[]");
    const svgEl = sec.querySelector("svg"), legEl = sec.querySelector(".legend");
    let unit = cfg.unit || "share", sel = cfg.byJ ? Object.keys(cfg.byJ) : null, curHl = cfg.hl;
    const build = () => {
      let c = cfg.units ? unitCfg(cfg, unit) : cfg;
      if (cfg.byJ) c = Object.assign({}, c, { series: aggregate(c, sel) });
      return Object.assign({}, c, { hl: curHl });
    };
    let chart = R[cfg.kind](svgEl, build(), legEl);
    const redraw = () => { svgEl.innerHTML = ""; if (legEl) legEl.innerHTML = ""; chart = R[cfg.kind](svgEl, build(), legEl); };
    if (cfg.units) unitToggle(sec.querySelector(".head"), cfg, u => { unit = u; redraw(); });
    if (cfg.byJ) journalFilter(sec.querySelector(".head"), cfg, s => { sel = s; redraw(); });
    let cur = 0;
    const show = i => {
      if (i === cur) return; cur = i;
      sub.classList.add("swap");
      setTimeout(() => { subP.innerHTML = trig[i].dataset.text; subK.textContent = `${i + 1} / ${trig.length}`; sub.classList.remove("swap"); }, 160);
      curHl = JSON.parse(trig[i].dataset.hl || "[]"); chart.update(curHl);
    };
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) show(trig.indexOf(e.target)); }),
      { rootMargin: "-50% 0px -50% 0px" });
    trig.forEach(t => io.observe(t));
  });
})();
