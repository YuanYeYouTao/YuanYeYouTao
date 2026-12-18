"""Self-contained GitHub SVG. No fonts, scripts or image services to load."""

import json
from datetime import date
from math import log1p
from pathlib import Path
from xml.sax.saxutils import escape

TILES = json.loads((Path(__file__).resolve().parents[1] / "assets/relics.json").read_text())
WHITE = "#fff7dd"
GOLD = "#ffdc86"
MUTED = "#b3ccc5"
GREEN = "#8ee9ba"

STYLE = """
<defs>
 <linearGradient id="forest" x1="0" y1="0" x2=".65" y2="1">
   <stop stop-color="#183932"/><stop offset=".53" stop-color="#11292b"/><stop offset="1" stop-color="#101f25"/>
 </linearGradient>
 <linearGradient id="gold" x2="0" y2="1">
   <stop stop-color="#fffee0"/><stop offset=".43" stop-color="#ffe18d"/>
   <stop offset=".46" stop-color="#f3ac42"/><stop offset=".9" stop-color="#ffc254"/><stop offset="1" stop-color="#fff39f"/>
 </linearGradient>
 <linearGradient id="grass">
   <stop stop-color="#4ac492"/><stop offset=".6" stop-color="#a9ec70"/><stop offset="1" stop-color="#f8da74"/>
 </linearGradient>
 <radialGradient id="halo">
   <stop stop-color="#fdc557" stop-opacity=".24"/><stop offset="1" stop-color="#fdc557" stop-opacity="0"/>
 </radialGradient>
 <pattern id="weave" patternUnits="userSpaceOnUse" width="8" height="8">
   <path d="M0 4L4 0M4 8L8 4" stroke="#b5dbcc" opacity=".035"/>
 </pattern>
 <g id="corner" fill="#e5ba67">
  <path d="M0 0H49V3H21V7H13V13H7V21H3V49H0Z M4 4V8H8V4Z" fill-rule="evenodd"/>
  <path d="M7 30V18H11V14H15V10H19V7H30V9H20V13H14V19H9V30Z"/>
  <path d="M4 4h4v4H4Z" fill="#fdf5ae"/>
 </g>
 <g id="spark" fill="#ffecaa"><path d="M-1-6h2v4h2v1h3v2H2v2H1v3h-2V2h-2V1h-3v-2h4v-2h1Z"/></g>
 <g id="wing">
  <path fill="url(#gold)" stroke="#4b381c" stroke-width="1.5" d="M40 -8h10v-4h10v-5h8v-5h9v8h-5v6h-5v5h-8v3h10v6h-7v5h-9v4h7v6h-7v5H38Z"/>
  <path fill="#99582b" d="M40 4L66 -8 49 4ZM36 16L56 9 47 16Z"/>
 </g>
</defs>
<style>
 text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif;font-variant-numeric:tabular-nums}
 .num{font-family:Georgia,'Times New Roman',serif;font-variant-numeric:lining-nums}
 .small{font-weight:600;letter-spacing:1.6px}
 .cap{font-weight:600}
</style>
"""


def tile(key, x, y, scale, unlocked):
    # Encode each sprite color as one path of horizontal runs.
    paths = {}
    for j, row in enumerate(TILES[key]):
        i = 0
        while i < len(row):
            k = i + 1
            while k < len(row) and row[k] == row[i]:
                k += 1
            if row[i] != ".":
                paths.setdefault(row[i], []).append(f"M{i} {j}h{k - i}v1H{i}Z")
            i = k
    pieces = [
        f'<g transform="translate({x} {y}) scale({scale})" shape-rendering="crispEdges" opacity="{1 if unlocked else 0.42}">'
    ]
    for index, runs in paths.items():
        color = TILES["colors"][index]
        pieces.append(f'<path fill="{color}" d="{"".join(runs)}"/>')
    return "".join(pieces) + "</g>"


