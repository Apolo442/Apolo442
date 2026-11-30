#!/usr/bin/env python3
"""Generate assets/stats.svg: GitHub stats rendered as terminal output.

Needs a token in GITHUB_TOKEN (the Actions token is enough; locally: GITHUB_TOKEN=$(gh auth token)).
Only public, non-fork repos are counted for languages, so local and CI runs agree.
"""
import json
import os
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "Apolo442")
TOKEN = os.environ["GITHUB_TOKEN"]

BG, BG1, FG, GRAY = "#1d2021", "#282828", "#ebdbb2", "#928374"
GREEN, YELLOW, AQUA, BLUE, ORANGE = "#b8bb26", "#fabd2f", "#8ec07c", "#83a598", "#fe8019"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}
"""


def gql():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


u = gql()
cc = u["contributionsCollection"]
repos = u["repositories"]["nodes"]
# each repo has the same weight (its language mix normalised), so one huge repo can't dominate
langs = {}
for r in repos:
    edges = r["languages"]["edges"]
    rsum = sum(e["size"] for e in edges)
    for e in edges:
        langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"] / rsum
total = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cc["contributionCalendar"]["weeks"]][-52:]

peak = max(weeks) or 1
rects = []  # (x, y_baseline_row_index, ...) filled in after layout

FS, LH, X = 14, 19, 22
rows = []  # list of [(text, color)]
P = [("apolo", GREEN), ("@", FG), ("fedora", AQUA), (" ~ ", BLUE), ("$ ", FG)]
rows.append(P + [("gh stats --user " + USER.lower(), FG)])
contrib = cc["contributionCalendar"]["totalContributions"]
stats = [
    ("contributions (1y)", f"{contrib:,}"),
    ("commits (1y)", f"{cc['totalCommitContributions']:,}"),
    ("private contribs", f"{cc['restrictedContributionsCount']:,}"),
    ("public repos", str(u["repositories"]["totalCount"])),
    ("stars", str(sum(r["stargazerCount"] for r in repos))),
    ("followers", str(u["followers"]["totalCount"])),
]
for k, v in stats:
    rows.append([(f"  {k:<20}", YELLOW), (v, FG)])
rows.append([])
rows.append([("  activity, last 52 weeks", GRAY)])
rows.append([("__SPARK__", FG)])
rows.append([])
rows.append(P + [("tokei --sort code ~/public  ", FG), ("# avg share per public repo", GRAY)])
BAR = 30
for name, size in top:
    pct = size / total
    fill = round(pct * BAR)
    rows.append([
        (f"  {name.lower():<12}", AQUA),
        (f"__BAR__{pct}", FG),
        (" " * BAR + f" {pct * 100:5.1f}%", FG),
    ])
stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M utc")
rows.append([])
rows.append([(f"  # refreshed {stamp} by github actions", GRAY)])

W = 900
H = 30 + 16 + len(rows) * LH + 8
body = []
y = 30 + 16
CW = FS * 0.6
for parts in rows:
    if parts and parts[0][0] == "__SPARK__":
        bw = 9
        for i, w in enumerate(weeks):
            h = 2 if w == 0 else 3 + w / peak * 15
            body.append(f'<rect x="{X + 2 * CW + i * (bw + 2):.1f}" y="{y + 3 - h:.1f}" width="{bw}" height="{h:.1f}" fill="{GREEN if w else "#3c3836"}"/>')
        y += LH
        continue
    bar = next((t for t, _ in parts if t.startswith("__BAR__")), None)
    if bar:
        pct = float(bar[7:])
        bx, full = X + 14 * CW, BAR * CW - 6
        body.append(f'<rect x="{bx:.1f}" y="{y - 11}" width="{full:.1f}" height="12" fill="#3c3836"/>')
        body.append(f'<rect x="{bx:.1f}" y="{y - 11}" width="{max(2, full * pct):.1f}" height="12" fill="{ORANGE}"/>')
        parts = [p for p in parts if not p[0].startswith("__BAR__")]
    if parts:
        spans = "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in parts)
        body.append(f'<text x="{X}" y="{y}">{spans}</text>')
    y += LH

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats for {USER}: {contrib} contributions in the last year">
<style>
  text {{ font-family: 'JetBrains Mono','Fira Code','DejaVu Sans Mono','Cascadia Mono',Menlo,Consolas,monospace; font-size: {FS}px; white-space: pre; }}
  .sb {{ font-size: 12px; }}
</style>
<rect width="{W}" height="{H}" rx="6" fill="{BG}" stroke="#3c3836" stroke-width="2"/>
<rect x="1" y="1" width="{W - 2}" height="22" rx="5" fill="{BG1}"/>
<text class="sb" x="12" y="16" fill="{GRAY}">[x]</text>
<text class="sb" x="{W / 2}" y="16" fill="{GRAY}" text-anchor="middle">apolo@fedora: ~  ─  stats</text>
{"".join(body)}
</svg>
'''
dest = Path(__file__).resolve().parent.parent / "assets" / "stats.svg"
dest.write_text(svg, encoding="utf-8")
print(f"wrote {dest} ({W}x{H}); {contrib} contributions, top: {[n for n, _ in top]}")
