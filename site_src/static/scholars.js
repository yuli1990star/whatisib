(async () => {
  const rows = await (await fetch("/static/scholars.json")).json();
  // [id, name, inst, n_ib, first_year, last_year]
  const fold = s => s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const data = rows.map(r => ({ id: r[0], n: r[1], inst: r[2], ib: r[3], f: r[4], l: r[5], sh: r[6], key: fold(r[1] + " " + r[2]) }));
  const ACTIVE = +document.getElementById("active").parentElement.textContent.match(/\d{4}/)[0];
  const $ = id => document.getElementById(id);
  const PER = 50;
  let sortK = "ib", dir = -1, page = 0;

  function view() {
    const q = fold($("q").value.trim()), act = $("active").checked;
    let v = data.filter(d => (!act || d.l >= ACTIVE) && (!q || q.split(/\s+/).every(t => d.key.includes(t))));
    v.sort((a, b) => {
      const x = sortK === "n" ? a.n.localeCompare(b.n) : a[sortK] - b[sortK];
      return x * dir || a.n.localeCompare(b.n);
    });
    const pages = Math.max(1, Math.ceil(v.length / PER));
    page = Math.min(page, pages - 1);
    const esc = s => s.replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
    $("rows").innerHTML = v.slice(page * PER, page * PER + PER).map(d =>
      `<tr><td><a href="/scholars/${d.id}/">${esc(d.n)}</a></td><td class="hide-sm">${esc(d.inst)}</td>` +
      `<td class="r num">${d.ib}</td><td class="r num hide-sm">${Math.round(d.sh * 100)}%</td><td class="r num hide-sm">${d.f} to ${d.l}</td></tr>`).join("");
    $("count").textContent = `${v.length.toLocaleString("en")} scholars`;
    $("pg").textContent = `Page ${page + 1} of ${pages}`;
    $("prev").disabled = page === 0;
    $("next").disabled = page >= pages - 1;
  }
  $("q").addEventListener("input", () => { page = 0; view(); });
  $("active").addEventListener("change", () => { page = 0; view(); });
  $("prev").onclick = () => { page--; view(); };
  $("next").onclick = () => { page++; view(); };
  document.querySelectorAll("th button").forEach(b => b.onclick = () => {
    const k = b.dataset.k;
    dir = sortK === k ? -dir : (k === "n" ? 1 : -1); sortK = k; page = 0; view();
  });
  view();
})();
