"""Collect usage numbers for every Dhruva project and keep a running history.

GitHub only keeps 14 days of traffic data, so this runs daily and appends to
metrics/traffic.csv. Stars, forks and PyPI downloads go to metrics/summary.json.
Traffic needs a fine-grained token with read access to repository
Administration, stored as the TRAFFIC_TOKEN secret; everything else works
without it.
"""
import csv, json, os, sys, urllib.request, datetime

OWNER = "DhruvASharma2004"
REPOS = ["dhruva", "tppgen", "pvslm", "rareaccess", "protocollint", "genedesk",
         "SurvivalAudit", "PlasmidQC-Studio", "sphingomap", "sphingomap-cns",
         "rnaseq-de-benchmark"]
PYPI = ["protocollint"]


def get(url, token=None):
    req = urllib.request.Request(url, headers={"User-Agent": "dhruva-metrics",
                                               "Accept": "application/vnd.github+json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except Exception as e:  # keep going; one bad repo shouldn't stop the run
        print(f"warn: {url}: {e}", file=sys.stderr)
        return None


def main():
    gh = os.environ.get("GITHUB_TOKEN")
    traffic_token = os.environ.get("TRAFFIC_TOKEN")
    today = datetime.date.today().isoformat()
    os.makedirs("metrics", exist_ok=True)
    summary = {"updated": today, "repos": {}, "pypi": {}}

    for repo in REPOS:
        d = get(f"https://api.github.com/repos/{OWNER}/{repo}", gh)
        if d:
            summary["repos"][repo] = {"stars": d.get("stargazers_count", 0),
                                      "forks": d.get("forks_count", 0),
                                      "watchers": d.get("subscribers_count", 0)}

    for pkg in PYPI:
        d = get(f"https://pypistats.org/api/packages/{pkg}/recent")
        if d and "data" in d:
            summary["pypi"][pkg] = d["data"]

    totals = {"stars": sum(r["stars"] for r in summary["repos"].values()),
              "forks": sum(r["forks"] for r in summary["repos"].values()),
              "pypi_last_month": sum(p.get("last_month", 0) for p in summary["pypi"].values())}
    summary["totals"] = totals

    path = "metrics/traffic.csv"
    rows = {}
    if os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                rows[(r["date"], r["repo"])] = r
    if traffic_token:
        for repo in REPOS:
            v = get(f"https://api.github.com/repos/{OWNER}/{repo}/traffic/views", traffic_token) or {}
            c = get(f"https://api.github.com/repos/{OWNER}/{repo}/traffic/clones", traffic_token) or {}
            days = {}
            for x in v.get("views", []):
                days.setdefault(x["timestamp"][:10], {})["views"] = x["count"]
                days[x["timestamp"][:10]]["visitors"] = x["uniques"]
            for x in c.get("clones", []):
                days.setdefault(x["timestamp"][:10], {})["clones"] = x["count"]
            for day, n in days.items():
                rows[(day, repo)] = {"date": day, "repo": repo, "views": n.get("views", 0),
                                     "visitors": n.get("visitors", 0), "clones": n.get("clones", 0)}
    if rows:
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["date", "repo", "views", "visitors", "clones"])
            w.writeheader()
            for k in sorted(rows):
                w.writerow(rows[k])
        totals["repo_views_all_time"] = sum(int(r["views"]) for r in rows.values())
        totals["repo_clones_all_time"] = sum(int(r["clones"]) for r in rows.values())

    with open("metrics/summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    lines = [f"# Dhruva usage", "", f"Updated {today}. Collected automatically by `scripts/metrics.py`.", "",
             "| Project | Stars | Forks |", "|---|---|---|"]
    for repo, r in summary["repos"].items():
        lines.append(f"| {repo} | {r['stars']} | {r['forks']} |")
    lines += ["", "| Total | Value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in totals.items()]
    for pkg, p in summary["pypi"].items():
        lines.append(f"\nPyPI `{pkg}`: {p.get('last_day',0)} downloads yesterday, "
                     f"{p.get('last_week',0)} last week, {p.get('last_month',0)} last month.")
    with open("metrics/README.md", "w") as f:
        f.write("\n".join(lines) + "\n")
    print(json.dumps(totals))


if __name__ == "__main__":
    main()
