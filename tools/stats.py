import json
import os
import urllib.request

from pixels import DATA

LOGIN = "Akayashuu"
API = "https://api.github.com"
CACHE = DATA / "stats.json"
QUERY = """
query($login: String!) {
  user(login: $login) {
    pullRequests { totalCount }
    issues { totalCount }
    repositoriesContributedTo(contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) { totalCount }
  }
}
"""


def request(token, path, payload=None):
    call = urllib.request.Request(
        f"{API}{path}",
        data=None if payload is None else json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "akayashuu-readme",
        },
    )
    with urllib.request.urlopen(call, timeout=30) as response:
        return json.load(response)


def fetch(token):
    commits = request(token, f"/search/commits?q=author:{LOGIN}&per_page=1")["total_count"]
    result = request(token, "/graphql", {"query": QUERY, "variables": {"login": LOGIN}})
    if result.get("errors"):
        raise RuntimeError(f"GraphQL errors: {result['errors']}")
    user = result["data"]["user"]
    return {
        "commits": commits,
        "prs": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "contributed": user["repositoriesContributedTo"]["totalCount"],
    }


def cached():
    return json.loads(CACHE.read_text())


def refreshed():
    token = os.environ.get("STATS_TOKEN")
    if not token:
        raise SystemExit("STATS_TOKEN is not set")
    stats = fetch(token)
    CACHE.write_text(json.dumps(stats, indent=2) + "\n")
    return stats
