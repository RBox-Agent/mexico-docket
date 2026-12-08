"""Fetch SESNSP state victims data for 2026 and later from datos.gob.mx (CKAN datastore API).

Writes data/sesnsp_<year>_victimas.csv and data/sesnsp_<year>_meta.json for each year dataset that exists.
Exit code 1 on any failure, so a scheduled run shows up red instead of silently doing nothing.
Standard library only. Usage: python update_sesnsp.py [first_year]
"""
import csv, datetime, json, sys, time, urllib.parse, urllib.request
API = 'https://www.datos.gob.mx/api/3/action/'
UA = {'User-Agent': 'Mozilla/5.0 (mexico-docket data updater)'}
FIELDS = ['Ano', 'Clave_Ent', 'Entidad', 'Bien juridico afectado', 'Tipo de delito', 'Subtipo de delito', 'Modalidad', 'Sexo', 'Rango de edad',
          'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
def call(action, **params):
    url = API + action + '?' + urllib.parse.urlencode(params)
    last = None
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                d = json.load(r)
            if d.get('success'): return d['result']
            last = d
        except Exception as e:
            last = e
        time.sleep(3 * (i + 1))
    raise RuntimeError('API call failed: %s %s' % (action, last))
def norm(s): return s.lower().replace('í', 'i').replace('á', 'a').replace('é', 'e').replace('ó', 'o').replace('ú', 'u')
def victims_state_resource(pkg):
    for r in pkg['resources']:
        n = norm(r['name'])
        if 'victimas' in n and 'estatal' in n and 'municipal' not in n: return r
    return None
def fetch_year(year):
    try: pkg = call('package_show', id='incidencia_delictiva_%d' % year)
    except RuntimeError as e:
        if year > 2026: return False  # year dataset not published yet
        raise
    res = victims_state_resource(pkg)
    if not res: raise RuntimeError('no state victims resource in dataset for %d' % year)
    rows = []; off = 0
    while True:
        d = call('datastore_search', resource_id=res['id'], limit=32000, offset=off)
        rows += d['records']; off += len(d['records'])
        if not d['records'] or off >= d['total']: break
    if len(rows) < 1000: raise RuntimeError('suspiciously few rows (%d) for %d' % (len(rows), year))
    months = FIELDS[9:]
    through = 0
    for r in rows:
        for i, m in enumerate(months):
            try: v = float(r.get(m) or 0)
            except ValueError: v = 0
            if v: through = max(through, i + 1)
    try:
        old = json.load(open('data/sesnsp_%d_meta.json' % year, encoding='utf-8'))
        if old.get('dataset_modified') == pkg.get('metadata_modified', '') and old.get('rows') == len(rows):
            print('%d: unchanged since %s' % (year, old['dataset_modified'])); return True
    except (OSError, ValueError): pass
    with open('data/sesnsp_%d_victimas.csv' % year, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(FIELDS)
        for r in rows: w.writerow([r.get(k, '') for k in FIELDS])
    meta = {'year': year, 'resource_id': res['id'], 'resource_name': res['name'], 'dataset': 'incidencia_delictiva_%d' % year,
            'dataset_modified': pkg.get('metadata_modified', ''), 'fetched': datetime.date.today().isoformat(), 'rows': len(rows), 'through_month': through,
            'source_url': 'https://www.datos.gob.mx/es/dataset/incidencia_delictiva_%d' % year}
    json.dump(meta, open('data/sesnsp_%d_meta.json' % year, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%d: %d rows, data through month %d, dataset modified %s' % (year, len(rows), through, meta['dataset_modified']))
    return True
if __name__ == '__main__':
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
    y = first
    while y <= datetime.date.today().year + 1:
        if not fetch_year(y): break
        y += 1
