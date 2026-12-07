#!/usr/bin/env python3
"""Pages the US DOJ press-release API (newest first; the API ignores keyword filters) and keeps releases that mention Mexico or cartels.
Resumable: doj_state.json holds the next page. Output: archive/doj-YYYY-MM.json is NOT used; items go to doj_items.json (merge into archive/<day>.json with merge_doj.py)."""
import json, os, re, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__)))
MX = re.compile(r'c[aá]rtel|\bcartel|sinaloa|cjng|jalisco|zetas|chapo\b|zambada|chapitos|beltr[aá]n leyva|mexican (?:official|mayor|governor|police|prosecutor|military|general|senator|congress|army|navy)|former mexican|mexican (?:drug|trafficking|criminal) organization|mexico.{0,40}(?:extradit|corrupt|bribe)|extradited (?:from|to) mexico', re.I)
def page(pg):
    u = 'https://www.justice.gov/api/v1/press_releases.json?' + urllib.parse.urlencode({'pagesize': 100, 'page': pg, 'sort': 'date', 'direction': 'DESC'})
    for k in range(3):
        try: return pg, json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40))['results']
        except Exception: time.sleep(2 * (k + 1))
    return pg, None
def strip(s): return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s or '')).strip()
st = json.load(open('doj_state.json')) if os.path.exists('doj_state.json') else {'next': 0, 'oldest': None}
items = json.load(open('doj_items.json')) if os.path.exists('doj_items.json') else []
maxs = float(sys.argv[1]); t0 = time.time(); pg = st['next']; failed = []
retry = st.get('failed', []); st['failed'] = []
with ThreadPoolExecutor(8) as ex:
    while time.time() - t0 < maxs:
        todo = retry[:16] if retry else list(range(pg, pg + 16))
        if retry: retry = retry[16:]
        else: pg += 16
        for p, res in ex.map(page, todo):
            if res is None: failed.append(p); continue
            for r in res:
                txt = r.get('title', '') + ' ' + strip(r.get('teaser', ''))
                if not str(r.get('date') or '').isdigit(): continue
                d = datetime.fromtimestamp(int(r['date']), timezone.utc)
                st['oldest'] = d.strftime('%Y-%m-%d') if st['oldest'] is None or d.strftime('%Y-%m-%d') < st['oldest'] else st['oldest']
                if MX.search(re.sub(r'new mexico|district of new mexico', ' ', txt, flags=re.I)): items.append(dict(link=r['url'], title=r['title'], desc=strip(r.get('teaser', ''))[:300], day=d.strftime('%Y-%m-%d'), pub=d.isoformat()))
st['next'] = pg; st['failed'] = sorted(set(retry) | set(failed))
json.dump(st, open('doj_state.json', 'w')); json.dump(items, open('doj_items.json', 'w'), ensure_ascii=False)
print('next page', pg, 'oldest day reached', st['oldest'], 'kept', len(items), 'failed pages', failed[:5], f'{time.time()-t0:.0f}s')
