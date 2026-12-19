"""Self-contained GitHub SVG. No fonts, scripts or image services to load."""

import itertools
import json
from datetime import date
from math import ceil, log1p
from pathlib import Path
from xml.sax.saxutils import escape

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FONTS = ASSETS / "fonts"
TILES = json.loads((ASSETS / "relics.json").read_text())

WHITE = "#fff7dd"
GOLD = "#ffdc86"
MUTED = "#b3ccc5"
GREEN = "#8ee9ba"
CELLS = 20

PIXEL = json.loads((FONTS / "jersey-10.json").read_text())
BOOK = json.loads((FONTS / "crimson-pro.json").read_text())


class Labels:
    """Share one outline per glyph. Raw GitHub SVGs can block even embedded web fonts."""

    def __init__(self):
        self.paths = {}

    def line(self, x, y, content, size, color, align="start", cls="", limit=None):
        label = str(content)
        face = PIXEL if cls else BOOK
        glyphs = face["glyphs"]
        if any(char not in glyphs for char in label):
            # GitHub may introduce a language name outside the Latin subset.
            return (
                f'<text x="{x}" y="{y}" font-family="serif" font-size="{size}" '
                f'fill="{color}" text-anchor="{align}">{escape(label)}</text>'
            )
        scale = size / face["units"]
        spacing = {"small": 1.25, "cap": 0.28, "num": 0.6}.get(cls, 0) / scale
        marks = []
        pos = 0.0
        for char in label:
            advance, path = glyphs[char]
            if path:
                key = ("q" if cls else "b") + str(ord(char))
                self.paths[key] = path
                marks.append(f'<use href="#{key}" x="{round(pos)}"/>')
            pos += advance + spacing
        width = max(0, pos - spacing)
        if limit and width * scale > limit:
            scale = limit / width
        start = x - width * scale * {"start": 0, "middle": 0.5, "end": 1}[align]
        body = "".join(marks)
        if cls == "num":
            body = f'<g fill="#846139" transform="translate(0 {round(2 / scale)})">{body}</g>' + body
            color = "url(#ivory)"
        return (
            f'<g transform="translate({start:.2f} {y}) scale({scale:.7f})" fill="{color}">'
            f"<desc>{escape(label)}</desc>{body}</g>"
        )

    def definitions(self):
        return (
            "<defs>"
            + "".join(f'<path id="{key}" d="{path}"/>' for key, path in self.paths.items())
            + "</defs>"
        )


# Each image travels independently of the repository. Carry both notices and the shared OFL.
jersey = (FONTS / "jersey-10-OFL.txt").read_text()
crimson = (FONTS / "crimson-pro-OFL.txt").read_text()
notices = jersey.splitlines()[0] + "\n" + crimson
TYPE = f"<metadata>{escape(notices)}</metadata>\n<style>{(ASSETS / 'panel.css').read_text()}</style>"

STYLE = (
    """
<defs>
 <linearGradient id="forest" x1="0" y1="0" x2=".65" y2="1">
   <stop stop-color="#183932"/><stop offset=".53" stop-color="#11292b"/><stop offset="1" stop-color="#101f25"/>
 </linearGradient>
 <linearGradient id="gold" x2="0" y2="1">
   <stop stop-color="#fffee0"/><stop offset=".43" stop-color="#ffe18d"/>
   <stop offset=".46" stop-color="#f3ac42"/><stop offset=".9" stop-color="#ffc254"/><stop offset="1" stop-color="#fff39f"/>
 </linearGradient>
 <linearGradient id="ivory" x2="0" y2="1">
   <stop stop-color="#fffff2"/><stop offset=".62" stop-color="#fff4cc"/><stop offset="1" stop-color="#f4cf86"/>
 </linearGradient>
 <clipPath id="shield"><path d="M0-54L43-31V3Q44 36 0 53Q-44 36-43 3V-31Z"/></clipPath>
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
"""
    + TYPE
)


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


def spark(x, y, delay, scale=1):
    return (
        f'<g transform="translate({x} {y}) scale({scale})">'
        f'<g class="twinkle" opacity="0" style="--at:{delay}ms"><use href="#spark"/></g></g>'
    )


