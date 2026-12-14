#!/usr/bin/env python3
"""Desastre Diario builder: pull public RSS feeds and news searches, tag status by keyword,
keep a daily archive, build a static site."""
import os, re, json, html, sys, glob, urllib.request, tempfile, shutil
from datetime import datetime, timezone, timedelta
from collections import defaultdict
from feeds import FEEDS
import parse as P
import geo
E = html.escape
os.chdir(os.path.dirname(os.path.abspath(__file__)))
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36'
PST = timezone(timedelta(hours=-8))
now = datetime.now(timezone.utc)
today = now.astimezone(PST).strftime('%Y-%m-%d')
LANES = {'fed':'Federal','state':'State','local':'Municipal','board':'Courts & bodies','org':'Cartels & business'}

ACC = re.compile(r'arrest|indict|\bcharged\b|charges|\bplead|guilty|convict|sentenc|extradit|sanction|ofac|detenid|detien|detuvi|captur|aprehen|vincul|imputad|acusad|acusa\b|acusaci|dictan|sentenci|condena|culpable|prisi[oó]n|investig|indaga|\bprobe|subpoena|audit|auditor[ií]a|corrupci|corrupt|soborno|brib|embezzl|desv[ií]o|peculado|lavado|laundering|fraude|fraud|extors|misconduct|desafuero|juicio pol[ií]tico|renunci|destitu|cateo|catean|congel|orden de aprehensi|\bfgr\b|\buif\b|\bdea\b|\basf\b|\bfbi\b|\bdoj\b|abat|sicario|decomis|asegur|cartel|c[aá]rtel|narco|secuestr|ligad[oa]s? (?:a|con)|vinculad[oa]s? (?:a|con)|exonera|absuel|liberad|sobresei|desestim|acquit|dismiss|cleared|resign|scandal|esc[aá]ndalo', re.I)
GOV = re.compile(r'alcald|president[ea]|gobernador|governor|diputad|senador|senator|regidor|s[ií]ndic|polic[ií]a|fiscal|ayuntamiento|municip|secretar|funcionari|official|gobierno|government|ej[eé]rcito|marina|sedena|semar|guardia nacional|\bjuez|\bjudge|magistrad|ministr|c[aá]rtel|cartel|narco|crimen organizado|organized crime|sheriff|military|militar|mayor\b|legislat|sheinbaum|l[oó]pez obrador|amlo|\bfgr\b|\buif\b|\bdea\b|\bdoj\b|ofac|treasury|empresa|contratista|sindicato|\bine\b|pemex|imss|cfe|universidad', re.I)
NOISE = re.compile(r'\bNFL\b|\bNBA\b|\bMLB\b|f[uú]tbol|liga mx|selecci[oó]n mexicana|\bactor\b|actriz|actress|cantante|singer|farandula|far[aá]ndula|telenovela|reality|influencer|youtuber|hor[oó]scopo|receta|recipe|concierto|grammy|box[ei]o|boxing|mundial 2026|world cup|tiktoker|celebrity|celebridad|miss universo|abuso sexual', re.I)
FOREIGN = re.compile(r'paraguay|argentin|colombia|\bper[uú]\b|chile|venezuela|espa[nñ]a|ecuador|bolivia|guatemala|honduras|el salvador|brasil|brazil|panam[aá]|costa rica|nicaragua|cuba|puerto rico|rep[uú]blica dominicana|haiti|hait[ií]|ucrania|rusia|israel|gaza|irán|china', re.I)
MXREQ = re.compile(r'mexic|m[eé]xic|c[aá]rtel|cartel|sinaloa|jalisco|cjng|sheinbaum|tijuana|culiac|chapo|zambada|sedena|semar', re.I)
MXREQ_SRC = ('US DOJ press releases', 'InSight Crime', 'Borderland Beat')
BADSRC = re.compile(r'facebook|youtube|x\.com|reddit|tiktok|instagram|twitter|pinterest', re.I)
ST = [('convicted', re.compile(r'convicted|found guilty|pleaded guilty|pleads guilty|pled guilty|sentenced|guilty plea|sentenci|condenad|condena|culpable|cadena perpetua|a[nñ]os de prisi[oó]n|dictan sentencia', re.I)),
      ('cleared', re.compile(r'acquitt|cleared of|exonerat|charges (?:dropped|dismissed)|dismissed charges|case dismissed|not guilty|absuel|exoner|sobresei|desestim|libra (?:la )?acusaci|liberan a|queda libre|sin cargos', re.I)),
      ('charged', re.compile(r'indict|\bcharged\b|\bcharges (?:filed|against|of)|arrest|booked|extradit|detenid|detienen|detuvier|capturad|capturan|captur[oó]|aprehen|vinculad[oa] a proceso|vinculan a proceso|vincula a proceso|imputad|acusad|acusan|acusaci[oó]n formal|orden de aprehensi|consignan|detenci[oó]n|cae\b|caen\b', re.I)),
      ('investigated', re.compile(r'investigat|\bprobe|subpoena|audit|inspector general|raid|search warrant|grand jury|inquiry|sanction|ofac|investiga|indaga|auditor[ií]a|\basf\b|\buif\b|denuncia|cateo|catean|congela|juicio pol[ií]tico|desafuero|revisan|abren (?:carpeta|investigaci)|carpeta de investigaci', re.I)),
      ('alleged', re.compile(r'\bsued\b|lawsuit|accus|alleg|misconduct|corrupt|violat|fraud|embezzl|misus|brib|kickback|scandal|resign|ousted|presunt|corrupci|fraude|soborno|desv[ií]o|peculado|extors|lavado|renuncia|destitu|esc[aá]ndalo|ligad[oa]s? (?:a|con)|vinculad[oa]s? (?:a|con)', re.I))]