def crest(x, y, scale, rank):
    size = {1: 66, 2: 43, 3: 32}[len(rank)]
    return f"""
<g transform="translate({x} {y}) scale({scale})">
 <circle r="86" fill="url(#halo)"/>
 <use href="#wing"/><use href="#wing" transform="scale(-1 1)"/>
 <path d="M0-52L43-29V5Q44 38 0 55Q-44 38-43 5V-29Z" fill="#603c24" stroke="#1b1e1c" stroke-width="3"/>
 <path d="M0-54L43-31V3Q44 36 0 53Q-44 36-43 3V-31Z" fill="url(#gold)"/>
 <path d="M0-48L38-27V2Q38 32 0 47Q-38 32-38 2V-27Z" fill="#322326"/>
 <path d="M0-43L34-24V2Q34 28 0 42Q-34 28-34 2V-24Z" fill="#732d2d" stroke="#b78c54" stroke-width="1.8"/>
 <path d="M0-42L33-23V2Q33 27 0 40Z" fill="#4b2028"/>
 <text class="num" y="{int(size * 0.34)}" text-anchor="middle" font-weight="bold" font-size="{size}"
       fill="url(#gold)" paint-order="stroke" stroke="#32161b" stroke-width="3">{rank}</text>
 <path d="M-8-51L0-60L8-51L0-42Z" fill="#87efd1" stroke="#f6d576" stroke-width="2"/>
 <use href="#spark" x="-49" y="-38"/><use href="#spark" x="57" y="22"/>
</g>"""


def chart(counts, x, y, width):
    stride = width / len(counts)
    peak = log1p(max(counts)) or 1
    bars = []
    for i, n in enumerate(counts):
        height = 31 * log1p(n) / peak
        if n:
            bars.append(f"M{x + (i + 0.5) * stride:.1f} {y}v-{height:.1f}")
    return (
        f'<path stroke="#51726a" stroke-dasharray="2 2" d="M{x} {y}h{width}"/>'
        f'<path stroke="{GREEN}" stroke-width="{max(0.7, stride * 0.75):.1f}" d="{"".join(bars)}"/>'
    )


