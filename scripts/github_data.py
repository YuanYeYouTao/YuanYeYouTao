"""Read the profile calendar and public, non-fork repository totals via gh."""

import json
import subprocess
from collections import Counter

QUERY = """
query($endCursor: String) {
  user(login: "YuanYeYouTao") {
    contributionsCollection {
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
    pages = json.loads(subprocess.check_output([
        "gh", "api", "graphql", "--paginate", "--slurp", "-f", f"query={QUERY}",
    ]))
    history = pages[0]["data"]["user"]["contributionsCollection"]
    repos = [
        repo for page in pages
        for repo in page["data"]["user"]["repositories"]["nodes"]
    ]
    languages = Counter()
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            languages[edge["node"]["name"]] += edge["size"]
    return {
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
        "primary": dict(Counter(
            r["primaryLanguage"]["name"] for r in repos if r["primaryLanguage"]
        ).most_common()),
    }