def status(t):
    for k, rx in ST:
        if rx.search(t): return k
    return 'reported'
STL = {'charged':'CHARGED','convicted':'CONVICTED','investigated':'INVESTIGATED','cleared':'CLEARED','alleged':'ALLEGED','reported':'REPORTED'}

BOARD = re.compile(r'\bjuez|jueces|magistrad|poder judicial|\bine\b|imss|issste|pemex|\bcfe\b|universidad|tribunal|scjn|ministr[oa] de la corte|judge', re.I)
FEDR = re.compile(r'sheinbaum|l[oó]pez obrador|amlo|\bfgr\b|\buif\b|\bsedena\b|\bsemar\b|guardia nacional|gobierno federal|federal|\bdoj\b|\bdea\b|ofac|treasury|presidente de m[eé]xico|secretar[ií]a de|senador|senado|c[aá]mara de diputados', re.I)
STR = re.compile(r'gobernador|governor|diputad[oa]s? (?:local|estatal)|congreso (?:local|del estado)|fiscal[ií]a (?:estatal|general del estado)|fiscal estatal|secretar[ií]a de (?:seguridad|gobierno) (?:estatal|del estado)|exgobernador', re.I)
def infer_lane(t):
    if BOARD.search(t): return 'board'
    if FEDR.search(t): return 'fed'
    if STR.search(t): return 'state'
    return 'local'
def fetch(url):
    err = None
    for _ in range(2):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=25).read()
        except Exception as e: err = e
    print('FEED FAIL', url[:80], err); return None

COVID = re.compile(r'(?!x)x')
def norm(t): return re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()[:70]

os.makedirs('archive', exist_ok=True)
arch = {}; seen_titles = set()
for f in sorted(glob.glob('archive/*.json')):
    for it in json.load(open(f)): arch[it['link']] = it; seen_titles.add(norm(it['title']))
new = 0; fstatus = []
for name, lane, url in FEEDS:
    raw = fetch(url)
    if not raw: fstatus.append((name, 0)); continue
    tmp = tempfile.mktemp(); open(tmp, 'wb').write(raw)
    items = P.parse(tmp) or []; os.unlink(tmp)
    fstatus.append((name, len(items)))
    isgn = name.startswith('News search') or name.startswith('State search')
    qs = lane[3:] if lane.startswith('st:') else None
    for d in items[:60]:
        title = d['title']; src = name; desc = (d.get('desc') or '')[:300]
        if isgn:
            if ' - ' in title: title, src = title.rsplit(' - ', 1)
            desc = ''
        blob = title + ' ' + desc[:200]
        if not re.match(r'https?://', d['link']) or d['link'] in arch: continue
        cx = geo.cartel(blob); tpc = geo.admit_topics(blob); cv = bool(cx)
        if NOISE.search(blob) or (FOREIGN.search(blob) and not MXREQ.search(blob)) or BADSRC.search(src) or (src in MXREQ_SRC and not MXREQ.search(blob)) or not (ACC.search(blob) or tpc) or not (GOV.search(blob) or cv or tpc): continue
        if d.get('dt') and now - d['dt'] > timedelta(days=14): continue
        if status(blob) == 'reported' and lane not in ('fed',) and not cx and not tpc: continue
        nt = norm(title)
        if nt in seen_titles: continue
        seen_titles.add(nt)
        if qs: lane = infer_lane(blob)
        arch[d['link']] = dict(link=d['link'], title=title, desc=desc, src=src, lane=lane, st=status(blob), **({'qs': qs} if qs else {}),
            x=cx, pub=d['dt'].isoformat() if d.get('dt') else None, seen=now.isoformat(), day=today)
        new += 1
print('new items', new, 'feeds', fstatus)
byday = defaultdict(list)
for it in arch.values(): byday[it['day']].append(it)
for day, its in byday.items():
    its.sort(key=lambda x: x['link']); json.dump(its, open(f'archive/{day}.json', 'w'), indent=0, ensure_ascii=False)
failed = [n for n, c in fstatus if c == 0]

def eff(it):
    for k in ('pub', 'seen'):
        if it.get(k): return min(datetime.fromisoformat(it[k]), now)
    return now
def ago(it):
    s = (now - eff(it)).total_seconds()
    return f'{int(s//60)}m ago' if s < 3600 else f'{int(s//3600)}h ago' if s < 86400 else f'{int(s//86400)}d ago'
allitems = sorted(arch.values(), key=eff, reverse=True)
recent = [i for i in allitems if now - eff(i) < timedelta(days=10)]
for it in allitems:
    it['stt'], it['place'] = geo.locate(it)
