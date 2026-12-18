"""Local estimate for a gh account missing read:user.

Run with a private output path outside the repository. Only sparse per-day
totals leave memory. Keep the file out of Git and out of workflow logs.
Prefer GitHub's contributionsCollection when read:user is available.
"""

import argparse
import json
import os
import subprocess
from collections import Counter
from pathlib import Path


def pages(query, **variables):
    cmd = ["gh", "api", "graphql", "--paginate", "--slurp", "-f", f"query={query}"]
    for key, value in variables.items():
        cmd.extend(["-f", f"{key}={value}"])
    # Node IDs and private error details must stay out of logs on API failure.
    result = subprocess.run(cmd, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError("GitHub query failed; private activity snapshot retained")
    return [p["data"] for p in json.loads(result.stdout)]


def commit_days(account, start, end):
    # Scope to the default branch and pin each head for consistent pagination.
    refs = pages("""
      query($endCursor: String) {
        viewer {
          repositories(first:100, after:$endCursor, privacy:PRIVATE, isFork:false,
                       affiliations:[OWNER, COLLABORATOR, ORGANIZATION_MEMBER]) {
            pageInfo { endCursor hasNextPage }
            nodes { defaultBranchRef { target { id } } }
          }
        }
      }""")
    by_oid = {}
    for page in refs:
        for repo in page["viewer"]["repositories"]["nodes"]:
            ref = repo["defaultBranchRef"]
            if not ref:
                continue
            history = pages(
                """
              query($head:ID!, $author:ID!, $start:GitTimestamp!, $end:GitTimestamp!, $endCursor:String) {
                node(id:$head) {
                  ... on Commit {
                    history(first:100, after:$endCursor, since:$start, until:$end, author:{id:$author}) {
                      pageInfo { endCursor hasNextPage }
                      nodes { oid author { date } }
                    }
                  }
                }
              }""",
                head=ref["target"]["id"],
                author=account,
                start=start,
                end=end,
            )
            for batch in history:
                for item in batch["node"]["history"]["nodes"]:
                    by_oid[item["oid"]] = item["author"]["date"][:10]
    return Counter(by_oid.values())


def issue_days(login, first, last, reviews=False):
    """Count created issues/PRs or submitted reviews on private non-forks."""
    if reviews:
        terms = f"is:pr reviewed-by:{login} updated:>={first}"
        fields = """
          ... on PullRequest {
            repository { isFork isPrivate }
            reviews(first:100, author:$login) { totalCount nodes { submittedAt } }
          }"""
    else:
        terms = f"author:{login} created:{first}..{last}"
        fields = """
          ... on Issue { createdAt repository { isFork isPrivate } }
          ... on PullRequest { createdAt repository { isFork isPrivate } }"""
    search = """
      query($terms:String!, $endCursor:String{}) {{
        search(query:$terms, type:ISSUE, first:100, after:$endCursor) {{
          issueCount pageInfo {{ endCursor hasNextPage }}
          nodes {{ __typename {} }}
        }}
      }}""".format(", $login:String!" if reviews else "", fields)
    found = pages(search, terms="is:private " + terms, **({"login": login} if reviews else {}))
    nodes = [node for page in found for node in page["search"]["nodes"]]
    if len(nodes) != found[0]["search"]["issueCount"]:
        raise RuntimeError("GitHub search truncated the result; use the official read:user method")
    counts = {"reviews": Counter()} if reviews else {"prs": Counter(), "issues": Counter()}
    for node in nodes:
        if node["repository"]["isFork"] or not node["repository"]["isPrivate"]:
            continue
        if not reviews:
            key = "prs" if node["__typename"] == "PullRequest" else "issues"
            counts[key][node["createdAt"][:10]] += 1
        else:
            items = node["reviews"]
            if items["totalCount"] != len(items["nodes"]):
                raise RuntimeError("Incomplete review history; use the official read:user method")
            for review in items["nodes"]:
                if review["submittedAt"] and first <= review["submittedAt"][:10] <= last:
                    counts["reviews"][review["submittedAt"][:10]] += 1
    return counts


def private_activity():
    user = pages("""
      query {
        viewer {
          id login
          contributionsCollection { startedAt endedAt contributionCalendar { weeks { contributionDays { date } } } }
          repositories(first:1, privacy:PRIVATE, ownerAffiliations:[OWNER]) { totalCount }
        }
      }""")[0]["viewer"]
    if user["login"] != "YuanYeYouTao" or not user["repositories"]["totalCount"]:
        raise RuntimeError("Run locally as the profile owner with access to private repositories")
    history = user["contributionsCollection"]
    weeks = history["contributionCalendar"]["weeks"]
    first = weeks[0]["contributionDays"][0]["date"]
    last = weeks[-1]["contributionDays"][-1]["date"]
    counts = issue_days(user["login"], first, last)
    counts.update(issue_days(user["login"], first, last, reviews=True))
    counts["commits"] = commit_days(user["id"], history["startedAt"], history["endedAt"])
    return {"as_of": last, **counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    delta = private_activity()
    args.output.write_text(json.dumps(delta, separators=(",", ":")) + "\n", encoding="utf-8")
