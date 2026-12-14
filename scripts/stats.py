"""Draws stats.svg, a terminal window with live GitHub numbers. Standard library only."""
import datetime as dt
import html
import json
import os
import sys
import urllib.request

USER = os.environ.get("GH_USER", "caiohsampaio87")

QUERY = """query($login:String!){user(login:$login){
 followers{totalCount}
 contributionsCollection{contributionCalendar{totalContributions
  weeks{contributionDays{date contributionCount}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  totalCount nodes{stargazerCount
   languages(first:10){edges{size node{name}}}}}}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if "errors" in body:
        sys.exit(body["errors"])
    u = body["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    # an empty "today" does not break the streak yet
    if days and days[-1]["contributionCount"] == 0:
        days = days[:-1]
    streak = 0
    for d in reversed(days):
        if not d["contributionCount"]:
            break
        streak += 1
    sizes, stars = {}, 0
    for repo in u["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:4]
    return {
        "contributions": cal["totalContributions"],
        "streak": f"{streak} day" + ("" if streak == 1 else "s"),
        "repos": u["repositories"]["totalCount"],
        "stars": stars,
        "followers": u["followers"]["totalCount"],
        "langs": [(n, s / total) for n, s in top],
        "stamp": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def render(s):
    ink, dim, accent, green = "#ECE7DF", "#8C857C", "#D97757", "#9DBB84"
    rows = []

    def line(parts):
        spans = "".join(f'<tspan fill="{c}">{html.escape(str(t))}</tspan>' for t, c in parts)
        i = len(rows)
        rows.append(f'<text class="l" style="animation-delay:{i * .18:.2f}s" x="28" '
                    f'y="{72 + i * 24}" xml:space="preserve">{spans}</text>')

    line([("caio@london", green), (":~$ ", dim), ("./stats --live", ink)])
    for key, label in [("contributions", "contributions (1y)"), ("streak", "current streak"),
                       ("repos", "public repos"), ("stars", "stars"), ("followers", "followers")]:
        line([(f"  {label:.<24} ", dim), (s[key], ink)])
    line([("", ink)])
    line([("caio@london", green), (":~$ ", dim), ("top --languages", ink)])
    for name, share in s["langs"] or [("no data yet", 0)]:
        n = round(share * 24)
        line([(f"  {name[:12]:<13}", ink), ("█" * n, accent), ("░" * (24 - n), "#4A4540"),
              (f" {share:6.1%}", dim)])
    line([("", ink)])
    line([("✱ ", accent), (f"last sync: {s['stamp']}", dim)])
    h = 72 + len(rows) * 24 + 8
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="{h}" viewBox="0 0 640 {h}" role="img" aria-label="Live GitHub stats">
<style>text{{font:14px ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}}
.l{{opacity:0;animation:in .2s forwards}}@keyframes in{{to{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.l{{opacity:1;animation:none}}}}</style>
<rect width="640" height="{h}" rx="10" fill="#1F1D1B"/>
<circle cx="24" cy="22" r="6" fill="#D97757"/><circle cx="44" cy="22" r="6" fill="#D9B45B"/><circle cx="64" cy="22" r="6" fill="#9DBB84"/>
<text x="320" y="27" text-anchor="middle" fill="{dim}">caio — zsh</text>
{chr(10).join(rows)}
</svg>
'''


if __name__ == "__main__":
    if "--placeholder" in sys.argv:
        data = dict.fromkeys(["contributions", "streak", "repos", "stars", "followers"], "syncing…")
        data.update(langs=[], stamp="waiting for first run")
    else:
        data = fetch()
    with open("stats.svg", "w", encoding="utf-8") as f:
        f.write(render(data))
