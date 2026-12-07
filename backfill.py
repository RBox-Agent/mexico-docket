#!/usr/bin/env python3
"""Mexico Docket backfill: walks Google News (Mexico edition) in date windows, newest first, and files
what passes the same filters as the live build under the story's publication day. Resumable.
Usage: backfill.py START END WINDOW_DAYS MAX_SECONDS   (dates YYYY-MM-DD)"""
import os, re, sys, json, time, glob, urllib.request, urllib.parse, tempfile
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import geo, parse as P
src = open('build.py', encoding='utf-8').read()
seg = src[src.index('ACC = re.compile'):src.index('def fetch')]
exec(seg)
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', geo.deacc(t).lower()).strip()[:70]
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
QUERIES = [
 ('local', '(feminicidio OR feminicidios OR feminicida) (detenido OR vinculado OR sentenciado OR víctima OR fiscalía OR colectivas)', 'es'),
 ('local', '(homicidio OR asesinato OR masacre) (alcalde OR candidato OR funcionario OR policía OR militar OR periodista) México', 'es'),

 ('local', '(madres buscadoras OR buscadoras OR "colectivo de búsqueda" OR "fosa clandestina" OR "fosas clandestinas" OR desaparecidos)', 'es'),
 ('local', '(periodista OR activista OR defensor OR buscadora) (asesinado OR asesinada OR amenazado OR atacado OR desaparecido OR desaparecida)', 'es'),
 ('org', '(extorsión OR secuestro OR huachicol OR "robo de combustible" OR migrantes) (detenido OR vinculado OR sentenciado OR denuncia OR rescatan OR asesinados)', 'es'),
 ('fed', '(ejército OR militares OR "guardia nacional" OR policía) (tortura OR "ejecución extrajudicial" OR "desaparición forzada" OR "derechos humanos" OR abuso) México', 'es'),
 ('fed', 'Mexico (OFAC OR Treasury OR DEA OR extradited OR "Justice Department") (cartel OR officials OR mayor OR governor)', 'en'),

 ('org', '(cártel OR narcotráfico OR "crimen organizado") (detenido OR capturado OR vinculado OR sentenciado OR extraditado)', 'es'),
 ('fed', '(FGR OR UIF OR "Fiscalía General de la República" OR extradición) (detiene OR vincula OR acusa OR "orden de aprehensión" OR investigación OR congela)', 'es'),
 ('local', '(alcalde OR "presidente municipal" OR policía OR regidor OR gobernador OR diputado OR senador) (detenido OR investigado OR vinculado OR acusado OR corrupción OR desvío)', 'es'),
 ('org', 'Mexico cartel (arrested OR indicted OR sentenced OR extradited OR sanctioned OR charged)', 'en'),
 ('fed', '(corrupción OR peculado OR desvío OR "Auditoría Superior" OR "lavado de dinero") (gobierno OR secretaría OR funcionario OR Pemex OR empresa)', 'es'),
]
def url(q, lang, a, b):
    qq = f'{q} after:{a} before:{b}'
    loc = 'hl=es-419&gl=MX&ceid=MX:es-419' if lang == 'es' else 'hl=en-US&gl=US&ceid=US:en'
    return 'https://news.google.com/rss/search?q=' + urllib.parse.quote(qq) + '&' + loc
def get(u):
    for k in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=25).read()
        except Exception as e:
            if '429' in str(e) or '503' in str(e): time.sleep(5 * (k + 1))
    return None
def job(a):
    lane, q, lang, w0, w1 = a
    raw = get(url(q, lang, w0, w1))
    if raw is None: return a, None
    tmp = tempfile.mktemp(); open(tmp, 'wb').write(raw); items = P.parse(tmp) or []; os.unlink(tmp)
    return a, items
def main():
    start, end, wd, maxs = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
    t0 = time.time()
    done = set(json.load(open('bf_done.json'))) if os.path.exists('bf_done.json') else set()
    arch = {}; titles = set()
    for f in glob.glob('archive/*.json'):
        for it in json.load(open(f)): arch[it['link']] = it; titles.add(norm(it['title']))
    d1 = datetime.fromisoformat(end); d0 = datetime.fromisoformat(start)
    wins = []
    while d1 > d0:
        w0 = max(d1 - timedelta(days=wd), d0); wins.append((w0.strftime('%Y-%m-%d'), d1.strftime('%Y-%m-%d'))); d1 = w0
    todo = [(l, q, g, w0, w1) for (w0, w1) in wins for (l, q, g) in QUERIES if f'{w0}|{w1}|{q[:20]}|{g}' not in done]
    print('windows', len(wins), 'todo jobs', len(todo)); new = 0; ran = 0; cap = {}; capped = json.load(open('bf_capped.json')) if os.path.exists('bf_capped.json') else []
    with ThreadPoolExecutor(6) as ex:
        i = 0
        while i < len(todo) and time.time() - t0 < maxs:
            batch = todo[i:i + 12]; i += 12
            for a, items in ex.map(job, batch):
                if items is None: continue
                lane, q, lang, w0, w1 = a; done.add(f'{w0}|{w1}|{q[:20]}|{lang}'); ran += 1
                cap[(w0, q[:12])] = len(items)
                if len(items) >= 95: capped.append([lane, q, lang, w0, w1])
                for d in items:
                    title = d['title']; s = ''
                    if ' - ' in title: title, s = title.rsplit(' - ', 1)
                    blob = title
                    if not re.match(r'https?://', d['link']) or d['link'] in arch or not d.get('dt'): continue
                    cx = geo.cartel(blob); tpc = geo.topics(blob)
                    if NOISE.search(blob) or (FOREIGN.search(blob) and not MXREQ.search(blob)) or BADSRC.search(s) or not (ACC.search(blob) or tpc) or not (GOV.search(blob) or cx or tpc): continue
                    if status(blob) == 'reported' and not cx and not tpc: continue
                    nt = norm(title)
                    if nt in titles: continue
                    titles.add(nt)
                    day = d['dt'].astimezone(timezone(timedelta(hours=-8))).strftime('%Y-%m-%d')
                    arch[d['link']] = dict(link=d['link'], title=title, desc='', src=s or 'Google News', lane=infer_lane(blob) if lane == 'local' else lane, st=status(blob), x=cx, pub=d['dt'].isoformat(), day=day, bf=1)
                    new += 1
    by = {}
    for it in arch.values(): by.setdefault(it['day'], []).append(it)
    for day, its in by.items():
        its.sort(key=lambda x: x['link']); json.dump(its, open(f'archive/{day}.json', 'w'), indent=0, ensure_ascii=False)
    json.dump(sorted(done), open('bf_done.json', 'w')); json.dump(capped, open('bf_capped.json', 'w'))
    full = sum(1 for v in cap.values() if v >= 95)
    print(f'ran {ran} jobs, new {new}, archive {len(arch)}, windows that hit the ~100 cap {full}/{len(cap)}, {time.time()-t0:.0f}s, remaining {len(todo)-i if i<len(todo) else 0}')
main()
