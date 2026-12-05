"""Build the compact Crow dashboard shown by the profile README."""
import base64
import json
import os
from collections import Counter
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
COLORS = {'Python': '#4386b5', 'JavaScript': '#f2df4e', 'PHP': '#777bb4',
          'CSS': '#b48bc5', 'HTML': '#ed512b', 'TypeScript': '#3178c6'}


# funcionamiento: una consulta paginada obtiene solo repositorios públicos propios.
def fetch_data():
    query = '''query($after: String) { user(login: "HeyAlexx") {
      followers { totalCount }
      repositories(first: 100, after: $after, privacy: PUBLIC, ownerAffiliations: OWNER) {
        pageInfo { hasNextPage endCursor }
        nodes { name isFork stargazerCount forkCount
          languages(first: 100) { edges { size node { name } } }
        }
      }
      contributionsCollection { contributionCalendar {
        totalContributions weeks { contributionDays { date contributionCount } }
      } }
    } }'''
    repos, after = [], None
    while True:
        req = Request('https://api.github.com/graphql',
            data=json.dumps({'query': query, 'variables': {'after': after}}).encode(),
            headers={'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN'],
                     'Content-Type': 'application/json', 'User-Agent': 'HeyAlexx-Crow'})
        with urlopen(req, timeout=30) as response:
            result = json.load(response)
        if result.get('errors'):
            raise RuntimeError('GitHub query failed; previous dashboard preserved.')
        user = result['data']['user']
        repos.extend(user['repositories']['nodes'])
        page = user['repositories']['pageInfo']
        if not page['hasNextPage']:
            break
        after = page['endCursor']
    return {'followers': user['followers']['totalCount'], 'repos': repos,
            'calendar': user['contributionsCollection']['contributionCalendar']}


def t(x, y, value, size=16, color='#c1d1db', extra=''):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" {extra}>{escape(str(value))}</text>'


def panel(x, y, w, h, fill='url(#panel)'):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="24" fill="{fill}"/>'


def image_data(name):
    mime = 'gif' if name.endswith('.gif') else 'png'
    data = base64.b64encode((ROOT / 'assets' / name).read_bytes()).decode()
    return f'data:image/{mime};base64,{data}'