def crest(x, y, scale, rank, finish, labels):
    size = {1: 94, 2: 64, 3: 42}[len(rank)]
    letter = labels.line(0, int(size * 0.27), rank, size, "url(#gold)", "middle", "rank", 58)
    return f"""
<g transform="translate({x} {y}) scale({scale})">
 <circle r="86" fill="url(#halo)"/>
 <g class="feathers"><use href="#wing"/></g>
 <g transform="scale(-1 1)"><g class="feathers"><use href="#wing"/></g></g>
 <g class="seal">
 <path d="M0-52L43-29V5Q44 38 0 55Q-44 38-43 5V-29Z" fill="#603c24" stroke="#1b1e1c" stroke-width="3"/>
 <path d="M0-54L43-31V3Q44 36 0 53Q-44 36-43 3V-31Z" fill="url(#gold)"/>
 <path d="M0-48L38-27V2Q38 32 0 47Q-38 32-38 2V-27Z" fill="#322326"/>
 <path d="M0-43L34-24V2Q34 28 0 42Q-34 28-34 2V-24Z" fill="#732d2d" stroke="#b78c54" stroke-width="1.8"/>
 <path d="M0-42L33-23V2Q33 27 0 40Z" fill="#4b2028"/>
 <g stroke="#32161b" stroke-width="{round(3 * PIXEL["units"] / size)}" paint-order="stroke">{letter}</g>
 <path d="M-8-51L0-60L8-51L0-42Z" fill="#87efd1" stroke="#f6d576" stroke-width="2"/>
 <g clip-path="url(#shield)">
   <path class="shine" opacity="0" style="--at:{finish}ms" fill="#fffced" d="M13-60h17L-13 60h-17Z M36-60h5L-2 60h-5Z"/>
 </g>
 </g>
 {spark(0, -52, 300, 1.7)}{spark(38, -30, finish + 345, 1.8)}{spark(-46, 12, finish + 105, 1.1)}
 <use href="#spark" x="-49" y="-38"/><use href="#spark" x="57" y="22"/>
</g>"""


def experience(x, y, length, part):
    # Each cell lands on its own beat. The last one can be fractional.
    earned = part * CELLS
    count = ceil(earned)
    gap = 2
    width = (length + gap) / CELLS - gap
    end = length * part
    pieces = [
        f'<g transform="translate({x} {y + 5})">',
        (
            f'<linearGradient id="grass" gradientUnits="userSpaceOnUse" x2="{max(1, end):.2f}">'
            '<stop stop-color="#44d0a4"/><stop offset=".6" stop-color="#afea76"/>'
            '<stop offset="1" stop-color="#ffda70"/></linearGradient>'
        ),
        f'<rect x="-2" y="-8" width="{length + 4}" height="16" fill="#071b1b" stroke="#537565"/>',
    ]
    beats = [0]
    at = 410
    for i in range(CELLS):
        start = i * (width + gap)
        pieces.append(f'<rect x="{start:.2f}" y="-6" width="{width:.2f}" height="12" fill="#1e3936"/>')
        if i >= count:
            continue
        if i:
            at += 74 + max(0, 4 - (count - i)) ** 2 * 10
        beats.append(at)
        filled = min(1, earned - i) * width
        rect = f'x="{start:.2f}" y="-6" width="{filled:.3f}" height="12"'
        pieces.append(
            f'<g class="cell" style="--at:{at}ms">'
            f'<rect {rect} fill="url(#grass)"/>'
            f'<path d="M{start:.2f} -5h{filled:.3f}" stroke="#fffed1" opacity=".65"/>'
            f'<path d="M{start:.2f} 5h{filled:.3f}" stroke="#173629" stroke-width="2" opacity=".22"/>'
            f'<rect class="light" opacity="0" {rect} fill="#ffffe8"/></g>'
        )
        end = start + filled
    if count:
        pieces.extend([spark(round(end, 2), 0, at, 1.85), spark(round(end - 10, 2), -6, at + 60, 0.7)])
    pieces.append("</g>")
    return "".join(pieces), beats


