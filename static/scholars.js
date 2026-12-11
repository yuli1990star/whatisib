(async () => {
  const js = await (await fetch("/static/scholars.json")).json();
  const IBSET = new Set(js.ib);
  // [id, name, inst, n_ib, first_year, last_year, ib_share, [journal*10000 + year of each IB paper], sort key]
  const fold = s => s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const data = js.rows.map(r => ({ id: r[0], n: r[1], inst: r[2], ib: r[3], f: r[4], l: r[5], sh: r[6], ps: r[7], sk: r[8], key: fold(r[1] + " " + r[2]) }));
  const $ = id => document.getElementById(id);
  const PER = 50;
  let sortK = "ib", dir = -1, page = 0, userSorted = false;
  const byName = (a, b) => a.sk.localeCompare(b.sk);

  function count(d, per, jr) {
    if (!per && jr === "") return d.ib;
    let n = 0;
    for (const c of d.ps) {
      const j = Math.floor(c / 10000), y = c % 10000;
      if (per && (y < per[0] || y > per[1])) continue;
      if (jr === "ib" && !IBSET.has(j)) continue;
      if (jr === "other" && IBSET.has(j)) continue;
      if (jr !== "" && jr !== "ib" && jr !== "other" && j !== +jr) continue;
      n++;
    }
    return n;
  }

  function view() {
    const q = fold($("q").value.trim());
    // each search word must match the start of a word in the name or affiliation ("li" finds Li and Liu, not Ahlström)
    const res = q ? q.split(/\s+/).map(t => new RegExp("(^|[\\s\\-'(.,])" + t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))) : [];
    const per = $("per").value ? $("per").value.split("-").map(Number) : null, jr = $("jr").value;
    const filtered = !!per || jr !== "";
    $("ibh").textContent = filtered ? "IB papers in selection" : "IB papers";
    let v = [];
    for (const d of data) {
      if (res.length && !res.every(r => r.test(d.key))) continue;
      const c = count(d, per, jr);
      if (!c) continue;
      v.push(Object.assign(d, { c }));
    }
    const k = sortK === "ib" ? "c" : sortK;
    v.sort((a, b) => (k === "n" ? byName(a, b) : a[k] - b[k]) * dir || byName(a, b));
    const pages = Math.max(1, Math.ceil(v.length / PER));
    page = Math.min(page, pages - 1);
    const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    $("rows").innerHTML = v.slice(page * PER, page * PER + PER).map(d =>
      `<tr><td><a href="/scholars/${d.id}/">${esc(d.n)}</a></td><td class="hide-sm">${esc(d.inst)}</td>` +
      `<td class="r num">${d.c}</td><td class="r num hide-sm">${Math.round(d.sh * 100)}%</td><td class="r num hide-sm">${d.f === d.l ? d.f : d.f + " to " + d.l}</td></tr>`).join("");
    $("count").textContent = `${v.length.toLocaleString("en")} scholars`;
    $("pg").textContent = `Page ${page + 1} of ${pages}`;
    $("prev").disabled = page === 0;
    $("next").disabled = page >= pages - 1;
    document.querySelectorAll("th button").forEach(b => {
      const on = b.dataset.k === sortK;
      b.classList.toggle("on", on);
      b.querySelector(".sa").textContent = on ? (dir > 0 ? "▲" : "▼") : "⇅";
      b.closest("th").setAttribute("aria-sort", on ? (dir > 0 ? "ascending" : "descending") : "none");
    });
  }
  $("q").addEventListener("input", () => {
    page = 0;
    // a name search lists matches alphabetically by family name, unless a column was chosen
    if (!userSorted) { if ($("q").value.trim()) { sortK = "n"; dir = 1; } else { sortK = "ib"; dir = -1; } }
    view();
  });
  ["per", "jr"].forEach(id => $(id).addEventListener("change", () => { page = 0; view(); }));
  $("prev").onclick = () => { page--; view(); };
  $("next").onclick = () => { page++; view(); };
  document.querySelectorAll("th button").forEach(b => b.onclick = () => {
    const k = b.dataset.k;
    dir = sortK === k ? -dir : (k === "n" ? 1 : -1); sortK = k; page = 0; userSorted = true; view();
  });
  view();
})();
