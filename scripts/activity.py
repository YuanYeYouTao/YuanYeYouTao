"""Build a self-contained profile card, its mobile version, and a readable log."""

import argparse
import json
from math import fsum, log2
from pathlib import Path
from xml.sax.saxutils import escape

from github_data import fetch
from panel import artwork

# Weekly points averaged over a full year, even for a new account.
TIERS = (("D", 0), ("C", 2), ("B", 4), ("A", 7), ("S", 10), ("SS", 15), ("SSS", 20))
WEEKS = 52


def score(data):
    counts = [n for _, n in data["days"]]
    current = best = 0
    for n in counts if counts[-1] else counts[:-1]:
        current = current + 1 if n else 0
        best = max(current, best)
    points = fsum(min(5, log2(1 + n)) for n in counts[-7 * WEEKS :])
    tier = max(i for i, (_, min_week) in enumerate(TIERS) if points >= WEEKS * min_week)
    rank = TIERS[tier][0]
    goal, threshold = TIERS[min(tier + 1, len(TIERS) - 1)]
    active = sum(n > 0 for n in counts)
    medals = [
        ("blade", "Tempered Steel", "2,000 commits", data["commits"] >= 2000),
        ("time", "Sands of Time", "60-day streak", best >= 60),
        ("map", "The Long Road", "100 active days", active >= 100),
        ("scroll", "Pact Keeper", "500 pull requests", data["prs"] >= 500),
        ("star", "Stargazer", "25 stars earned", data["stars"] >= 25),
        ("crown", "Crown of Dawn", "Reach rank SS", rank in ("SS", "SSS")),
    ]
    return dict(
        data,
        rank=rank,
        xp=points,
        target=threshold * WEEKS,
        goal=goal,
        active=active,
        current=current,
        best=best,
        medals=medals,
        total=sum(counts),
        unlocked=sum(m[-1] for m in medals),
    )


def report(d):
    start, end = d["days"][0][0], d["days"][-1][0]
    score_start = d["days"][-min(WEEKS * 7, len(d["days"]))][0]
    note = ""
    if "private_as_of" in d:
        note = (
            f"Includes an estimate of private activity through {d['private_as_of']}. "
            "The supplement counts authored default-branch commits by unique hash, opened pull requests "
            "and issues, and submitted reviews in private non-forks. Its dates and eligibility can differ "
            "from the GitHub calendar. Only aggregate results appear here."
        )
        if d.get("breakdown_only"):
            note = "Only the category counts are supplemented; the calendar and total are unchanged. " + note
    elif d.get("official_private"):
        note = "Includes private contributions as counted by GitHub for the account owner."
    else:
        note = "Counts reflect the contribution calendar available to the public workflow."
    milestones = "\n".join(
        f"| {name} | {rule} | {'Unlocked' if earned else 'Locked'} |" for _, name, rule, earned in d["medals"]
    )
    tiers = "\n".join(f"| {name} | {v} | {v * WEEKS} |" for name, v in TIERS)
    total = sum(d["languages"].values())
    langs = "\n".join(
        f"| {escape(lang)} | {size:,} | {size / total:.2%} | {d['primary'].get(lang, 0)} |"
        for lang, size in d["languages"].items()
    )
    return f"""# YuanYeYouTao · Activity log

![Activity](./activity.svg)

{start} – {end} · {d["active"]} active days · {d["current"]} days in the current streak · {d["best"]} days in the longest streak

| Contributions | Commits | Pull requests | Issues | Reviews |
|---:|---:|---:|---:|---:|
| {d["total"]:,} | {d["commits"]:,} | {d["prs"]:,} | {d["issues"]:,} | {d["reviews"]:,} |

{note}

The current day stays open until the calendar advances. The sparkline shows daily activity on a logarithmic scale.

## Activity rank · {d["rank"]}

From {score_start} through {end}, I earned **{d["xp"]:.2f} XP** or **{d["xp"] / WEEKS:.2f} XP per week**.
This personal scale tracks consistency over the last 52 weeks. It's independent of popularity and has no global leaderboard.

Daily XP = min(5, log₂(1 + contributions)). Days with 1, 3, 7, 15 and 31 contributions earn 1, 2, 3, 4 and 5 XP.
Only the calendar is scored. The commit and pull request counters add no extra XP.
The bar shows progress toward the next threshold. The full score determines the rank before display rounding.

| Rank | Minimum weekly average | Minimum XP over 52 weeks |
|:---|---:|---:|
{tiers}

## Achievements · {d["unlocked"]} of {len(d["medals"])}

These custom milestones reflect the current window. Stars count across all time.

| Achievement | Goal | Status |
|:---|:---|:---|
{milestones}

## Public repositories

{d["stars"]:,} stars across {d["repos"]} owned public repositories, excluding forks.
Language counts are current totals. Primary language counts omit unclassified repositories.

| Language | Code bytes | Share | Repos where primary |
|:---|---:|---:|---:|
{langs}

[Art credits](https://github.com/YuanYeYouTao/YuanYeYouTao/blob/main/ART.md)
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, help="Use a local aggregate instead of accessing GitHub")
    args = parser.parse_args()
    data = score(json.loads(args.snapshot.read_text()) if args.snapshot else fetch())
    assets = Path("assets")
    assets.mkdir(exist_ok=True)
    for mobile, filename in [(False, "activity.svg"), (True, "activity-mobile.svg")]:
        (assets / filename).write_text(artwork(data, mobile), encoding="utf-8")
    (assets / "README.md").write_text(report(data), encoding="utf-8")
