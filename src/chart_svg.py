"""Server-side SVG line chart: one highlighted series, the rest grey, direct labels at line ends,
a native tooltip on every point. Used for the drift chart."""
from html import escape

NAMES = {"SMJ": "Strategy (SMJ)", "AER": "Economics (AER)", "JM": "Marketing (JM)",
         "JF": "Finance (JF)", "JAP": "Org. behaviour (JAP)", "AMJ": "Management (AMJ)"}

def drift_chart(windows, series, highlight="SMJ", w=720, h=340, lo=0.85, hi=0.98):
    L, R, T, B = 52, 150, 16, 34
    xs = [L + i * (w - L - R) / (len(windows) - 1) for i in range(len(windows))]
    y = lambda v: T + (hi - v) / (hi - lo) * (h - T - B)
    o = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="drift-title" class="drift">',
         '<title id="drift-title">Similarity of IB journal papers to the flagship journal of each neighbouring field, by five-year window</title>']
    for t in [0.86, 0.88, 0.90, 0.92, 0.94, 0.96, 0.98]:
        o.append(f'<line x1="{L}" x2="{w - R}" y1="{y(t):.1f}" y2="{y(t):.1f}" stroke="#E3E7E3"/>')
        o.append(f'<text x="{L - 8}" y="{y(t) + 4:.1f}" text-anchor="end" class="ax">{t:.2f}</text>')
    for i, win in enumerate(windows):
        o.append(f'<text x="{xs[i]:.1f}" y="{h - 12}" text-anchor="middle" class="ax">{win[:4]}</text>' if i % 2 == 0 else "")
    ends = []
    order = sorted(series, key=lambda k: k == highlight)          # highlight drawn last
    for k in order:
        vals = series[k]; hl = k == highlight
        col = "#B7701B" if hl else "#9AA39F"
        pts = [(xs[i], y(v)) for i, v in enumerate(vals) if v is not None]
        o.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{col}" '
                 f'stroke-width="{3 if hl else 2}" stroke-linejoin="round"/>')
        for i, v in enumerate(vals):
            if v is None: continue
            o.append(f'<circle cx="{xs[i]:.1f}" cy="{y(v):.1f}" r="{4 if hl else 3}" fill="{col}" stroke="#F6F7F4" stroke-width="1.5">'
                     f'<title>{escape(NAMES[k])}, {windows[i]}: {v:.3f}</title></circle>')
        ends.append([pts[-1][1], NAMES[k], hl])
    ends.sort()
    for i in range(1, len(ends)):                                   # keep end labels apart
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 15)
    for yy, name, hl in ends:
        o.append(f'<text x="{w - R + 10}" y="{yy + 4:.1f}" class="{"lab hl" if hl else "lab"}">{escape(name)}</text>')
    o.append("</svg>")
    return "".join(o)

def drift_table(windows, series):
    head = "".join(f'<th class="r">{w}</th>' for w in windows)
    rows = "".join(f'<tr><td>{escape(NAMES[k])}</td>' + "".join(f'<td class="r num">{"" if v is None else f"{v:.3f}"}</td>' for v in vals) + "</tr>"
                   for k, vals in series.items())
    return f'<table class="ui small"><thead><tr><th>Field</th>{head}</tr></thead><tbody>{rows}</tbody></table>'
