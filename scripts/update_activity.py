"""Generate Crow's activity card using GitHub's contribution calendar."""
import json
import os
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
USER = "HeyAlexx"


# funcionamiento: consultamos GitHub y solo reemplazamos la tarjeta tras validar todo.
def fetch_calendar():
    query = """query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount } }
          }
        }
      }
    }"""
    payload = json.dumps({"query": query, "variables": {"login": USER}}).encode()
    request = Request("https://api.github.com/graphql", data=payload, headers={
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
        "User-Agent": "HeyAlexx-Crow-README",
        "Content-Type": "application/json",
    })
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub rejected the contribution query; previous card preserved.")
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]


# explicación código: las celdas representan actividad real, no un nivel de habilidad.
def render(calendar, updated):
    total = calendar["totalContributions"]
    if not isinstance(total, int) or total < 0:
        raise ValueError("Invalid contribution total")
    weeks = calendar["weeks"]
    if not 1 <= len(weeks) <= 54:
        raise ValueError("Invalid contribution calendar")
    days = [day for week in weeks for day in week["contributionDays"]]
    parsed = [date.fromisoformat(day["date"]) for day in days]
    if parsed != sorted(set(parsed)) or not all(
        isinstance(day["contributionCount"], int) and day["contributionCount"] >= 0
        for day in days
    ):
        raise ValueError("Invalid contribution days")
    colors = ["#183340", "#155465", "#168b91", "#43c8b4", "#b5f1cc"]
    cells = []
    for x, week in enumerate(weeks):
        for day in week["contributionDays"]:
            count = day["contributionCount"]
            level = 0 if count == 0 else 1 if count < 3 else 2 if count < 6 else 3 if count < 10 else 4
            y = (date.fromisoformat(day["date"]).weekday() + 1) % 7
            cells.append(f'<rect x="{32+x*15}" y="{102+y*15}" width="11" height="11" rx="2" fill="{colors[level]}"><title>{escape(day["date"])}: {count} contributions</title></rect>')
    start, end = parsed[0].isoformat(), parsed[-1].isoformat()
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="280" viewBox="0 0 900 280" role="img" aria-labelledby="title desc">
<title id="title">Crow's care log: {total} contributions</title>
<desc id="desc">GitHub contribution calendar from {start} to {end}. Updated {escape(updated)}.</desc>
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#103342"/><stop offset="1" stop-color="#091921"/></linearGradient></defs>
<rect width="900" height="280" rx="22" fill="url(#bg)"/>
<g font-family="monospace"><text x="32" y="38" fill="#96ddcb" font-size="12" letter-spacing="2">CARE LOG / GITHUB CALENDAR</text>
<text x="32" y="74" fill="#f3eee1" font-size="22" font-weight="bold">{total} contributions delivered</text>
<text x="868" y="73" text-anchor="end" fill="#9cb3be" font-size="11">{start} → {end}</text>
{''.join(cells)}
<text x="32" y="246" fill="#9cb3be" font-size="11">Every small delivery counts.</text>
<text x="868" y="246" text-anchor="end" fill="#9cb3be" font-size="10">Updated {escape(updated)} · UTC</text></g></svg>'''


def main():
    svg = render(fetch_calendar(), datetime.now(timezone.utc).strftime("%Y-%m-%d"))
    target = ROOT / "assets/activity.svg"
    temporary = target.with_suffix(".svg.tmp")
    temporary.write_text(svg, encoding="utf-8")
    temporary.replace(target)


if __name__ == "__main__":
    main()
