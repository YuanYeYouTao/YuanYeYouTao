"""Read the profile calendar and public, non-fork repository totals via gh."""

import json
import os
import subprocess
from collections import Counter

QUERY = """
query($endCursor: String) {
  user(login: "YuanYeYouTao") {
    contributionsCollection {
      hasAnyRestrictedContributions
      commitContributionsByRepository(maxRepositories:100) { repository { isPrivate } }
      pullRequestContributionsByRepository(maxRepositories:100) { repository { isPrivate } }
      issueContributionsByRepository(maxRepositories:100) { repository { isPrivate } }
      pullRequestReviewContributionsByRepository(maxRepositories:100) { repository { isPrivate } }
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, after: $endCursor, ownerAffiliations: [OWNER],
                 privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        primaryLanguage { name }
        languages(first: 100, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def fetch() -> dict:
    """Use GitHub's default contribution window, as visible to the current token."""
    pages = json.loads(
        subprocess.check_output(
            [
                "gh",
                "api",
                "graphql",
                "--paginate",
                "--slurp",
                "-f",
                f"query={QUERY}",
            ]
        )
    )
    history = pages[0]["data"]["user"]["contributionsCollection"]
    repos = [repo for page in pages for repo in page["data"]["user"]["repositories"]["nodes"]]
    languages = Counter()
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            languages[edge["node"]["name"]] += edge["size"]
    stats = {
        "days": [
            (day["date"], day["contributionCount"])
            for week in history["contributionCalendar"]["weeks"]
            for day in week["contributionDays"]
        ],
        "commits": history["totalCommitContributions"],
        "prs": history["totalPullRequestContributions"],
        "issues": history["totalIssueContributions"],
        "reviews": history["totalPullRequestReviewContributions"],
        "stars": sum(repo["stargazerCount"] for repo in repos),
        "repos": len(repos),
        "languages": dict(languages.most_common()),
        "primary": dict(
            Counter(r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"]).most_common()
        ),
    }

    visible_private = any(
        entry["repository"]["isPrivate"]
        for key, groups in history.items()
        if key.endswith("ByRepository")
        for entry in groups
    )
    restricted = history["hasAnyRestrictedContributions"]
    has_private = restricted or visible_private
    if os.environ.get("PROFILE_AUTH") == "owner":
        if not has_private and os.environ.get("PRIVATE_ACTIVITY"):
            raise ValueError("Cannot verify private visibility with the configured profile reader")
        stats["official_private"] = has_private
    elif not visible_private and (snapshot := os.environ.get("PRIVATE_ACTIVITY")):
        # Restricted contributions count toward the calendar, not the visible breakdown.
        private = json.loads(snapshot)
        daily = dict(stats["days"])
        for key in ("commits", "prs", "issues", "reviews"):
            for day, count in private[key].items():
                if day in daily:
                    if not restricted:
                        daily[day] += count
                    stats[key] += count
        stats["days"] = list(daily.items())
        stats["breakdown_only"] = restricted
        stats["private_as_of"] = private["as_of"]
    return stats