def chart(counts, x, y, width):
    stride = width / len(counts)
    peak = log1p(max(counts)) or 1
    paths = [
        f'<path stroke="#51726a" stroke-dasharray="2 2" d="M{x} {y}h{width}"/>',
        f'<g transform="translate({x} {y})" stroke="{GREEN}" stroke-width="{max(0.7, stride * 0.75):.1f}">',
    ]
    # One path per fortnight, not one animated element per day.
    for start in range(0, len(counts), 14):
        bars = "".join(
            f"M{(i + 0.5) * stride:.1f} 0v-{31 * log1p(n) / peak:.1f}"
            for i, n in enumerate(counts[start : start + 14], start)
            if n
        )
        if bars:
            at = 420 + round(start / len(counts) * 760)
            paths.append(f'<path class="days" style="--at:{at}ms" d="{bars}"/>')
    return "".join(paths) + "</g>"


def artwork(d, mobile):
    w, h = (414, 614) if mobile else (920, 450)
    rank = d["rank"]
    svg = [
        (
            f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            'xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title" aria-describedby="details">'
        ),
        f'<title id="title">Activity rank {rank} · {d["total"]:,} contributions · {d["unlocked"]} achievements</title>',
        (
            f'<desc id="details">{d["commits"]:,} commits, {d["prs"]:,} pull requests, {d["issues"]:,} issues, '
            f"{d['stars']:,} stars, {int(d['xp']):,} XP. {d['active']} active days. "
            f"Current streak {d['current']} days, best streak {d['best']} days.</desc>"
        ),
        STYLE,
        '<rect width="100%" height="100%" fill="url(#forest)"/>',
        '<rect width="100%" height="100%" fill="url(#weave)"/>',
        f'<rect x="5" y="5" width="{w - 10}" height="{h - 10}" fill="none" stroke="#c59c59" stroke-width="2"/>',
        f'<rect x="9" y="9" width="{w - 18}" height="{h - 18}" fill="none" stroke="#79603a"/>',
    ]
    for x, y, rot in [(4, 4, 0), (w - 4, 4, 90), (w - 4, h - 4, 180), (4, h - 4, 270)]:
        svg.append(f'<use href="#corner" transform="translate({x} {y}) rotate({rot})"/>')

    labels = Labels()

    def text(x, y, content, size=16, color=MUTED, align="start", cls="", limit=None):
        svg.append(labels.line(x, y, content, size, color, align, cls, limit))

    def rule(x1, x2, y):
        svg.append(
            f'<path stroke="#846e45" d="M{x1} {y}H{x2}"/>'
            f'<path fill="#d4ae66" d="M{x1 - 3} {y}l3-3 3 3-3 3Z"/>'
        )

    left, right = (25, w - 25) if mobile else (36, w - 36)
    cx, cy, scale = (82, 83, 0.73) if mobile else (110, 94, 0.91)
    barx, bary = (165, 110) if mobile else (211, 117)
    bar, beats = experience(barx, bary, right - barx, min(1, d["xp"] / d["target"]))
    svg.append(crest(cx, cy, scale, rank, beats[-1], labels))
    text(cx, 149 if mobile else 170, "ACTIVITY RANK", 18 if mobile else 21, GOLD, "middle", "small")
    metrics = [
        (d["total"], "Contributions"),
        (d["commits"], "Commits"),
        (d["prs"], "Pull requests"),
        (d["issues"], "Issues"),
        (d["stars"], "Stars"),
    ]
    for i, (value, name) in enumerate(metrics):
        svg.append(f'<g class="stat" style="--at:{110 + 74 * i}ms">')
        if mobile and not i:
            text(164, 70, f"{value:,}", 56, WHITE, cls="num", limit=219)
            text(166, 94, name, 19, WHITE)
        else:
            x = (0, 60, 161, 257, 349)[i] if mobile else (270, 437, 606, 746, 853)[i]
            text(
                x,
                201 if mobile else 69,
                f"{value:,}",
                38 if mobile else 54,
                WHITE,
                "middle",
                "num",
                83 if mobile else 133,
            )
            label = "PRs" if mobile and name == "Pull requests" else name
            text(x, 224 if mobile else 94, label, 17 if mobile else 19, MUTED, "middle")
        svg.append("</g>")

    svg.append(bar)
    # Keep the target still while the counter follows the exact same beats as the cells.
    amount = int(d["xp"])
    size = 23 if mobile else 25
    span = amount if rank == "SSS" else d["target"]
    target = " XP" if rank == "SSS" else f" / {d['target']:,} XP"
    amount_end = barx + len(f"{amount:,}") * size * 0.43
    for i, (begin, end) in enumerate(itertools.pairwise(beats)):
        svg.append(
            f'<g class="tick" opacity="0" aria-hidden="true" style="--at:{begin}ms;--hold:{end - begin}ms">'
        )
        text(amount_end, bary + 40, f"{i * span // CELLS:,}", size, WHITE, "end", "cap")
        svg.append("</g>")
    svg.append(f'<g class="result" style="--at:{beats[-1]}ms">')
    text(amount_end, bary + 40, f"{amount:,}", size, WHITE, "end", "cap")
    svg.append("</g>")
    text(amount_end, bary + 40, target, size, WHITE, cls="cap")
    text(
        right,
        bary + 40,
        "MAX" if d["goal"] == rank else "NEXT  " + d["goal"],
        19 if mobile else 21,
        GOLD,
        "end",
        "small",
    )

    # Calendar counts and annual XP intentionally have separate labels.
    if mobile:
        svg.append(chart([n for _, n in d["days"]], left, 269, right - left))
        text(
            w // 2,
            296,
            f"{d['active']} active days   ·   {d['current']}d streak   ·   {d['best']}d best",
            18,
            WHITE,
            "middle",
            limit=right - left,
        )
    else:
        svg.append(chart([n for _, n in d["days"]], left, 216, 475))
        text(
            right,
            209,
            f"{d['active']} active days  ·  {d['current']}d streak  ·  {d['best']}d best",
            19,
            WHITE,
            "end",
            limit=right - 530,
        )

    header = 334 if mobile else 257
    text(left, header, "ACHIEVEMENTS", 22 if mobile else 24, GOLD, cls="small")
    scale_x = 255 if mobile else w // 2
    rule(left + (150 if mobile else 164), scale_x - 32, header - 6)
    rule(scale_x + 32, right - 68, header - 6)
    svg.append(f"""<g transform="translate({scale_x} {header - 6})" fill="url(#gold)"><g class="balance">
      <path d="M-17-7H17M0-12V9M-6 11H6" stroke="#d5b66c" stroke-width="2.2"/>
      <path d="M-22 4L-15-7L-8 4M8 4L15-7L22 4" fill="none" stroke="#edd48d" stroke-width="1.2"/>
      <path d="M-23 3H-7Q-15 14-23 3M7 3H23Q15 14 7 3M-6 11L0 6L6 11Z"/>
      <path d="M0-12L4-7L0-2L-4-7Z" fill="#98edbc" stroke="#ebc774" stroke-width="1.3"/>
    </g></g>""")
    text(right, header, f"{d['unlocked']} / {len(d['medals'])}", 24, GOLD, "end", "cap")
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
        if won:
            at = 830 + i * 120
            svg.append(f'<g transform="translate({x + sz // 2} {y + sz // 2})">')
            svg.append(f'<g class="relic" style="--at:{at}ms">')
            svg.append(tile(key, -side // 2, -side // 2, side / 16, True))
            svg.append("</g></g>")
            svg.append(spark(x + sz - 4, y + 4, at + 155, 1.2))
        else:
            svg.append(tile(key, x + gap, y + gap, side / 16, False))
        text(
            x + sz + 11,
            y + 18 if mobile else y + 21,
            name,
            21 if mobile else 25,
            WHITE if won else MUTED,
            cls="cap",
        )
        text(
            x + sz + 11, y + 38 if mobile else y + 43, desc, 16 if mobile else 18, MUTED if won else "#91aba8"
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
        text(w // 2, 574, languages, 17, WHITE, "middle", limit=right - left)
        text(w // 2, 595, window, 16, MUTED, "middle")
    else:
        text(left, 418, languages, 17, MUTED, limit=590)
        text(right, 418, window, 17, MUTED, "end")
    svg.insert(4, labels.definitions())
    return "\n".join(svg + ["</svg>", ""])
