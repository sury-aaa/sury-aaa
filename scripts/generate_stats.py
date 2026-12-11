"""Generate self-hosted stats SVGs for the profile README (no third-party image servers)."""
import os, json, html, datetime, urllib.request

USER = os.environ.get("GH_USER", "sury-aaa")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
BG, BORDER, TITLE, TEXT, MUTED, GREEN = "#0d1117", "#30363d", "#58a6ff", "#c9d1d9", "#8b949e", "#3fb950"
FONT = "-apple-system,Segoe UI,Helvetica,Arial,sans-serif"

QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount}
  contributionsCollection{
    totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount } } }
  }
  repositories(first:100, ownerAffiliations:OWNER, isFork:false){
    totalCount
    nodes{ stargazerCount languages(first:10, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } }
  }
}}"""

def fetch():
    if os.environ.get("MOCK"):
        import random; random.seed(3)
        d = datetime.date.today() - datetime.timedelta(days=370)
        weeks = []
        for _ in range(53):
            days = []
            for _ in range(7):
                days.append({"date": str(d), "contributionCount": random.choice([0,0,0,1,2,3,6])}); d += datetime.timedelta(days=1)
            weeks.append({"contributionDays": days})
        return {"followers": {"totalCount": 3}, "contributionsCollection": {
            "totalCommitContributions": 120, "totalPullRequestContributions": 4, "totalIssueContributions": 2,
            "contributionCalendar": {"totalContributions": 126, "weeks": weeks}},
            "repositories": {"totalCount": 4, "nodes": [
                {"stargazerCount": 1, "languages": {"edges": [{"size": 5000, "node": {"name": "Python", "color": "#3572A5"}}, {"size": 3000, "node": {"name": "HTML", "color": "#e34c26"}}, {"size": 800, "node": {"name": "JavaScript", "color": "#f1e05a"}}]}}]}}
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]["user"]

def esc(s): return html.escape(str(s))

def card(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="12" fill="{BG}" stroke="{BORDER}"/>'
            f'<text x="24" y="34" font-family="{FONT}" font-size="15" font-weight="600" fill="{TITLE}">{esc(title)}</text>'
            f'{body}</svg>')

def activity(u):
    weeks = u["contributionsCollection"]["contributionCalendar"]["weeks"]
    vals = [sum(d["contributionCount"] for d in wk["contributionDays"]) for wk in weeks][-26:]
    w, h, px, top, bot = 840, 220, 40, 60, 40
    mx = max(vals + [1]); n = len(vals)
    pts = [(px + i * (w - 2 * px) / max(n - 1, 1), h - bot - v / mx * (h - top - bot)) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{px},{h-bot} {line} {w-px},{h-bot}"
    grid = "".join(f'<line x1="{px}" x2="{w-px}" y1="{y}" y2="{y}" stroke="{BORDER}" stroke-dasharray="3 4"/>' for y in (top, (top + h - bot) / 2, h - bot))
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="{GREEN}"/>' for x, y in pts)
    total = u["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    body = (f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GREEN}" stop-opacity=".35"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></linearGradient></defs>'
            f'{grid}<polygon points="{area}" fill="url(#g)"/><polyline points="{line}" fill="none" stroke="{GREEN}" stroke-width="2.5" stroke-linejoin="round"/>{dots}'
            f'<text x="{w-24}" y="34" text-anchor="end" font-family="{FONT}" font-size="13" fill="{MUTED}">{total} contributions in the last year · weekly, last 26 weeks</text>')
    return card(w, h, "Contribution Activity", body)

def stats(u):
    c = u["contributionsCollection"]
    stars = sum(r["stargazerCount"] for r in u["repositories"]["nodes"])
    rows = [("Total contributions", c["contributionCalendar"]["totalContributions"]), ("Commits", c["totalCommitContributions"]),
            ("Pull requests", c["totalPullRequestContributions"]), ("Issues", c["totalIssueContributions"]),
            ("Public repos", u["repositories"]["totalCount"]), ("Stars earned", stars)]
    body = "".join(f'<text x="24" y="{66+i*24}" font-family="{FONT}" font-size="13.5" fill="{MUTED}">{esc(k)}</text>'
                   f'<text x="396" y="{66+i*24}" text-anchor="end" font-family="{FONT}" font-size="13.5" font-weight="600" fill="{TEXT}">{esc(v)}</text>' for i, (k, v) in enumerate(rows))
    return card(420, 190, "GitHub Stats", body)

def langs(u):
    tot = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            n = e["node"]; t = tot.setdefault(n["name"], [0, n["color"] or "#8b949e"]); t[0] += e["size"]
    items = sorted(tot.items(), key=lambda kv: -kv[1][0])[:6]
    s = sum(v[0] for _, v in items) or 1
    bar, x = "", 24.0
    for name, (sz, col) in items:
        wd = 372 * sz / s
        bar += f'<rect x="{x:.1f}" y="54" width="{wd:.1f}" height="8" fill="{col}"/>'; x += wd
    body = f'<clipPath id="c"><rect x="24" y="54" width="372" height="8" rx="4"/></clipPath><g clip-path="url(#c)">{bar}</g>'
    for i, (name, (sz, col)) in enumerate(items):
        cx, cy = 24 + (i % 2) * 190, 90 + (i // 2) * 28
        body += (f'<circle cx="{cx+5}" cy="{cy-4}" r="5" fill="{col}"/>'
                 f'<text x="{cx+16}" y="{cy}" font-family="{FONT}" font-size="13" fill="{TEXT}">{esc(name)} <tspan fill="{MUTED}">{100*sz/s:.1f}%</tspan></text>')
    if not items: body += f'<text x="24" y="90" font-family="{FONT}" font-size="13" fill="{MUTED}">No language data yet</text>'
    return card(420, 190, "Top Languages", body)

if __name__ == "__main__":
    u = fetch(); os.makedirs(OUT, exist_ok=True)
    for name, fn in (("activity.svg", activity), ("github-stats.svg", stats), ("top-langs.svg", langs)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f: f.write(fn(u))
    print("generated")
