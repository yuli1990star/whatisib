// Page dots on the right: one per section heading, click to jump there; the current section is filled.
// Each scroll-driven chart also gets a thin bar under it showing how far through its steps the reader is.
(() => {
  const heads = [...document.querySelectorAll("h1, .secq, .band > h2")].filter(h => h.offsetParent);
  if (heads.length >= 2) {
    const nav = document.createElement("nav");
    nav.className = "pagedots"; nav.setAttribute("aria-label", "Sections on this page");
    heads.forEach((h, i) => {
      if (!h.id) h.id = "s" + i;
      const a = document.createElement("a");
      a.href = "#" + h.id; a.title = h.textContent.trim(); a.setAttribute("aria-label", a.title);
      a.addEventListener("click", e => { e.preventDefault(); h.scrollIntoView({ behavior: "smooth", block: "start" }); history.replaceState(null, "", "#" + h.id); });
      nav.append(a);
    });
    document.body.append(nav);
    const dots = [...nav.children];
    const mark = () => {
      const y = innerHeight * 0.35; let cur = 0;
      heads.forEach((h, i) => { if (h.getBoundingClientRect().top < y) cur = i; });
      dots.forEach((d, i) => d.classList.toggle("on", i === cur));
    };
    addEventListener("scroll", mark, { passive: true }); mark();
  }
  const secs = [...document.querySelectorAll(".scrolly, .story")];
  const bars = secs.map(s => {
    const host = s.querySelector(".graphic, .stage"); if (!host) return null;
    const b = document.createElement("div"); b.className = "sprog"; b.innerHTML = "<i></i>"; host.append(b); return b.firstChild;
  });
  const prog = () => secs.forEach((s, k) => {
    if (!bars[k]) return;
    const r = s.getBoundingClientRect(), p = Math.min(1, Math.max(0, (innerHeight * 0.5 - r.top) / Math.max(1, r.height - innerHeight * 0.5)));
    bars[k].style.width = (p * 100).toFixed(1) + "%";
  });
  addEventListener("scroll", prog, { passive: true }); addEventListener("resize", prog); prog();
})();