alltime = {k: sum(1 for i in allitems if i['st'] == k) for k in STL}
geo.score_all(recent, now, eff)
shown = recent[:90]
counts = {k: sum(1 for i in recent if i['st'] == k) for k in STL}
def card(d, day=False):
    when = d['day'] if day else ago(d)
    ds = d.get('desc') or ''
    ds = ds[:170].rsplit(' ', 1)[0] + '...' if len(ds) > 170 else ds
    if ds.startswith(d['title'][:30]): ds = ''
    return (f'<article class="item st-{d["st"]}" data-src="{E(d["src"])}" data-st="{d["st"]}" data-lane="{d["lane"]}"><div class="meta"><span class="tag s-{d["st"]}">{STL[d["st"]]}</span> <span class="lane">[{LANES[d["lane"]]}]</span> <span>{E(d["src"])}</span> <span>{when}</span></div>'
            f'<h3><a href="{E(d["link"],quote=True)}" target="_blank" rel="noopener noreferrer">{E(d["title"])}</a></h3>' + (f'<p>{E(ds)}</p>' if ds else '') + '</article>')
NAV = ('<nav class="topnav panel"><a href="https://desastrediario.pages.dev/" data-home="1">Home</a><a href="https://rbox-agent.github.io/box-docket/">The Box Docket (US)</a><a href="https://rbox-agent.github.io/tijuana-ahorita/">Tijuana Ahorita</a><a href="https://rbox-agent.github.io/RBox.Agent/">The Box Brief</a>'
       '<a href="{h}history/">History</a><a href="{h}numbers/">Numbers</a><button id="langbtn" class="button-link" type="button" title="English / Español">ES</button></nav>')
def head(title, up, extra=''):
    title = title.replace('Mexico Docket //', 'Desastre Diario //')
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'self\'; img-src \'self\' data:; style-src \'self\' \'unsafe-inline\'; script-src \'unsafe-inline\'; connect-src \'self\'; form-action \'none\'; base-uri \'none\'">{extra}<title>{E(title)}</title>'
            f'<link rel="stylesheet" href="{up}assets/style.css"></head><body><div class="scanlines"></div><div class="page-shell">' + NAV.replace('{h}', up))
# Keep the local guides menu exclusive to the homepage.
HOME_CITIES = '<details id="dd-cities" class="dd-cities"><summary>Ciudades</summary><ul aria-label="Guías locales"><li><a href="https://rbox-agent.github.io/tijuana-ahorita/">Tijuana Ahorita</a></li><li><a href="https://cdmx-ahorita.pages.dev/">CDMX Ahorita</a></li><li><a href="https://la-paz-ahorita.pages.dev/">La Paz Ahorita</a></li><li><a href="https://mazatlan-ahorita.pages.dev/">Mazatlán Ahorita</a></li><li><a href="https://san-felipe-ahorita.pages.dev/">San Felipe Ahorita</a></li></ul></details>'
HOME_CITIES_STYLE = '<style>.topnav{position:relative}.dd-cities{position:relative;display:flex;align-self:stretch}.dd-cities summary{box-sizing:border-box;display:flex;gap:.45em;align-items:center;justify-content:center;min-height:44px;list-style:none;border:1px solid var(--line);padding:6px 14px;border-radius:999px;background:rgba(0,0,0,.25);color:var(--gold,#f3c778);cursor:pointer}.dd-cities summary::-webkit-details-marker{display:none}.dd-cities summary::after{content:"";width:.4em;height:.4em;border:solid currentColor;border-width:0 1px 1px 0;transform:rotate(45deg);margin-top:-.2em}.dd-cities[open] summary::after{transform:rotate(225deg);margin-top:.2em}.dd-cities ul{box-sizing:border-box;position:absolute;inset-block-start:calc(100% + 6px);inset-inline-start:50%;transform:translateX(-50%);width:194px;z-index:20;margin:0;padding:5px;list-style:none;background:#1c160e;border:1px solid #765d2d;border-radius:11px;box-shadow:0 8px 24px #0009}.topnav .dd-cities a{box-sizing:border-box;display:flex;align-items:center;min-height:44px;border:0;border-radius:6px;background:none;padding:5px 10px;white-space:normal}.topnav .dd-cities a:hover,.topnav .dd-cities a:focus-visible{background:#362913}.dd-cities summary:focus-visible,.dd-cities a:focus-visible{outline:2px solid #f3c778;outline-offset:-2px}@media(max-width:620px){.dd-cities{position:static}}</style>'
HOME_CITIES_SCRIPT = '<script>(function(){var m=document.getElementById("dd-cities");document.addEventListener("click",function(e){if(m.open&&!m.contains(e.target))m.open=false});document.addEventListener("keydown",function(e){if(e.key==="Escape"&&m.open){m.open=false;m.querySelector("summary").focus()}})})();</script>'
def home_head():
    return head('Desastre Diario // Accountability news', '', HOME_CITIES_STYLE).replace(
        '<a href="https://rbox-agent.github.io/tijuana-ahorita/">Tijuana Ahorita</a><a href="https://rbox-agent.github.io/RBox.Agent/">The Box Brief</a>', HOME_CITIES, 1) + HOME_CITIES_SCRIPT
stamp = now.astimezone(PST).strftime('%Y-%m-%d %H:%M PST')
LANGJS = '<script>' + open('lang.js', encoding='utf-8').read() + '</script>'
FOOT = ('<footer class="panel small">Charged is not guilty. Investigated is not charged. In Mexico an arrest or a "vinculación a proceso" is not a conviction either. Headlines are shown in the language the outlet published them in (mostly Spanish). Status tags are set automatically from headline keywords and can be wrong, so open the source before you believe a tag. '
        'Headlines belong to their sources. This site links out and keeps only the headline and a short excerpt. Rebuilt automatically by a scheduled job. Backfilled older files come from news searches and the US DOJ archive and are not a complete record.</footer></div>' + LANGJS)
