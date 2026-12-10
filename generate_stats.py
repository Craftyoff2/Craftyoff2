#!/usr/bin/env python3
"""Generate Craftyoff2 GitHub profile cards from GitHub APIs.

Uses the automatically provided GitHub Actions GITHUB_TOKEN; no personal access token required.
Requires Python 3.11+ standard library only.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
import json
import math
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

USER = os.getenv('PROFILE_USER', 'Craftyoff2')
TOKEN = os.getenv('GITHUB_TOKEN', '')
OUT = Path(__file__).resolve().parents[1] / 'assets' / 'stats'
OUT.mkdir(parents=True, exist_ok=True)

BG = '#100B18'
BORDER = '#43245A'
PINK = '#FF4FD8'
VIOLET = '#8F3CFF'
TEXT = '#F7EFFF'
MUTED = '#BDAACA'


def api(path: str):
    url = f'https://api.github.com{path}'
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'Crafty-Profile-Generator', 'X-GitHub-Api-Version': '2022-11-28'}
    if TOKEN:
        headers['Authorization'] = f'Bearer {TOKEN}'
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def graphql(query: str, variables: dict):
    if not TOKEN:
        raise RuntimeError('GITHUB_TOKEN is required for contribution calendar')
    payload = json.dumps({'query': query, 'variables': variables}).encode('utf-8')
    req = urllib.request.Request('https://api.github.com/graphql', data=payload, headers={
        'Accept': 'application/vnd.github+json',
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {TOKEN}',
        'User-Agent': 'Crafty-Profile-Generator',
    }, method='POST')
    with urllib.request.urlopen(req, timeout=30) as resp:
        obj = json.load(resp)
    if obj.get('errors'):
        raise RuntimeError('GitHub GraphQL error: ' + json.dumps(obj['errors'])[:500])
    return obj['data']


def fetch_repos():
    repos = []
    for page in range(1, 21):
        batch = api(f'/users/{USER}/repos?type=owner&per_page=100&page={page}')
        repos.extend(x for x in batch if not x.get('fork'))
        if len(batch) < 100:
            break
    return repos


def text(x, y, value, size=16, color=TEXT, weight=400, anchor=None):
    attr = f' text-anchor="{anchor}"' if anchor else ''
    return f'<text x="{x}" y="{y}" font-family="Arial,Helvetica,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}"{attr}>{escape(str(value))}</text>'


def base(width, height, title, sub='PUBLIC GITHUB DATA'):
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
             f'<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{PINK}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient></defs>',
             f'<rect x="1" y="1" width="{width-2}" height="{height-2}" rx="17" fill="{BG}" stroke="{BORDER}" stroke-width="2"/>',
             '<rect x="1" y="1" width="100%" height="5" rx="2.5" fill="url(#g)"/>',
             text(28, 43, title, 19, PINK, 700),
             text(width-28, 42, sub, 10, MUTED, 500, 'end')]
    return parts


def finish(parts, filename):
    parts.append('</svg>')
    (OUT / filename).write_text('\n'.join(parts) + '\n', encoding='utf-8')


def stats_card(user, contributions, stars):
    p = base(670, 232, 'GITHUB // STATISTICS')
    cells = [('PUBLIC REPOS', user.get('public_repos', 0)),
             ('TOTAL REPO STARS', stars),
             ('FOLLOWERS', user.get('followers', 0)),
             ('CONTRIBUTIONS / YEAR', contributions)]
    for i, (label, value) in enumerate(cells):
        x = 28 + (i % 2)*326
        y = 98 + (i // 2)*78
        p.append(f'<rect x="{x}" y="{y-32}" width="310" height="66" rx="10" fill="#1A1027" stroke="#352048"/>')
        p.append(text(x+14, y-9, label, 11, MUTED, 700))
        p.append(text(x+14, y+20, f'{value:,}', 27, TEXT, 700))
    finish(p, 'github-stats.svg')


def language_card(repos):
    counts = Counter()
    for repo in repos:
        try:
            counts.update(api(f'/repos/{USER}/{repo["name"]}/languages'))
        except (urllib.error.HTTPError, urllib.error.URLError) as exc:
            print(f'Language request failed for {repo["name"]}: {exc}', file=sys.stderr)
    p = base(480, 232, 'TOP // LANGUAGES', 'BY PUBLIC REPOSITORY BYTES')
    total = sum(counts.values())
    palette = [PINK, VIOLET, '#C670FF', '#FC82C8', '#AE75FF', '#F6AEFF']
    if not total:
        p.append(text(28, 116, 'No public language data', 17, MUTED))
    else:
        top = counts.most_common(5)
        for i, (name, count) in enumerate(top):
            x, y = 28, 73+i*29
            percent = count/total*100
            p.append(text(x, y+11, name, 12, TEXT, 600))
            p.append(text(448, y+11, f'{percent:.1f}%', 12, MUTED, 500, 'end'))
            p.append(f'<rect x="147" y="{y+2}" width="230" height="9" rx="4.5" fill="#2B193D"/>')
            p.append(f'<rect x="147" y="{y+2}" width="{max(2, round(230*count/total))}" height="9" rx="4.5" fill="{palette[i]}"/>')
    finish(p, 'top-languages.svg')


def activity_card(calendar):
    p = base(1100, 330, 'ACTIVITY // LAST 90 DAYS', 'GITHUB CONTRIBUTIONS')
    days = {}
    for w in calendar['weeks']:
        for d in w['contributionDays']:
            days[d['date']] = d['contributionCount']
    end = datetime.now(timezone.utc).date()
    dates = [end-timedelta(days=d) for d in range(89, -1, -1)]
    vals = [days.get(str(d), 0) for d in dates]
    maxv = max(1, max(vals))
    left, top, width, height = 46, 80, 1008, 177
    for n in range(5):
        y = top + height*n/4
        p.append(f'<path d="M {left} {y:.2f} H {left+width}" stroke="#39234E" stroke-width="1"/>')
        p.append(text(left-12, y+4, round(maxv*(4-n)/4), 11, MUTED, 400, 'end'))
    coords = [(left+width*i/89, top+height*(1-v/maxv)) for i, v in enumerate(vals)]
    polyline = ' '.join(f'{x:.2f},{y:.2f}' for x,y in coords)
    area = f'M {left},{top+height} L ' + ' '.join(f'{x:.2f},{y:.2f}' for x,y in coords) + f' L {left+width},{top+height} Z'
    p.append(f'<path d="{area}" fill="{VIOLET}" opacity="0.13"/>')
    p.append(f'<polyline points="{polyline}" fill="none" stroke="{PINK}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>')
    for i in [0,22,44,66,89]:
        x = left+width*i/89
        p.append(text(x, 281, dates[i].strftime('%b %d'), 12, MUTED, 400, 'middle'))
    p.append(text(46, 311, f'{sum(vals):,} contributions in the last 90 days', 13, TEXT, 600))
    finish(p, 'activity-graph.svg')


def milestones_card(user, stars, contributions, repo_count):
    p = base(1100, 175, 'PROFILE // MILESTONES', 'LIVE ACCOUNT METRICS')
    cells = [('PUBLIC PROJECTS', repo_count, 'OPEN SOURCE'),
             ('STARS RECEIVED', stars, 'PUBLIC REPOSITORIES'),
             ('FOLLOWERS', user.get('followers', 0), 'GITHUB COMMUNITY'),
             ('YEARLY CONTRIBUTIONS', contributions, 'LAST 12 MONTHS')]
    for i,(name, value, qualifier) in enumerate(cells):
        x=28+i*268
        p.append(f'<rect x="{x}" y="60" width="240" height="93" rx="12" fill="#1A1027" stroke="#4A2864"/>')
        p.append(text(x+14, 83, name, 12, PINK, 700))
        p.append(text(x+14, 121, f'{value:,}', 29, TEXT, 700))
        p.append(text(x+14, 141, qualifier, 10, MUTED))
    finish(p, 'milestones.svg')


def main():
    user = api(f'/users/{USER}')
    repos = fetch_repos()
    graphql_data = graphql('''query($login:String!) {
      user(login:$login) { contributionsCollection { contributionCalendar {
        totalContributions weeks { contributionDays { date contributionCount } }
      } } }
    }''', {'login': USER})
    obj=graphql_data['user']
    if not obj:
        raise RuntimeError(f'GitHub GraphQL user {USER!r} not found')
    cal=obj['contributionsCollection']['contributionCalendar']
    contributions=cal['totalContributions']
    stars=sum(r.get('stargazers_count', 0) for r in repos)
    stats_card(user, contributions, stars)
    language_card(repos)
    activity_card(cal)
    milestones_card(user, stars, contributions, user['public_repos'])
    print(f'Created four SVGs: {len(repos)} non-fork public repos, {stars} stars, {contributions} yearly contributions')


if __name__ == '__main__':
    main()
