"""Render the two public profile images and linked statistics with no network assets."""

import argparse
import json
from datetime import date
from math import log1p
from pathlib import Path
from xml.sax.saxutils import escape

from github_data import fetch

INK = "#fff9ed"
MUTED = "#bbcee6"
SUN = "#ffcc8c"
COLORS = ("#83cffe", SUN, "#c2b5fe")


def streaks(counts):
    current = best = 0
    # An empty final day is still in progress on the calendar.
    for n in counts if counts[-1] else counts[:-1]:
        current = current + 1 if n else 0
        best = max(current, best)
    return current, best


def top_languages(languages):
    total = sum(languages.values())
    top = list(languages.items())[:2]
    rest = total - sum(x[1] for x in top)
    if rest:
        top.append(("Other", rest))
    return [(k, n / total) for k, n in top]


def label(d):
    return date.fromisoformat(d).strftime("%b %d, %Y")


def artwork(data, mobile):
    days = data["days"]
    counts = [n for _, n in days]
    current, best = streaks(counts)
    active = sum(n > 0 for n in counts)
    start, end = (label(days[k][0]) for k in (0, -1))
    w, h, pad = (400, 406, 22) if mobile else (900, 286, 34)
    usable = w - pad * 2
    svg = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           'xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="title">',
           f'<title id="title">GitHub activity from {start} to {end}</title>', """
<defs>
  <linearGradient id="sky" x2="1" y2="0.4">
    <stop stop-color="#091934"/>
    <stop offset="0.64" stop-color="#122951"/>
    <stop offset="1" stop-color="#182b4c"/>
  </linearGradient>
  <linearGradient id="sea">
    <stop stop-color="#709dff"/>
    <stop offset=".54" stop-color="#83d7ff"/>
    <stop offset=".78" stop-color="#ffdcab"/>
    <stop offset="1" stop-color="#ff9d75"/>
  </linearGradient>
</defs>
<style>
  text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Arial,sans-serif}
  .num{font-family:Georgia,'Times New Roman',serif;font-variant-numeric:lining-nums}
</style>""",
           f'<rect width="{w}" height="{h}" rx="13" fill="url(#sky)"/>']

    def text(x, y, content, size=15, color=MUTED, anchor="start", kind=""):
        svg.append(f'<text x="{x:g}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
                   f'fill="{color}" class="{kind}">{escape(str(content))}</text>')

    values = [(sum(counts), "Contributions"), (data["commits"], "Commits"),
              (data["prs"], "Pull requests"), (data["issues"], "Issues"),
              (data["stars"], "Stars · total")]
    if mobile:
        text(pad, 42, f"{sum(counts):,}", 31, INK, kind="num")
        text(pad, 63, "Contributions", 15)
        text(w-pad, 48, f"{start}  –  {end}", 14, anchor="end")
        for i, (n, name) in enumerate(values[1:]):
            x = pad + (usable + 6) * i / 4
            text(x, 198, f"{n:,}", 26, SUN if i == 3 else INK, kind="num")
            text(x, 219, "PRs" if i == 1 else name, 14)
    else:
        for (n, name), x in zip(values, (pad, 232, 404, 584, 750)):
            text(x, 54, f"{n:,}", 37, SUN if name.startswith("Stars") else INK, kind="num")
            text(x, 79, name, 16)

    # A zero day is a dot. Use a logarithmic scale to retain quiet days next to spikes.
    mid, amp = (112, 36) if mobile else (144, 39)
    stride = usable / len(counts)
    peak = log1p(max(counts)) or 1
    signal, dots = [], []
    for i, n in enumerate(counts):
        x = pad + (i + .5) * stride
        if n:
            size = amp * log1p(n) / peak
            signal.append(f"M{x:.1f},{mid-size:.1f}v{2*size:.1f}")
        elif not mobile or i % 3 == 0:
            dots.append(f"M{x:.1f},{mid}v.1")
    svg.append(f'<path d="{"".join(dots)}" stroke="#627ca6" stroke-width="1.25" stroke-linecap="round"/>')
    svg.append(f'<path d="{"".join(signal)}" stroke="url(#sea)" stroke-width="{stride*.68:.2f}" stroke-linecap="round"/>')
    if mobile:
        for y, name, v in [(260, "Active days", active), (285, "Current streak", current),
                           (310, "Longest streak", best)]:
            text(pad, y, name, 16)
            text(w-pad, y, f"{v} days" if v != 1 else "1 day", 16, INK, "end")
    else:
        text(pad, 209, f"{start}   –   {end}", 15)
        text(w-pad, 209, f"{active} active days     ·     {current}d streak     ·     {best}d longest",
             15, INK, "end")

    x, y = pad, 335 if mobile else 232
    for i, (language, share) in enumerate(top_languages(data["languages"])):
        width = share * usable
        color = COLORS[i]
        svg.append(f'<rect x="{x:.1f}" y="{y}" width="{width:.1f}" height="4" fill="{color}"/>')
        x += width
        left = (22, 144, 294)[i] if mobile else (pad, 208, 402)[i]
        svg.append(f'<circle cx="{left+4}" cy="{y+26}" r="4" fill="{color}"/>')
        pct = f"{share:.1%}" if share != 1 else "100%"
        name = language[:9] + "…" if mobile and len(language) > 10 else language
        text(left+15, y+31, f"{name} {pct}", 13 if mobile else 15, INK)
    text(w-pad, 389 if mobile else 263, f'{data["repos"]} public repos · excluding forks',
         13 if mobile else 14, MUTED, "end")
    return "\n".join(svg + ["</svg>", ""])


def report(data):
    start, end = data["days"][0][0], data["days"][-1][0]
    counts = [n for _, n in data["days"]]
    current, best = streaks(counts)
    total = sum(data["languages"].values())
    rows = ["# 遠野 · GitHub activity", "", "![Activity](./activity.svg)", "",
            f"GitHub contribution calendar from {start} to {end}. "
            "Each bar shows one day on a logarithmic scale. Dots mark quiet days.", "",
            "| Contributions | Commits | Pull requests | Issues | Reviews |",
            "|---:|---:|---:|---:|---:|",
            f'| {sum(counts):,} | {data["commits"]:,} | {data["prs"]:,} | {data["issues"]:,} | {data["reviews"]:,} |',
            "", f"Active on {sum(n > 0 for n in counts)} days. Current streak {current} days, best in this window {best} days. "
            "An empty final day does not break the streak until the calendar advances.", "",
            "## Public repositories", "",
            f'{data["stars"]:,} stars across {data["repos"]} owned public repositories, excluding forks. '
            "Stars and language counts are current totals. Primary language counts omit unclassified repositories.",
            "", "| Language | Code bytes | Share | Repos where primary |", "|:---|---:|---:|---:|"]
    for lang, size in data["languages"].items():
        rows.append(f'| {escape(lang)} | {size:,} | {size/total:.2%} | {data["primary"].get(lang, 0)} |')
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, help="Render a saved aggregate without accessing GitHub")
    args = parser.parse_args()
    stats = json.loads(args.snapshot.read_text()) if args.snapshot else fetch()
    assets = Path("assets")
    assets.mkdir(exist_ok=True)
    for small, filename in [(False, "activity.svg"), (True, "activity-mobile.svg")]:
        (assets / filename).write_text(artwork(stats, small), encoding="utf-8")
    (assets / "README.md").write_text(report(stats), encoding="utf-8")