def artwork(d, mobile):
    w, h = (414, 614) if mobile else (920, 450)
    rank = d["rank"]
    svg = [
        (
            f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            'xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title">'
        ),
        f'<title id="title">Activity rank {rank} · {d["total"]:,} contributions · {d["unlocked"]} achievements</title>',
        STYLE,
        '<rect width="100%" height="100%" fill="url(#forest)"/>',
        '<rect width="100%" height="100%" fill="url(#weave)"/>',
        f'<rect x="5" y="5" width="{w - 10}" height="{h - 10}" fill="none" stroke="#c59c59" stroke-width="2"/>',
        f'<rect x="9" y="9" width="{w - 18}" height="{h - 18}" fill="none" stroke="#79603a"/>',
    ]
    for x, y, rot in [(4, 4, 0), (w - 4, 4, 90), (w - 4, h - 4, 180), (4, h - 4, 270)]:
        svg.append(f'<use href="#corner" transform="translate({x} {y}) rotate({rot})"/>')

    def text(x, y, content, size=16, color=MUTED, align="start", cls=""):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
            f'fill="{color}" class="{cls}">{escape(str(content))}</text>'
        )

    def rule(x1, x2, y):
        svg.append(
            f'<path stroke="#846e45" d="M{x1} {y}H{x2}"/>'
            f'<path fill="#d4ae66" d="M{x1 - 3} {y}l3-3 3 3-3 3Z"/>'
        )

    left, right = (25, w - 25) if mobile else (36, w - 36)
    cx, cy, scale = (82, 83, 0.73) if mobile else (110, 94, 0.91)
    svg.append(crest(cx, cy, scale, rank))
    text(cx, 150 if mobile else 170, "ACTIVITY RANK", 12 if mobile else 13, GOLD, "middle", "small")
    metrics = [
        (d["total"], "Contributions"),
        (d["commits"], "Commits"),
        (d["prs"], "Pull requests"),
        (d["issues"], "Issues"),
        (d["stars"], "Stars"),
    ]
    if mobile:
        text(164, 68, f"{d['total']:,}", 39, WHITE, cls="num")
        text(166, 92, "Contributions", 17, WHITE)
        for (value, name), x in zip(metrics[1:], (60, 161, 257, 349)):
            text(x, 201, f"{value:,}", 27, WHITE, "middle", "num")
            text(x, 222, "PRs" if name == "Pull requests" else name, 15, MUTED, "middle")
        barx, bary = 165, 110
    else:
        for (value, name), x in zip(metrics, (270, 437, 606, 746, 853)):
            text(x, 69, f"{value:,}", 38, WHITE, "middle", "num")
            text(x, 94, name, 17, MUTED, "middle")
        barx, bary = 211, 117

    length = right - barx
    part = min(1, d["xp"] / d["target"])
    svg.append(f'<rect x="{barx}" y="{bary}" width="{length}" height="10" fill="#081b1c" stroke="#506761"/>')
    svg.append(f'<rect x="{barx}" y="{bary}" width="{round(length * part)}" height="10" fill="url(#grass)"/>')
    svg.append(f'<path d="M{barx} {bary + 1}h{round(length * part)}" stroke="#fbffe1" opacity=".5"/>')
    for i in range(1, 20):
        svg.append(f'<path d="M{barx + round(i * length / 20)} {bary}v10" stroke="#0d2827" opacity=".75"/>')
    text(
        barx,
        bary + 35,
        f"{int(d['xp']):,} / {d['target']:,} XP" if rank != "SSS" else f"{int(d['xp']):,} XP",
        15,
        WHITE,
        cls="cap",
    )
    text(right, bary + 35, "MAX" if d["goal"] == rank else "NEXT  " + d["goal"], 14, GOLD, "end", "small")

    # Calendar counts and annual XP intentionally have separate labels.
    if mobile:
        svg.append(chart([n for _, n in d["days"]], left, 269, right - left))
        text(
            w // 2,
            296,
            f"{d['active']} active days   ·   {d['current']}d streak   ·   {d['best']}d best",
            16,
            WHITE,
            "middle",
        )
    else:
        svg.append(chart([n for _, n in d["days"]], left, 216, 475))
        text(
            right,
            209,
            f"{d['active']} active days  ·  {d['current']}d streak  ·  {d['best']}d best",
            17,
            WHITE,
            "end",
        )

    header = 334 if mobile else 257
    text(left, header, "ACHIEVEMENTS", 15, GOLD, cls="small")
    scale_x = 255 if mobile else w // 2
    rule(left + 165, scale_x - 32, header - 6)
    rule(scale_x + 32, right - 68, header - 6)
    svg.append(f"""<g transform="translate({scale_x} {header - 6})" fill="url(#gold)">
      <path d="M-17-7H17M0-12V9M-6 11H6" stroke="#d5b66c" stroke-width="2.2"/>
      <path d="M-22 4L-15-7L-8 4M8 4L15-7L22 4" fill="none" stroke="#edd48d" stroke-width="1.2"/>
      <path d="M-23 3H-7Q-15 14-23 3M7 3H23Q15 14 7 3M-6 11L0 6L6 11Z"/>
      <path d="M0-12L4-7L0-2L-4-7Z" fill="#98edbc" stroke="#ebc774" stroke-width="1.3"/>
    </g>""")
    text(right, header, f"{d['unlocked']} / {len(d['medals'])}", 17, GOLD, "end", "cap")
    for i, (key, name, desc, won) in enumerate(d["medals"]):
        col, row = (i % 2, i // 2) if mobile else (i % 3, i // 3)
        x = left + col * (188 if mobile else 291)
        y = header + 16 + row * (65 if mobile else 62)
        sz = 44 if mobile else 50
        border = "#cba665" if won else "#53635f"
        bg = "#193648" if won else "#172426"
        svg.append(
            f'<rect x="{x}" y="{y}" width="{sz}" height="{sz}" fill="#09191e" stroke="{border}"/>'
            f'<rect x="{x + 3}" y="{y + 3}" width="{sz - 6}" height="{sz - 6}" fill="{bg}"/>'
        )
        side = 32 if mobile else 40
        gap = (sz - side) // 2
        svg.append(tile(key, x + gap, y + gap, side / 16, won))
        text(
            x + sz + 11,
            y + 17 if mobile else y + 21,
            name,
            15 if mobile else 18,
            WHITE if won else MUTED,
            cls="cap",
        )
        text(
            x + sz + 11, y + 37 if mobile else y + 42, desc, 14 if mobile else 15, MUTED if won else "#91aba8"
        )

    def short(day):
        return date.fromisoformat(day).strftime("%b %Y")

    window = short(d["days"][0][0]) + " – " + short(d["days"][-1][0])
    lang = d["languages"]
    total = sum(lang.values())
    leaders = list(lang.items())[:2]
    languages = "   ·   ".join(f"{k} {v / total:.1%}" for k, v in leaders)
    if mobile:
        rule(left, right, 550)
        text(w // 2, 574, languages, 15, WHITE, "middle")
        text(w // 2, 594, window, 13, MUTED, "middle")
    else:
        text(left, 418, languages, 15, MUTED)
        text(right, 418, window, 15, MUTED, "end")
    return "\n".join(svg + ["</svg>", ""])