# explicación código: todo el diseño comparte un lienzo para fijar proporciones y columnas.
def render(data, stamp):
    calendar = data['calendar']
    weeks = calendar['weeks']
    days = [d for week in weeks for d in week['contributionDays']]
    dates = [date.fromisoformat(d['date']) for d in days]
    if not 1 <= len(weeks) <= 54 or dates != sorted(set(dates)):
        raise ValueError('Invalid calendar')
    if any(not isinstance(d['contributionCount'], int) or d['contributionCount'] < 0 for d in days):
        raise ValueError('Invalid contribution count')
    if not isinstance(calendar['totalContributions'], int) or calendar['totalContributions'] < 0:
        raise ValueError('Invalid total')
    active_weeks = [sum(d['contributionCount'] for d in w['contributionDays']) > 0 for w in weeks]
    streak = 0
    for active in reversed(active_weeks if active_weeks[-1] else active_weeks[:-1]):
        if not active: break
        streak += 1
    best = run = 0
    for d in days:
        run = run + 1 if d['contributionCount'] else 0
        best = max(best, run)
    daily = 0
    for d in reversed(days if days[-1]['contributionCount'] else days[:-1]):
        if not d['contributionCount']: break
        daily += 1
    languages = Counter()
    repos = data['repos']
    for repo in repos:
        if not repo['isFork']:
            for edge in repo['languages']['edges']:
                languages[edge['node']['name']] += edge['size']
    language_total = sum(languages.values())
    label = 'font-family="monospace" font-weight="bold" letter-spacing="2"'
    bold = 'font-weight="bold"'
    out = [panel(0,0,900,480,'#090f15'),panel(20,20,860,340,'url(#sky)')]
    out += [t(42,56,'CODE PET · @HEYALEXX',11,'#a0e4d1',label),
        '<rect x="744" y="38" width="112" height="24" rx="12" fill="#125b3a"/>',
        t(759,54,f'STREAK {min(streak,13)}/13',10,'#a5edb7',bold)]
    for i in range(26):
        x, y = 65+(i*137)%770, 78+(i*47)%245
        out.append(f'<circle cx="{x}" cy="{y}" r="{1 if i%4 else 1.8}" fill="{["#376576","#75b6b0","#d6b66d"][i%3]}"/>')
    out += ['<path d="M20 343 Q450 238 880 343V360H20Z" fill="#071e29"/>',
        '<ellipse cx="450" cy="302" rx="54" ry="9" fill="#051923"/>',
        f'<image href="{image_data("crow.gif")}" x="341" y="66" width="218" height="236"/>']
    for i,(name,col) in enumerate([('Python','#4386b5'),('JavaScript','#f2df4e'),('PHP','#777bb4'),('CSS','#b48bc5')]):
        x=275+i*89
        out += [f'<rect x="{x}" y="324" width="82" height="24" rx="12" fill="#0c1b25" stroke="#355564"/>',
            f'<circle cx="{x+12}" cy="336" r="4" fill="{col}"/>',t(x+22,340,name,10,'#dde7ed')]
    total = calendar['totalContributions']
    out += [t(24,403,total,27,'#f3f5f7','font-style="italic" font-weight="bold"'),
        t(87,403,'contributions · Crow is keeping watch',13),
        t(24,432,'One commit at a time. One delivery closer.',11,'#78919f','font-family="monospace"'),
        t(534,385,f'STREAK / {streak} ACTIVE WEEKS',10,'#90a6b4',label)]
    for i in range(13):
        out.append(f'<rect x="{534+i*25}" y="397" width="21" height="15" rx="3" fill="{("#357ca3" if i<min(streak,13) else "#1d2c3d")}"/>')
    out += [t(24,516,'My pet keeps me company through every idea, experiment and commit.',13),
            t(24,540,'A curious courier. A growing collection of things to build.',13)]
    out += [panel(0,570,900,218),t(36,615,'PET OWNER',11,'#a0e4d1',label),
        t(36,664,'Alexander',31,'#f2f3f4',bold),t(36,699,'Developer & Designer · Systems Engineering student',15),
        t(36,748,f'Costa Rica · {data["followers"]} followers · {len(repos)} repositories · {sum(r["stargazerCount"] for r in repos)} stars',11,'#9ab2c3','font-family="monospace"'),
        '<circle cx="800" cy="679" r="68" fill="#d8bd7a"/>',
        f'<image href="{image_data("avatar.png")}" x="736" y="615" width="128" height="128" clip-path="url(#avatar)"/>']
    for x,name,lang,col,num in [(0,'Aplication','Python','#4386b5','01'),(450,'CodeAlex','TypeScript','#3178c6','02')]:
        repo=next((r for r in repos if r['name']==name),None)
        stars, forks=(repo['stargazerCount'],repo['forkCount']) if repo else (0,0)
        out += [panel(x,808,435,208),t(x+30,855,'TOY '+num,11,'#a0e4d1',label),
            t(x+30,894,name,21,'#f2f3f4',bold),t(x+30,924,'A project in progress.',14),
            t(x+30,981,f'★ {stars}  ·  ⑂ {forks}',12,'#90a8b8'),
            f'<circle cx="{x+164}" cy="977" r="5" fill="{col}"/>',t(x+177,982,lang,12)]
    out += [panel(0,1040,900,296),t(36,1087,'WHAT IT EATS',11,'#a0e4d1',label)]
    for i,(name,size) in enumerate(languages.most_common(5)):
        y=1127+i*40; col=COLORS.get(name,'#9fafd0'); pct=size/language_total*100 if language_total else 0
        out += [f'<rect x="38" y="{y-14}" width="20" height="20" rx="4" fill="{col}"/>',t(72,y+1,name,14,'#e4edf3',bold),
            f'<rect x="235" y="{y-13}" width="550" height="17" rx="8" fill="#223945"/>',
            f'<rect x="235" y="{y-13}" width="{550*pct/100:.2f}" height="17" rx="8" fill="{col}"/>',
            t(860,y+1,f'{pct:.0f}%',12,'#c1d1db','text-anchor="end" font-family="monospace"')]
    out += [panel(0,1358,900,278),t(36,1403,'CARE LOG · 26 WEEKS',11,'#a0e4d1',label)]
    colors=['#183743','#14636d','#19989b','#44cbb6','#b1f1d1']
    for i,week in enumerate(weeks[-26:]):
        for d in week['contributionDays']:
            n=d['contributionCount']; level=0 if n==0 else 1 if n<3 else 2 if n<6 else 3 if n<10 else 4
            row=(date.fromisoformat(d['date']).weekday()+1)%7
            out.append(f'<rect x="{36+i*17}" y="{1438+row*17}" width="14" height="14" rx="2" fill="{colors[level]}"><title>{d["date"]}: {n} contributions</title></rect>')
    for y,heading,value in [(1443,'FED IN A ROW',f'{daily} '+('day' if daily==1 else 'days')),(1508,'BEST STREAK',f'{best} days'),(1573,'MEALS / LAST YEAR',total)]:
        out += [t(530,y,heading,10,'#91acbc',label),t(530,y+27,value,23,'#f2f3f4',bold)]
    out += [t(24,1673,'Crow · fed by my real contributions',11,'#8aa6b5'),t(876,1673,'Updated '+stamp+' UTC',10,'#8aa6b5','text-anchor="end"')]
    return '''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="1700" viewBox="0 0 900 1700" role="img" aria-labelledby="title desc"><title id="title">HeyAlexx · Crow code pet dashboard</title><desc id="desc">Crow, Alexander's profile, two projects, public repository language percentages and a 26-week contribution calendar.</desc><defs><linearGradient id="panel" x2="1" y2="1"><stop stop-color="#123b4b"/><stop offset="1" stop-color="#091b24"/></linearGradient><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#0d2c3e"/><stop offset="1" stop-color="#081e29"/></linearGradient><clipPath id="avatar"><circle cx="800" cy="679" r="64"/></clipPath></defs><rect width="900" height="1700" rx="24" fill="#0b1115"/><g font-family="Arial,sans-serif">'''+''.join(out)+'</g></svg>'


def main():
    import sys
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')) if len(sys.argv)>1 else fetch_data()
    svg = render(data, datetime.now(timezone.utc).strftime('%Y-%m-%d'))
    path = ROOT/'assets/profile.svg'
    tmp = path.with_suffix('.svg.tmp')
    tmp.write_text(svg, encoding='utf-8')
    tmp.replace(path)


if __name__ == '__main__':
    main()