FILT = '''<script>(function(){var q=document.getElementById("q"),st=null,ln=null;function f(){var v=(q.value||"").toLowerCase();document.querySelectorAll(".item").forEach(function(a){var ok=(!st||a.dataset.st===st)&&(!ln||a.dataset.lane===ln)&&(!v||a.textContent.toLowerCase().indexOf(v)>-1);a.style.display=ok?"":"none"})}
function chip(sel,set){document.querySelectorAll(sel).forEach(function(b){b.addEventListener("click",function(){var cur=set(null,true);var nv=(cur===b.dataset.v)?null:b.dataset.v;set(nv);document.querySelectorAll(sel).forEach(function(x){x.classList.toggle("on",x.dataset.v===nv)});f()})})}
chip(".sc",function(v,g){if(g)return st;st=v});chip(".lc",function(v,g){if(g)return ln;ln=v});
q.addEventListener("input",f);var m={charged:1,convicted:1,investigated:1,cleared:1,alleged:1,federal:"fed",state:"state",local:"local",boards:"board",orgs:"org"};
q.addEventListener("keydown",function(e){if(e.key!=="Enter")return;var v=q.value.trim().toLowerCase();if(v==="clear"||v==="reset"){q.value="";st=ln=null;document.querySelectorAll(".chips button").forEach(function(x){x.classList.remove("on")});f()}})})();</script>'''
def strip():
    return '<div class="strip">' + ''.join(f'<div class="cell s-{k}"><b>{counts[k]}</b><span>{STL[k]}</span></div>' for k in ('investigated','charged','convicted','cleared')) + '</div>'
def chips():
    s = ''.join(f'<button class="sc" data-v="{k}">{STL[k]} {counts[k]}</button>' for k in ('charged','convicted','investigated','cleared','alleged'))
    l = ''.join(f'<button class="lc" data-v="{k}">{v}</button>' for k, v in LANES.items())
    return f'<div class="chips">{s}</div><div class="chips">{l}</div>'
