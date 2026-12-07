#!/usr/bin/env python3
"""Merges doj_items.json into archive/<day>.json (skips links and near-duplicate titles already present). Safe to re-run."""
import os, re, json, glob
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import geo
src = open('build.py', encoding='utf-8').read()
exec(src[src.index('ACC = re.compile'):src.index('def fetch')])
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', geo.deacc(t).lower()).strip()[:70]
arch = {}; titles = set()
for f in glob.glob('archive/*.json'):
    for it in json.load(open(f)): arch[it['link']] = it; titles.add(norm(it['title']))
new = 0
for d in json.load(open('doj_items.json')):
    blob = d['title'] + ' ' + d['desc'][:200]
    if d['link'] in arch or norm(d['title']) in titles: continue
    titles.add(norm(d['title']))
    arch[d['link']] = dict(link=d['link'], title=d['title'], desc=d['desc'], src='US DOJ', lane='fed', st=status(blob), x=geo.cartel(blob), pub=d['pub'], day=d['day'], bf=1)
    new += 1
by = {}
for it in arch.values(): by.setdefault(it['day'], []).append(it)
for day, its in by.items():
    its.sort(key=lambda x: x['link']); json.dump(its, open(f'archive/{day}.json', 'w'), indent=0, ensure_ascii=False)
print('merged', new, 'archive', len(arch))