warn = f'<p class="small">Feeds with no results on this run: {E(", ".join(failed))}</p>' if failed else ''
boot = (f'> opening docket... {len(FEEDS)} sources wired\\n> {len(recent)} open files on the desk\\n> charged: {counts["charged"]}  investigated: {counts["investigated"]}  convicted: {counts["convicted"]}  cleared: {counts["cleared"]}\\n> reminder: an allegation is not a verdict\\n> ')
DATA = json.dumps([dict(t=i['title'], l=i['link'], s=i['src'], k=i['st'], a=i['lane'], e=int(eff(i).timestamp()), c=i['sc'], n=i['n'], r=1 if i['rep'] else 0, g=i.get('stt') or '', p=i.get('place') or '', v=1 if i.get('x') else 0, x=i.get('x') or '', y='|'.join(geo.topics(i['title']))) for i in recent], ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
STJ = json.dumps(geo.STATES, separators=(',', ':'))
APP = r"""<script>(function(){
var D=__DATA__,S=__STATES__,LN={fed:"Federal",state:"State",local:"Municipal",board:"Courts & bodies",org:"Cartels & business"},KN={charged:"CHARGED",convicted:"CONVICTED",investigated:"INVESTIGATED",cleared:"CLEARED",alleged:"ALLEGED",reported:"REPORTED"};
var st="",pl="",kd="",ln="",cv=0,cx="",tf="",q="",lim=60,now=Date.now()/1000;
var $=function(i){return document.getElementById(i)};
function ago(e){var s=now-e;return s<3600?Math.max(1,Math.floor(s/60))+"m ago":s<86400?Math.floor(s/3600)+"h ago":Math.floor(s/86400)+"d ago"}
function el(t,c,x){var n=document.createElement(t);if(c)n.className=c;if(x!=null)n.textContent=x;return n}
var nz=function(s){return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"")};
function base(){return D.filter(function(i){return (!tf||(i.y||"").indexOf(tf)>-1)&&(!cx||i.x===cx)&&(!st||i.g===st)&&(!pl||i.p===pl)&&(!ln||i.a===ln)&&(!cv||i.v)&&(!q||nz(i.t+" "+i.s+" "+i.p+" "+(S[i.g]||"")).indexOf(q)>-1)})}
function fillStates(){var c={};D.forEach(function(i){if(i.g)c[i.g]=(c[i.g]||0)+1});var s=$("st");var keep=st;s.innerHTML="";var o=el("option","","All states ("+D.length+" files)");o.value="";s.appendChild(o);Object.keys(S).sort(function(a,b){return S[a]<S[b]?-1:1}).forEach(function(a){if(!c[a])return;var x=el("option","",S[a]+" ("+c[a]+")");x.value=a;s.appendChild(x)});s.value=keep}
function fillPlaces(){var s=$("pl"),c={},mx={};D.forEach(function(i){if(i.g===st&&i.p){c[i.p]=(c[i.p]||0)+1;mx[i.p]=Math.max(mx[i.p]||0,i.c)}});s.innerHTML="";var o=el("option","",st?"Whole state / any city":"Pick a state first");o.value="";s.appendChild(o);s.disabled=!st;Object.keys(c).sort(function(a,b){return mx[b]-mx[a]}).forEach(function(p){var x=el("option","",p+" ("+c[p]+")");x.value=p;s.appendChild(x)});s.value=pl}
function render(){
 var all=base(),cnt={charged:0,convicted:0,investigated:0,cleared:0,alleged:0,reported:0};all.forEach(function(i){cnt[i.k]++});
 ["investigated","charged","convicted","cleared"].forEach(function(k){$("r-"+k).textContent="last 10 days "+cnt[k]});
 document.querySelectorAll(".sc").forEach(function(b){b.firstChild.textContent=KN[b.dataset.v]+" "+cnt[b.dataset.v]+"";b.classList.toggle("on",b.dataset.v===kd)});
 document.querySelectorAll(".lc").forEach(function(b){b.classList.toggle("on",b.dataset.v===ln)});$("cvb").classList.toggle("on",!!cv);var CH=[["mbb","Madres buscadoras & search collectives","MADRES BUSCADORAS","MADRES BUSCADORAS"],["fem","Femicide","FEMICIDES","FEMINICIDIOS"],["mis","Missing persons & fosas","MISSING PERSONS","DESAPARECIDOS"],["hom","Homicide","HOMICIDES","HOMICIDIOS"]];CH.forEach(function(c){$(c[0]).textContent=(window.docketEs?c[3]:c[2])+" "+D.filter(function(i){return i.r&&(i.y||"").indexOf(c[1])>-1&&(!st||i.g===st)&&(!pl||i.p===pl)}).length;$(c[0]).classList.toggle("on",tf===c[1])});$("tf").value=tf;$("cvb").textContent="CARTEL TAG "+D.filter(function(i){return i.v&&i.r&&(!st||i.g===st)&&(!pl||i.p===pl)}).length;
 var f=all.filter(function(i){return i.r&&(!kd||i.k===kd)});
 var maj=f.slice().sort(function(a,b){return b.c-a.c}).slice(0,st||pl?6:8);
 var ids={};maj.forEach(function(i){ids[i.l]=1});
 var rest=f.filter(function(i){return !ids[i.l]}).sort(function(a,b){return b.e-a.e});
 var where=pl?pl+", "+S[st]:st?S[st]:"the whole country";
 $("where").textContent="Showing "+f.length+" files for "+where+(kd?" ("+KN[kd].toLowerCase()+" only)":"");
 var m=$("major"),r=$("rest");m.innerHTML="";r.innerHTML="";
 maj.forEach(function(i){m.appendChild(card(i,true))});
 $("majp").style.display=(maj.length&&q.length<2)?"":"none";
 rest.slice(0,lim).forEach(function(i){r.appendChild(card(i,false))});
 $("more").style.display=rest.length>lim?"":"none";
 if(!f.length){r.appendChild(el("p","small","No files match. Try a wider area, or the whole state. A place only shows up when a headline names it."))}
}
function card(i,big){var a=el("article","item st-"+i.k+(big?" major":""));var m=el("div","meta");m.appendChild(el("span","tag s-"+i.k,KN[i.k]));m.appendChild(document.createTextNode(" "));m.appendChild(el("span","lane","["+LN[i.a]+"]"));if(i.v){m.appendChild(document.createTextNode(" "));m.appendChild(el("span","tag s-covid",i.x||"CARTEL"))}if(i.y){i.y.split("|").forEach(function(y){m.appendChild(document.createTextNode(" "));m.appendChild(el("span","tag s-topic",y))})}m.appendChild(document.createTextNode(" "+i.s+" "+ago(i.e)));if(i.g){m.appendChild(document.createTextNode(" \u00b7 "+(i.p?i.p+", ":"")+i.g))}if(i.n>1){m.appendChild(document.createTextNode(" \u00b7 "));m.appendChild(el("span","multi","+"+(i.n-1)+" more outlet"+(i.n>2?"s":"")))}
 a.appendChild(m);var h=el("h3");var l=el("a","",i.t);l.href=i.l;l.target="_blank";l.rel="noopener noreferrer";h.appendChild(l);a.appendChild(h);return a}
function fillTopics(){var c={};D.forEach(function(i){if(i.y)i.y.split("|").forEach(function(y){c[y]=(c[y]||0)+1})});var s=$("tf");s.innerHTML="";var o=el("option","","Any topic");o.value="";s.appendChild(o);Object.keys(c).sort(function(a,b){return c[b]-c[a]}).forEach(function(k){var x=el("option","",k+" ("+c[k]+")");x.value=k;s.appendChild(x)})}
$("tf").addEventListener("change",function(){tf=this.value;lim=60;render()});
function fillCartels(){var c={};D.forEach(function(i){if(i.x)c[i.x]=(c[i.x]||0)+1});var s=$("cx");s.innerHTML="";var o=el("option","","Any / all cartels");o.value="";s.appendChild(o);Object.keys(c).sort(function(a,b){return c[b]-c[a]}).forEach(function(k){var x=el("option","",k+" ("+c[k]+")");x.value=k;s.appendChild(x)})}
$("cx").addEventListener("change",function(){cx=this.value;lim=60;render()});
$("st").addEventListener("change",function(){st=this.value;pl="";fillPlaces();lim=60;render()});
$("pl").addEventListener("change",function(){pl=this.value;lim=60;render()});
var SJ=null,SL=0,slim=60,lastq="";
function lev(a,b){var m=a.length,n=b.length,p=[],i,j;for(j=0;j<=n;j++)p[j]=j;for(i=1;i<=m;i++){var c=[i];for(j=1;j<=n;j++)c[j]=Math.min(p[j]+1,c[j-1]+1,p[j-1]+(a[i-1]===b[j-1]?0:1));p=c}return p[n]}
function hit(qt,ws){for(var k=0;k<ws.length;k++){var w=ws[k];if(w.indexOf(qt)===0)return 1;if(qt.length>=5&&w.length>=4){var d=qt.length>=8?2:1;if(lev(qt,w)<=d||lev(qt,w.slice(0,qt.length))<=d)return 1}}return 0}
function sfind(v){v=nz(v);var qts=v.split(/\s+/).filter(function(x){return x.length>=2});if(!qts.length)return[];return SJ.filter(function(i){var ws=nz(i.t+" "+i.s+" "+i.p+" "+(S[i.g]||"")).match(/[a-z0-9']+/g)||[];for(var k=0;k<qts.length;k++){if(!hit(qts[k],ws))return 0}return 1}).sort(function(a,b){return b.d<a.d?-1:b.d>a.d?1:0})}
function scard(i){var a=el("article","item st-"+i.k);var m=el("div","meta");m.appendChild(el("span","tag s-"+i.k,KN[i.k]));m.appendChild(document.createTextNode(" "+i.s+" \u00b7 "+i.d));if(i.g)m.appendChild(document.createTextNode(" \u00b7 "+(i.p?i.p+", ":"")+i.g));a.appendChild(m);var h=el("h3");var l=el("a","",i.t);l.href=i.l;l.target="_blank";l.rel="noopener noreferrer";h.appendChild(l);a.appendChild(h);return a}
function runSearch(){var on=q.length>=2;$("sres").style.display=on?"":"none";$("majp").style.display=on?"none":$("majp").style.display;$("latp").style.display=on?"none":"";if(!on){render();return}
 function go(){var r=sfind(q);$("scount").textContent="("+r.length+" match"+(r.length==1?"":"es")+" across "+SJ.length+" files)";var b=$("sbody");b.innerHTML="";r.slice(0,slim).forEach(function(i){b.appendChild(scard(i))});$("smore").style.display=r.length>slim?"":"none";if(!r.length)b.appendChild(el("p","small","Nothing in the archive matches that. Try fewer letters of the name."))}
 if(SL===2)return go();if(SL===1){go();return}SL=1;SJ=[];$("scount").textContent="(loading archive...)";fetch("history/search/index.json").then(function(x){return x.json()}).then(function(ix){var k=0;(function nx(){if(k>=ix.length){SL=2;go();return}fetch("history/search/"+ix[k].m+".json").then(function(x){return x.json()}).then(function(j){SJ=SJ.concat(j);k++;go();nx()})})()})}
$("smore").addEventListener("click",function(){slim+=60;runSearch()});
$("q").addEventListener("input",function(){q=nz(this.value).trim();lim=60;slim=60;if(q.length>=2)runSearch();else{$("sres").style.display="none";$("latp").style.display="";render()}});
$("q").addEventListener("keydown",function(e){if(e.key==="Enter"&&/^(clear|reset|limpiar|reiniciar)$/i.test(this.value.trim())){this.value="";q=st=pl=kd=ln=cx=tf="";cv=0;$("st").value="";$("cx").value="";$("tf").value="";fillPlaces();$("sres").style.display="none";$("latp").style.display="";render()}});
$("more").addEventListener("click",function(){lim+=60;render()});
document.querySelectorAll(".sc").forEach(function(b){b.addEventListener("click",function(){kd=kd===b.dataset.v?"":b.dataset.v;render()})});
[["mbb","Madres buscadoras & search collectives"],["fem","Femicide"],["mis","Missing persons & fosas"],["hom","Homicide"]].forEach(function(c){$(c[0]).addEventListener("click",function(){tf=tf===c[1]?"":c[1];render()})});
$("cvb").addEventListener("click",function(){cv=cv?0:1;render()});
document.querySelectorAll(".lc").forEach(function(b){b.addEventListener("click",function(){ln=ln===b.dataset.v?"":b.dataset.v;render()})});
fillStates();fillPlaces();fillCartels();fillTopics();render();document.addEventListener("langchange",function(){render()});
var hm=location.hash.match(/^#q=(.+)$/);if(hm){var v=decodeURIComponent(hm[1]);$("q").value=v;q=nz(v).trim();if(q.length>=2)runSearch()}
})();</script>"""
APP = APP.replace('__DATA__', DATA).replace('__STATES__', STJ)
hasgeo = sum(1 for i in recent if i.get('stt'))
main = (home_head() +
 f'<div class="tape"></div><header class="panel hero"><div><p class="eyebrow">CASE FILE // New Feed Daily</p><h1>Desastre Diario</h1><p class="tagline">Accountability news from Mexico. Arrests, investigations, officials and cartels, and the offices behind them. Follow the file.</p><p><a id="dd-youtube" class="button-link" href="https://www.youtube.com/@DesastreDiarioMX" aria-label="Desastre Diario on YouTube">YouTube</a></p></div>'
 f'<div class="status-card"><p>PULLED: <span>{stamp}</span></p><p>OPEN FILES: <span>{len(recent)}</span></p><p>PLACED ON MAP: <span>{hasgeo}</span></p><p>IN THE ARCHIVE: <span>{len(arch)}</span></p><p>CLEARANCE: <span class="redact">LEVEL 5</span></p></div></header>'
 f'<div class="term"><div class="bar">detective@mexico-docket:~# ./docket --open all</div><pre id="t"></pre>'
 f'<div class="prompt"><label for="q">docket&gt;</label><input id="q" class="srch" placeholder="escribe un nombre, ciudad o dependencia / type a name, city or agency. type clear to reset" autocomplete="off"></div></div>'
 f'<section class="panel"><p class="stamp">EVIDENCE BOARD</p><p class="small" id="where"></p>'
 f'<div class="strip"><div class="cell s-investigated"><b id="n-investigated">{alltime["investigated"]}</b><span>INVESTIGATED</span><i id="r-investigated">last 10 days 0</i></div><div class="cell s-charged"><b id="n-charged">{alltime["charged"]}</b><span>CHARGED</span><i id="r-charged">last 10 days 0</i></div><div class="cell s-convicted"><b id="n-convicted">{alltime["convicted"]}</b><span>CONVICTED</span><i id="r-convicted">last 10 days 0</i></div><div class="cell s-cleared"><b id="n-cleared">{alltime["cleared"]}</b><span>CLEARED</span><i id="r-cleared">last 10 days 0</i></div></div>'
 f'<div class="geo"><label>ESTADO <select id="st"></select></label><label>CITY / MUNICIPIO <select id="pl"></select></label><label>CARTEL <select id="cx"></select></label><label>TOPIC <select id="tf"></select></label></div>'
 f'<div class="chips">' + ''.join(f'<button class="sc" data-v="{k}"><span>{STL[k]}</span></button>' for k in ('charged','convicted','investigated','cleared','alleged')) + '</div>'
 f'<div class="chips">' + ''.join(f'<button class="lc" data-v="{k}">{v}</button>' for k, v in LANES.items()) + '<button id="cvb" class="cvb">CARTEL TAG</button><button id="mbb" class="cvb mbb">MADRES BUSCADORAS</button><button id="fem" class="cvb mbb">FEMICIDES</button><button id="mis" class="cvb mbb">MISSING PERSONS</button><button id="hom" class="cvb mbb">HOMICIDES</button></div>'
 f'<p class="small"><span class="tag s-charged">CHARGED</span> arrested or indicted. <span class="tag s-convicted">CONVICTED</span> guilty verdict, plea or sentence. <span class="tag s-investigated">INVESTIGATED</span> probe, audit or subpoena. <span class="tag s-cleared">CLEARED</span> dropped, dismissed or acquitted. <span class="tag s-alleged">ALLEGED</span> accused, no formal action seen. Tags and places come from headline keywords, so some are wrong or missing: a place only appears when the headline names it. Topic tags (missing persons and fosas, buscadoras, attacks on journalists and activists, femicide, extortion and kidnapping, fuel theft, migrants, military and police abuse, US cases, official-cartel collusion) come from headline keywords too. The CARTEL tag marks any story that names a cartel or organized crime, and the dropdown picks one group. Older files: <a href="history/">History</a>.</p>{warn}</section>'
 f'<section class="panel" id="sres" style="display:none"><h2>Search results <span class="small" id="scount"></span></h2><p class="small">Searches every file in the archive, not just the current view. Close misspellings still match.</p><div class="cols" id="sbody"></div><p><button id="smore" class="button-link">Show more</button></p></section>'
 f'<section class="panel" id="majp"><h2>Major files <span class="small">(ranked: how serious the status, how senior the office, how many outlets cover it, how fresh)</span></h2><div class="cols" id="major"></div></section>'
 f'<section class="panel" id="latp"><h2>Latest filings</h2><div class="cols" id="rest"></div><p><button id="more" class="button-link">Show more</button></p><noscript><p class="small">This page needs JavaScript to list files. The History page works without it.</p></noscript></section>'
 f'<section class="panel"><p class="small"><a href="sources.html">Where the files come from</a></p></section>' + FOOT +
 f'<script>(function(){{var s="{boot}";var el=document.getElementById("t"),i=0;(function n(){{el.textContent=s.slice(0,i)+(i%2?"_":"");if(i<s.length){{i++;setTimeout(n,16)}}else el.innerHTML=el.textContent.replace(/_$/,"")+\'<span class="cursor">_</span>\'}})()}})();</script>' + APP + '</body></html>')
files = {'index.html': main}
alldays = sorted(byday, reverse=True)
days = alldays[:90]
for day in days:
    its = sorted(byday[day], key=eff, reverse=True); idx = days.index(day)
    nav = ''.join([f'<a href="{days[idx+1]}.html">&larr; {days[idx+1]}</a> ' if idx + 1 < len(days) else '', f'<a href="{days[idx-1]}.html">{days[idx-1]} &rarr;</a>' if idx > 0 else ''])
    files[f'history/{day}.html'] = (head(f'Desastre Diario // {day}', '../') +
      f'<header class="panel"><p class="eyebrow">DOCKET // ARCHIVE</p><h1>{day}</h1><p class="small">{len(its)} files first seen this day (Pacific time). <a href="./">All days</a> &middot; {nav}</p></header>'
      f'<section class="panel"><div class="prompt"><label for="q">docket&gt;</label><input id="q" class="srch" placeholder="filter this day..." autocomplete="off"></div></section>'
      f'<section class="panel">{"".join(card(d, True) for d in its)}</section>' + FOOT + FILT.replace('chip(".sc",function(v,g){if(g)return st;st=v});chip(".lc",function(v,g){if(g)return ln;ln=v});','') + '</body></html>')
rows = ''.join(f'<li><a href="{d}.html">{d}</a> <span class="small">{len(byday[d])} files</span></li>' for d in days)
files['history/index.html'] = (head('Desastre Diario // History', '../') +
  f'<header class="panel hero"><div><p class="eyebrow">DOCKET // ARCHIVE</p><h1>HISTORY</h1><p class="tagline">Every file the docket has pulled, kept by day. {len(arch)} items across {len(alldays)} days. Day pages are kept for the latest 90 days; everything older is in the search box below.</p></div></header>'
  f'<section class="panel"><h2>Search everything</h2><div class="prompt"><label for="sq">docket&gt;</label><input id="sq" class="srch" placeholder="search all files (a name, a city, an agency)..." autocomplete="off"></div><p class="small" id="sc"></p><div id="sr"></div></section>'
  f'<section class="panel"><h2>Days</h2><ul class="days">{rows}</ul></section>' + FOOT +
  '''<script>(function(){var D=null,q=document.getElementById("sq"),r=document.getElementById("sr"),c=document.getElementById("sc");function esc(s){return s.replace(/[&<>"]/g,function(x){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[x]})}
function run(){var v=q.value.toLowerCase().trim();if(v.length<2){r.innerHTML="";c.textContent="";return}var out=D.filter(function(i){return(i.t+" "+i.s).toLowerCase().indexOf(v)>-1});c.textContent=out.length+" match"+(out.length==1?"":"es")+(out.length>150?" (showing 150)":"");r.innerHTML=out.slice(0,150).map(function(i){return '<article class="item"><div class="meta"><span class="tag s-'+i.k+'">'+i.k.toUpperCase()+'</span> <span>'+esc(i.s)+'</span> <a href="'+i.d+'.html">'+i.d+'</a></div><h3><a href="'+esc(i.l)+'" target="_blank" rel="noopener noreferrer">'+esc(i.t)+'</a></h3></article>'}).join("")}
var ld=0;q.addEventListener("input",function(){if(ld===2)return run();if(ld===1){return}ld=1;D=[];c.textContent="loading archive...";fetch("search/index.json").then(function(x){return x.json()}).then(function(ix){var k=0;(function nx(){if(k>=ix.length){ld=2;run();return}fetch("search/"+ix[k].m+".json").then(function(x){return x.json()}).then(function(j){D=D.concat(j);k++;run();nx()})})()})})})();</script></body></html>''')
def base(u): return re.match(r'https?://[^/]+', u).group(0)
sl = ''
for k, v in LANES.items():
    sl += f'<h2>{v}</h2><ul class="srcs">' + ''.join(f'<li><a href="{E(base(u),quote=True)}" target="_blank" rel="noopener noreferrer">{E(n)}</a></li>' for n, l, u in FEEDS if l == k) + '</ul>'
files['numbers/index.html'] = __import__('numbers_page').page(head, FOOT)
files['numbers/sesnsp.json'] = __import__('numbers_page').ses_json()
files['numbers/sesnsp_old.json'] = __import__('numbers_page').old_json()
files['sources.html'] = (head('Desastre Diario // Sources', '', '<meta name="robots" content="noindex,nofollow">') +
  '<header class="panel"><p class="eyebrow">DOCKET // INTERNAL</p><h1>SOURCES</h1><p class="small">"News search" lines are Google News searches (Mexico edition, mostly Spanish) that pick up national and local papers and TV stations. The source name on each file is the outlet that published it.</p></header>'
  f'<section class="panel">{sl}</section>' + FOOT + '</body></html>')
shards = defaultdict(list)
for i in allitems: shards[i['day'][:7]].append(dict(t=i['title'], s=i['src'], l=i['link'], d=i['day'], k=i['st'], g=i.get('stt') or '', p=i.get('place') or '', a=i['lane'], x=i.get('x') or '', y='|'.join(geo.topics(i['title']))))
months = sorted(shards, reverse=True)
for m in months: files[f'history/search/{m}.json'] = json.dumps(shards[m], ensure_ascii=False, separators=(',', ':'))
files['history/search/index.json'] = json.dumps([dict(m=m, n=len(shards[m])) for m in months], separators=(',', ':'))
out = sys.argv[1] if len(sys.argv) > 1 else 'site'
os.makedirs(os.path.join(out, 'assets'), exist_ok=True); shutil.copy('assets/style.css', os.path.join(out, 'assets/style.css'))
for p, c in files.items():
    fp = os.path.join(out, p); os.makedirs(os.path.dirname(fp), exist_ok=True); open(fp, 'w', encoding='utf-8').write(c)
print('built', len(files), 'files into', out)
