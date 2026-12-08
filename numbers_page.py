"""Numbers page for the Mexico Docket: a terminal over official-statistics series. Each result shows source and as-of date."""
import csv, json
SRC = 'data/homicidios_inegi_datamx.csv'
SES = 'data/sesnsp_IDVFC_NM_dic25.csv'
SES_CRIMES = [('hd','Homicidio doloso'),('hc','Homicidio culposo'),('fe','Feminicidio'),('se','Secuestro'),('ex','Extorsión'),('lc','Lesiones dolosas'),('tr','Trata de personas'),('ra','Rapto'),('tm','Tráfico de menores'),('cm','Corrupción de menores')]
SES_STATE = {'México': 'Estado de México', 'Michoacán de Ocampo': 'Michoacán', 'Veracruz de Ignacio de la Llave': 'Veracruz', 'Coahuila de Zaragoza': 'Coahuila'}
import glob, os
def _ses_open(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'latin-1'):
        try: return raw.decode(enc).splitlines()
        except UnicodeDecodeError: pass
def _hkey(s):
    return _nz(s).lower().replace('_', ' ').strip()
def ses_files():
    """(rows as dicts keyed by normalized header, source tag) for the 2015-2025 file and every yearly update file."""
    out = []
    for path in [SES] + sorted(glob.glob('data/sesnsp_20*_victimas.csv')):
        if not os.path.exists(path): continue
        rd = csv.reader(_ses_open(path)); hdr = [_hkey(h) for h in next(rd)]
        rows = [dict(zip(hdr, r)) for r in rd]
        out.append((path, rows))
    return out
def ses_meta():
    metas = []
    for path in sorted(glob.glob('data/sesnsp_20*_meta.json')):
        metas.append(json.load(open(path, encoding='utf-8')))
    return metas
MONTHS = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
def ses_crime(r):
    t, s = r.get('tipo de delito', ''), r.get('subtipo de delito', '')
    if s.startswith('Tentativa'): return None
    if s == 'Homicidio doloso': return 'Homicidio doloso'
    if s == 'Homicidio culposo': return 'Homicidio culposo'
    if s == 'Lesiones dolosas': return 'Lesiones dolosas'
    if s in ('Feminicidio', 'Rapto', 'Tráfico de menores', 'Corrupción de menores'): return s
    if t in ('Secuestro', 'Extorsión', 'Trata de personas'): return t
    return None
def ses_json():
    """Aggregate the SESNSP victims data (2015-2025 file plus yearly update files) to crime x state x year x sex with 12 monthly counts."""
    ck = {n: i for i, (k, n) in enumerate(SES_CRIMES)}
    sx = {'hombre': 0, 'mujer': 1, 'no identificado': 2}
    files = ses_files()
    yearly = {int(r['ano']) for path, rows in files if path != SES for r in rows}
    agg = {}; states = []
    for path, rows in files:
        for r in rows:
            y = int(r['ano'])
            if path == SES and y in yearly: continue
            c = ses_crime(r)
            if c is None: continue
            s = r['entidad']; s = SES_STATE.get(s, s)
            if s not in states: states.append(s)
            a = agg.setdefault((ck[c], states.index(s), y, sx[r['sexo'].lower()]), [0] * 12)
            for i, m in enumerate(MONTHS): a[i] += int(float(r.get(m) or 0))
    rows = [list(k) + v for k, v in sorted(agg.items()) if any(v)]
    maxyear = max(r[2] for r in rows)
    through = max([i + 1 for r in rows if r[2] == maxyear for i in range(12) if r[4 + i]] or [12])
    metas = [m for m in ses_meta() if m['year'] == maxyear]
    meta = {'maxyear': maxyear, 'through': through, 'update': metas[0] if metas else None}
    return json.dumps({'crimes': [k for k, n in SES_CRIMES], 'states': states, 'rows': rows, 'meta': meta}, ensure_ascii=False, separators=(',', ':'))
def ses_params():
    j = json.loads(ses_json()); return j['meta']
OLD = 'data/sesnsp_old_incidencia_1997_2017.csv'
OLD_CRIMES = [('hd','HOMICIDIOS','DOLOSOS'),('hc','HOMICIDIOS','CULPOSOS'),('ld','LESIONES','DOLOSAS'),('lq','LESIONES','CULPOSAS'),('se','PRIV. DE LA LIBERTAD (SECUESTRO)',None),('ex','DELITOS PATRIMONIALES','EXTORSION'),('vi','DELITOS SEXUALES (VIOLACION)',None),('rv','ROBO COMUN','DE VEHICULOS'),('rc','ROBO COMUN','A CASA HABITACION'),('rn','ROBO COMUN','A NEGOCIO'),('rt','ROBO COMUN','A TRANSEUNTES'),('rh','ROBO EN CARRETERAS',None),('fr','DELITOS PATRIMONIALES','FRAUDE'),('am','OTROS DELITOS','AMENAZAS')]
def _nz(s):
    import unicodedata
    return unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().upper()
def old_json():
    """Aggregate the old-methodology SESNSP state incidence file (1997-2017, incidents) to crime x state x year x 12 months."""
    names = {}
    for r in csv.DictReader(open(SRC, encoding='utf-8')): names[_nz(r['ENTIDAD'])] = r['ENTIDAD']
    names['MEXICO'] = 'Estado de México'
    states = []; agg = {}
    for r in csv.reader(open(OLD, encoding='latin-1')):
        if r[0] == 'ANO': continue
        ci = None
        for i, (k, a, b) in enumerate(OLD_CRIMES):
            if r[3] == a and (b is None or r[4] == b or (a == 'ROBO COMUN' and r[5] == b) or (a == 'DELITOS PATRIMONIALES' and r[4] == b) or (a in ('HOMICIDIOS', 'LESIONES') and r[4] == b)):
                ci = i; break
        if ci is None: continue
        s = names.get(_nz(r[1]), r[1].title())
        if s not in states: states.append(s)
        a = agg.setdefault((ci, states.index(s), int(r[0])), [0] * 12)
        for i in range(12): a[i] += int(r[6 + i] or 0)
    rows = [list(k) + v for k, v in sorted(agg.items())]
    return json.dumps({'crimes': [k for k, a, b in OLD_CRIMES], 'states': states, 'rows': rows}, ensure_ascii=False, separators=(',', ':'))
def page(head, FOOT):
    rows = []
    for r in csv.DictReader(open(SRC, encoding='utf-8')):
        rows.append([int(r['AÑO']), r['ENTIDAD'], int(r['HOMBRES']), int(r['MUJERES']), int(r['DESCONOCIDO']), int(r['TOTAL']), int(r['POBLACION_TOTAL']), round(float(r['TASA_TOTAL']), 2), round(float(r['TASA_HOMBRES']), 2), round(float(r['TASA_MUJERES']), 2)])
    data = json.dumps(rows, ensure_ascii=False, separators=(',', ':'))
    ymax = max(r[0] for r in rows)
    js = r"""<script>(function(){
var R=__DATA__,YMAX=__YMAX__;
var $=function(i){return document.getElementById(i)};
function es(){return !!window.docketEs}
function T(a,b){return es()?b:a}
function nz(s){return s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9 \-]/g," ").replace(/\s+/g," ").trim()}
var NAMES=[];R.forEach(function(r){if(NAMES.indexOf(r[1])<0)NAMES.push(r[1])});
var ALIAS={"cdmx":"Ciudad de México","df":"Ciudad de México","mexico city":"Ciudad de México","edomex":"Estado de México","state of mexico":"Estado de México","national":"Nacional","country":"Nacional","mexico":"Nacional","pais":"Nacional","todo el pais":"Nacional","bc":"Baja California","bcs":"Baja California Sur","nl":"Nuevo León","slp":"San Luis Potosí","qroo":"Quintana Roo"};
function findState(q){q=nz(q);if(ALIAS[q])return ALIAS[q];var best=null;NAMES.forEach(function(n){var m=nz(n);if(m===q)best=n;else if(!best&&(m.indexOf(q)===0&&q.length>=3))best=n});if(best)return best;
 var cands=NAMES.filter(function(n){return q.indexOf(nz(n))>-1}).sort(function(a,b){return b.length-a.length});return cands[0]||null}
var SRCTXT=function(){return T("Source: INEGI, registered deaths by homicide (microdata), with population from CONAPO. Copy served by datamx.io (CKAN dataset \"Homicidios registrados en México por Entidad\", licence CC0), page last updated 2026-11-15, series covers 1990 to "+YMAX+". This is a mirror of the official INEGI data, not INEGI's own portal. Counts are deaths registered as homicide by year of registration and are not the same as the prosecutors' victim counts (SESNSP), which are lower or higher depending on the year.",
 "Fuente: INEGI, defunciones registradas por homicidio (microdatos), con población de CONAPO. Copia publicada por datamx.io (conjunto \"Homicidios registrados en México por Entidad\", licencia CC0), página actualizada el 2026-11-15, serie de 1990 a "+YMAX+". Es una copia del dato oficial de INEGI, no el portal de INEGI. Son defunciones registradas como homicidio por año de registro y no coinciden con las víctimas de las fiscalías (SESNSP).")};
var P="";function out(html){var d=document.createElement("div");d.className="res";d.innerHTML=P+html;P="";$("log").insertBefore(d,$("log").firstChild)}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function fmt(n){return n.toLocaleString("en-US")}
function foot(){return '<p class="small srcl">'+esc(SRCTXT())+' <a href="https://www.inegi.org.mx/sistemas/olap/Proyectos/bd/continuas/mortalidad/DefuncionesHom.asp?c=28820&proy=mort_dh&s=est" target="_blank" rel="noopener noreferrer">INEGI</a> · <a href="https://datamx.io/es/dataset/homicidios-dolosos-registrados-en-mexico-por-entidad-1990-2023" target="_blank" rel="noopener noreferrer">datamx.io</a></p>'}
function series(state,y0,y1,sex,rate){
 var rows=R.filter(function(r){return r[1]===state&&r[0]>=y0&&r[0]<=y1}).sort(function(a,b){return a[0]-b[0]});
 if(!rows.length)return T("No data for that range. Years available: 1990 to "+YMAX+".","Sin datos para ese rango. Años disponibles: 1990 a "+YMAX+".");
 var key=rate?(sex==="m"?8:sex==="w"?9:7):(sex==="m"?2:sex==="w"?3:5);var max=Math.max.apply(null,rows.map(function(r){return r[key]}))||1;
 var lab=rate?T("rate per 100,000","tasa por 100 mil"):T("victims","víctimas");
 var sl=sex==="m"?T("men","hombres"):sex==="w"?T("women","mujeres"):T("all","todos");
 var h='<h3>'+esc(state)+' · '+y0+(y1>y0?'-'+y1:'')+' · '+esc(sl)+' · '+esc(lab)+'</h3><table class="nt"><tr><th>'+T("Year","Año")+'</th><th>'+T("Total","Total")+'</th><th>'+T("Men","Hombres")+'</th><th>'+T("Women","Mujeres")+'</th><th>'+T("Unknown","Desc.")+'</th><th>'+T("Rate /100k","Tasa /100k")+'</th><th></th></tr>';
 rows.forEach(function(r){h+='<tr><td>'+r[0]+'</td><td>'+fmt(r[5])+'</td><td>'+fmt(r[2])+'</td><td>'+fmt(r[3])+'</td><td>'+fmt(r[4])+'</td><td>'+r[7].toFixed(1)+'</td><td class="bar"><i style="width:'+Math.max(1,Math.round(100*r[key]/max))+'%"></i></td></tr>'});
 if(rows.length>1){var s=rows.reduce(function(a,r){return a+r[key]},0);h+='<tr class="sum"><td>'+T("Sum ("+sl+")","Suma ("+sl+")")+'</td><td colspan="6">'+(rate?'':fmt(s))+'</td></tr>'}
 return h+'</table>'+foot()}
function ranking(y,rate){var rows=R.filter(function(r){return r[0]===y&&r[1]!=="Nacional"}).sort(function(a,b){return rate?b[7]-a[7]:b[5]-a[5]});if(!rows.length)return T("No data for that year.","Sin datos para ese año.");
 var key=rate?7:5,max=rows[0][key];var h='<h3>'+T("Ranking by state, ","Ranking por estado, ")+y+' · '+(rate?T("rate per 100,000","tasa por 100 mil"):T("victims","víctimas"))+'</h3><table class="nt"><tr><th>#</th><th>'+T("State","Estado")+'</th><th>'+T("Total","Total")+'</th><th>'+T("Rate /100k","Tasa /100k")+'</th><th></th></tr>';
 rows.forEach(function(r,i){h+='<tr><td>'+(i+1)+'</td><td>'+esc(r[1])+'</td><td>'+fmt(r[5])+'</td><td>'+r[7].toFixed(1)+'</td><td class="bar"><i style="width:'+Math.max(1,Math.round(100*r[key]/max))+'%"></i></td></tr>'});return h+'</table>'+foot()}
function help(){return '<h3>'+T("Commands","Comandos")+'</h3><pre>'+esc(T(
"homicides                      national, all years\nhomicides jalisco              one state, all years\nhomicides jalisco 2015-2025    a year range\nhomicides sinaloa 2019 women   men | women | all\nhomicides chihuahua rate       per-100,000 rate\nranking 2019                   states ranked, add: rate\nstates                         list of states\n\nSESNSP (prosecutors, 2015-2026, monthly):\nfemicide jalisco 2019-2025     also: kidnapping, extortion,\nkidnapping sinaloa women       trafficking, injuries, abduction\nextortion monthly 2025         month by month\nhomicides sesnsp jalisco       intentional homicide, SESNSP\nranking femicide 2024          states ranked\n\nSESNSP OLD (incidents 1997-2017, not victims):\nincidents homicide jalisco 1997-2014\nincidents kidnapping | extortion | rape\nincidents vehicle theft monthly 2012\nhelp | clear",
"homicidios                     nacional, todos los años\nhomicidios jalisco             un estado, todos los años\nhomicidios jalisco 2015-2025   un rango de años\nhomicidios sinaloa 2019 mujeres  hombres | mujeres | todos\nhomicidios chihuahua tasa      tasa por 100 mil\nranking 2019                   estados en orden, agrega: tasa\nestados                        lista de estados\n\nSESNSP (fiscalías, 2015-2026, mensual):\nfeminicidio jalisco 2019-2025  también: secuestro, extorsión,\nsecuestro sinaloa mujeres      trata, lesiones, rapto\nextorsion mensual 2025         mes por mes\nhomicidios sesnsp jalisco      homicidio doloso, SESNSP\nranking feminicidio 2024       estados en orden\n\nSESNSP ANTERIOR (incidentes 1997-2017, no víctimas):\nincidentes homicidio jalisco 1997-2014\nincidentes secuestro | extorsión | violación\nincidentes robo de vehículos mensual 2012\nayuda | limpiar"))+'</pre><p class="small">'+T("Two series are loaded: homicide from INEGI (1990 to "+YMAX+", the default for homicides) and crimes from SESNSP (2015 to 2026, monthly: femicide, kidnapping, extortion and more). Series not loaded yet are listed below.","Hay dos series cargadas: homicidio del INEGI (1990 a "+YMAX+", la opción por defecto para homicidios) y delitos del SESNSP (2015 a 2026, mensual: feminicidio, secuestro, extorsión y más). Las series que faltan aparecen abajo.")+'</p>'}

var SES=null,SESP=null;
function loadSes(){if(!SESP)SESP=fetch("sesnsp.json").then(function(r){return r.json()}).then(function(j){SES=j;return j});return SESP}
var CR=[["tm",/trafico de menores|child trafficking|trafficking of minors/,"Child trafficking","Tráfico de menores"],["cm",/corrupcion de menores|corruption of minors/,"Corruption of minors","Corrupción de menores"],["tr",/\btrata\b|human trafficking|\btrafficking\b/,"Human trafficking","Trata de personas"],["hc",/(culposo|negligent|involuntary).*homicid|homicid.*(culposo|negligent|involuntary)/,"Negligent homicide","Homicidio culposo"],["fe",/feminicid|femicid/,"Femicide","Feminicidio"],["se",/secuestr|kidnap/,"Kidnapping","Secuestro"],["ex",/extorsi|extort/,"Extortion","Extorsión"],["lc",/lesiones|injur/,"Intentional injuries","Lesiones dolosas"],["ra",/\brapto\b|abduction/,"Abduction (rapto)","Rapto"],["hd",/homicid|asesinato|killing|muertes|deaths|\bmurders?\b/,"Intentional homicide","Homicidio doloso"]];
function crimeOf(q){for(var i=0;i<CR.length;i++)if(CR[i][1].test(q))return CR[i];return null}
var MON_EN=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"],MON_ES=["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"];
var SYMAX=__SYMAX__,SMON=__SMON__,SMETA=__SMETA__;
function mname(m){return (es()?["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"]:["January","February","March","April","May","June","July","August","September","October","November","December"])[m-1]}
function partial(){return SMON<12}
function ptxt(){return T("partial, through "+mname(SMON)+", may be revised","parcial, hasta "+mname(SMON)+", puede ser revisado")}
function sfoot(){var u=SMETA||{};var d1=(u.dataset_modified||"").slice(0,10),d2=u.fetched||"";
 var en="Source: SESNSP (Secretariado Ejecutivo del Sistema Nacional de Seguridad Pública), victims of crimes reported by state prosecutors. 2015 to 2025: file IDVFC_NM_dic25.csv, provided by the site owner."+(SYMAX>2025?" "+SYMAX+": datos.gob.mx dataset \""+(u.resource_name||"")+"\", published "+d1+", fetched "+d2+". "+SYMAX+(partial()?" is partial, through "+mname(SMON)+", and may be revised.":" is complete as published.")+" For continuity, "+SYMAX+" extortion and the other crimes exclude the new \"attempt\" subcategories, and a few crimes are grouped (all kidnapping and trafficking subtypes).":"")+" These are victims in investigations opened by state prosecutors, not convictions, and SESNSP revises its figures over time. No population data in these files, so no rates. Static copies kept in the repo (data/), updated by a monthly job.";
 var esx="Fuente: SESNSP (Secretariado Ejecutivo del Sistema Nacional de Seguridad Pública), víctimas de delitos reportadas por las fiscalías estatales. 2015 a 2025: archivo IDVFC_NM_dic25.csv, entregado por el dueño del sitio."+(SYMAX>2025?" "+SYMAX+": conjunto de datos.gob.mx \""+(u.resource_name||"")+"\", publicado el "+d1+", descargado el "+d2+". "+SYMAX+(partial()?" es parcial, hasta "+mname(SMON)+", y puede ser revisado.":" está completo según lo publicado.")+" Por continuidad, la extorsión de "+SYMAX+" y los demás delitos excluyen las nuevas subcategorías de \"tentativa\", y algunos delitos se agrupan (todos los subtipos de secuestro y trata).":"")+" Son víctimas en carpetas de investigación de las fiscalías estatales, no sentencias, y el SESNSP revisa sus cifras con el tiempo. Estos archivos no traen población, por eso no hay tasas. Copias estáticas en el repositorio (data/), actualizadas por un proceso mensual.";
 return '<p class="small srcl">'+esc(T(en,esx))+' <a href="https://www.datos.gob.mx/dataset/incidencia_delictiva" target="_blank" rel="noopener noreferrer">SESNSP / datos.gob.mx</a></p>'}
function sesSel(c,state,y0,y1){var ci=SES.crimes.indexOf(c[0]),si=state==="Nacional"?-1:SES.states.indexOf(state);return SES.rows.filter(function(r){return r[0]===ci&&(si<0||r[1]===si)&&r[2]>=y0&&r[2]<=y1})}
function sesTable(c,state,y0,y1,sex,monthly){
 var rows=sesSel(c,state,y0,y1),name=T(c[2],c[3]),sl=sex==="m"?T("men","hombres"):sex==="w"?T("women","mujeres"):T("all","todos");
 if(!rows.length)return T("No SESNSP data for that selection. Years available: 2015 to "+SYMAX+".","Sin datos del SESNSP para esa selección. Años disponibles: 2015 a "+SYMAX+".");
 var sum=function(a){return a.reduce(function(x,y){return x+y},0)};
 var h='<h3>SESNSP · '+esc(name)+' · '+esc(state)+' · ';var key=sex==="m"?1:sex==="w"?2:0,body="",tot=0,mx=1,L=[];
 if(monthly){var y=Math.min(y1,SYMAX);h+=y+' · '+esc(sl)+' · '+T("victims by month","víctimas por mes")+'</h3>';
  for(var m=0;m<12;m++){var v=[0,0,0,0];sesSel(c,state,y,y).forEach(function(r){v[r[3]+1]+=r[4+m];v[0]+=r[4+m]});L.push([(es()?MON_ES:MON_EN)[m],v,(y===SYMAX&&m+1>SMON)])}}
 else{h+=y0+(y1>y0?'-'+y1:'')+' · '+esc(sl)+' · '+T("victims","víctimas")+'</h3>';
  for(var y=y0;y<=y1;y++){var v=[0,0,0,0];rows.filter(function(r){return r[2]===y}).forEach(function(r){var s=sum(r.slice(4));v[r[3]+1]+=s;v[0]+=s});if(v[0]||y<=SYMAX)L.push([String(y)+(y===SYMAX&&partial()?" ("+ptxt()+")":""),v,false])}}
 L.forEach(function(l){mx=Math.max(mx,l[1][key])});
 h+='<table class="nt"><tr><th>'+(monthly?T("Month","Mes"):T("Year","Año"))+'</th><th>'+T("Total","Total")+'</th><th>'+T("Men","Hombres")+'</th><th>'+T("Women","Mujeres")+'</th><th>'+T("Unknown","Desc.")+'</th><th></th></tr>';
 L.forEach(function(l){var v=l[1];if(l[2]){h+='<tr><td>'+l[0]+'</td><td colspan="5" class="small">'+T("not published yet","aún no publicado")+'</td></tr>';return}tot+=v[key];h+='<tr><td>'+l[0]+'</td><td>'+fmt(v[0])+'</td><td>'+fmt(v[1])+'</td><td>'+fmt(v[2])+'</td><td>'+fmt(v[3])+'</td><td class="bar"><i style="width:'+Math.max(1,Math.round(100*v[key]/mx))+'%"></i></td></tr>'});
 if(L.length>1)h+='<tr class="sum"><td>'+T("Sum ("+sl+")","Suma ("+sl+")")+'</td><td colspan="5">'+fmt(tot)+'</td></tr>';
 return h+'</table>'+sfoot()}
function sesRank(c,y,sex){var key=sex==="m"?1:sex==="w"?2:0;var L=SES.states.map(function(s){var v=[0,0,0,0];sesSel(c,s,y,y).forEach(function(r){var t=r.slice(4).reduce(function(a,b){return a+b},0);v[r[3]+1]+=t;v[0]+=t});return [s,v]}).sort(function(a,b){return b[1][key]-a[1][key]});var mx=Math.max(1,L[0][1][key]);
 var h='<h3>SESNSP · '+esc(T(c[2],c[3]))+' · '+T("ranking by state, ","ranking por estado, ")+y+(y===SYMAX&&partial()?' ('+ptxt()+')':'')+'</h3><table class="nt"><tr><th>#</th><th>'+T("State","Estado")+'</th><th>'+T("Total","Total")+'</th><th>'+T("Men","Hombres")+'</th><th>'+T("Women","Mujeres")+'</th><th></th></tr>';
 L.forEach(function(l,i){h+='<tr><td>'+(i+1)+'</td><td>'+esc(l[0])+'</td><td>'+fmt(l[1][0])+'</td><td>'+fmt(l[1][1])+'</td><td>'+fmt(l[1][2])+'</td><td class="bar"><i style="width:'+Math.max(1,Math.round(100*l[1][key]/mx))+'%"></i></td></tr>'});return h+'</table>'+sfoot()}
function sesRun(q,raw,c){var sex=/\b(men|hombres|male|masculino)\b/.test(q)?"m":/\b(women|mujeres|female|femenino)\b/.test(q)?"w":"a";
 var monthly=/\b(monthly|mensual|month|mes|meses)\b/.test(q);var rank=/^(ranking|rank|top)\b/.test(q);
 var yr=q.match(/\b(20[12]\d)\s*(?:-|a|to)?\s*(20[12]\d)?\b/);var y0=2015,y1=SYMAX;var pre=false;if(yr){y0=+yr[1];y1=yr[2]?+yr[2]:+yr[1];if(y1<y0){var t=y0;y0=y1;y1=t}if(y0<2015){pre=true;y0=2015;if(y1<2015)y1=2015}}
 if(monthly&&!yr){y0=y1=SYMAX}
 var rest=q;CR.forEach(function(x){rest=rest.replace(new RegExp("(?:"+x[1].source+")\\w*","g")," ")});rest=rest.replace(/\b(19[89]\d|20\d\d)\b/g," ").replace(/\b(sesnsp|fiscalias?|prosecutors?|monthly|mensual|month|mes|meses|ranking|rank|top|victims?|victimas?|rate|tasa|men|hombres|women|mujeres|all|todos|male|female|a|to|of|de|en|in|for|por|doloso|dolosas?|culposo)\b/g," ").replace(/-/g," ").replace(/\s+/g," ").trim();
 var st=rest?findState(rest):"Nacional";if(!st){out('<p class="err">'+T("Unknown state: ","Estado desconocido: ")+esc(rest)+'. '+T("Type states for the list.","Escribe estados para ver la lista.")+'</p>');return}
 if(/\b(rate|tasa)\b/.test(q)){out('<p class="err">'+T("SESNSP file has no population data, so no rates. Showing counts.","El archivo del SESNSP no trae población, por eso no hay tasas. Se muestran conteos.")+'</p>');}
 loadSes().then(function(){var h=rank?sesRank(c,yr?y1:(partial()?SYMAX-1:SYMAX),sex):sesTable(c,st,y0,y1,sex,monthly);P='<p class="cmd">'+esc(T("numbers","cifras"))+'&gt; '+esc(raw)+'</p>';if(pre)h='<p class="small">'+T("The victims series starts in 2015. For 1997 to 2017 incidents (a different series, not comparable) type the same query starting with: incidents","La serie de víctimas empieza en 2015. Para incidentes de 1997 a 2017 (otra serie, no comparable) escribe la misma consulta empezando con: incidentes")+'</p>'+h;out(h)},function(){out('<p class="err">'+T("Could not load the SESNSP data.","No se pudo cargar los datos del SESNSP.")+'</p>')})}

var OLDD=null,OLDP=null;
function loadOld(){if(!OLDP)OLDP=fetch("sesnsp_old.json").then(function(r){return r.json()}).then(function(j){OLDD=j;return j});return OLDP}
var OC=[["hc",/(culposo|negligent|involuntary).*homicid|homicid.*(culposo|negligent|involuntary)/,"Negligent homicide","Homicidio culposo"],["lq",/(culposas?|negligent).*(lesiones|injur)|(lesiones|injur\w*).*(culposas?|negligent)/,"Negligent injuries","Lesiones culposas"],["ld",/lesiones|injur/,"Intentional injuries","Lesiones dolosas"],["se",/secuestr|kidnap/,"Kidnapping","Secuestro"],["ex",/extorsi|extort/,"Extortion","Extorsión"],["vi",/violacion|\brape\b/,"Rape (violación)","Violación"],["rv",/vehicul|car theft|auto theft|\bcars?\b/,"Vehicle theft","Robo de vehículos"],["rc",/casa habitacion|burglary|\bhome\b/,"Home burglary","Robo a casa habitación"],["rn",/negocio|\bbusiness\b/,"Business robbery","Robo a negocio"],["rt",/transeunte|pedestrian|street robbery/,"Street robbery","Robo a transeúntes"],["rh",/carretera|highway/,"Highway robbery","Robo en carreteras"],["fr",/fraud/,"Fraud","Fraude"],["am",/amenaza|\bthreats?\b/,"Threats","Amenazas"],["hd",/homicid|asesinato|killing|muertes|deaths|\bmurders?\b/,"Intentional homicide","Homicidio doloso"]];
function oldFoot(){return '<p class="small srcl">'+esc(T("Source: SESNSP, state crime incidence, old methodology, 1997 to December 2017. These are INCIDENTS (presumed crimes in preliminary investigations reported by state prosecutors), not victims. This series ended in 2017 and is NOT comparable with the 2015+ victims series: different crime categories (no femicide, no separate extortion or trafficking detail), and one incident can have several victims (2017: 23,101 intentional homicide incidents here vs 28,867 victims in the new file). Source file: SESNSP's Datos_abiertos_Incidencia_delictiva_Fuero_comun.csv as saved by the Internet Archive on 2018-02-26 (the SESNSP site itself blocks automated downloads). Static copy kept in the repo (data/sesnsp_old_incidencia_1997_2017.csv). Early years, especially 1997, have months that repeat the same value in some states, so trust annual totals more than monthly ones. Totals before about 2010 also reflect weak state reporting and are known to undercount.","Fuente: SESNSP, incidencia delictiva estatal, metodología anterior, 1997 a diciembre de 2017. Son INCIDENTES (presuntos delitos en averiguaciones previas reportadas por las procuradurías estatales), no víctimas. La serie terminó en 2017 y NO es comparable con la serie de víctimas 2015+: las categorías de delito son distintas (no hay feminicidio ni detalle de extorsión o trata), y un incidente puede tener varias víctimas (2017: 23,101 incidentes de homicidio doloso aquí contra 28,867 víctimas en el archivo nuevo). Archivo de origen: Datos_abiertos_Incidencia_delictiva_Fuero_comun.csv del SESNSP, tal como lo guardó el Internet Archive el 2018-02-26 (el sitio del SESNSP bloquea las descargas automáticas). Copia estática en el repositorio (data/sesnsp_old_incidencia_1997_2017.csv). En los primeros años, sobre todo 1997, algunos estados repiten el mismo valor en varios meses, así que conviene confiar más en los totales anuales que en los mensuales. Los totales anteriores a 2010 aproximadamente también reflejan reportes estatales débiles y se sabe que subestiman."))+' <a href="https://historico.datos.gob.mx/busca/dataset/incidencia-delictiva-del-fuero-comun" target="_blank" rel="noopener noreferrer">datos.gob.mx (histórico)</a></p>'}
function oldSel(ci,si,y0,y1){return OLDD.rows.filter(function(r){return r[0]===ci&&(si<0||r[1]===si)&&r[2]>=y0&&r[2]<=y1})}
function oldMon(r,m){return r[3+m]}
function oldTable(c,state,y0,y1,monthly){var ci=OLDD.crimes.indexOf(c[0]),si=state==="Nacional"?-1:OLDD.states.indexOf(state);
 var rows=oldSel(ci,si,y0,y1);if(!rows.length)return T("No data for that selection. Years available in this series: 1997 to 2017.","Sin datos para esa selección. Años disponibles en esta serie: 1997 a 2017.");
 var h='<h3>'+T("SESNSP OLD METHODOLOGY · INCIDENTS (not victims) · ","SESNSP METODOLOGÍA ANTERIOR · INCIDENTES (no víctimas) · ")+esc(T(c[2],c[3]))+' · '+esc(state)+' · ';var L=[],mx=1;
 if(monthly){var y=Math.min(y1,2017);h+=y+' · '+T("by month","por mes")+'</h3>';var rr=oldSel(ci,si,y,y);for(var m=0;m<12;m++)L.push([(es()?MON_ES:MON_EN)[m],rr.reduce(function(a,r){return a+oldMon(r,m)},0),""])}
 else{h+=y0+(y1>y0?'-'+y1:'')+'</h3>';for(var y=y0;y<=y1;y++){var rr=rows.filter(function(r){return r[2]===y});if(!rr.length)continue;var t=0;rr.forEach(function(r){for(var m=0;m<12;m++)t+=oldMon(r,m)});L.push([String(y),t,y>=2015?T("overlaps the 2015+ victims series, not comparable","se traslapa con la serie de víctimas 2015+, no comparable"):""])}}
 L.forEach(function(l){mx=Math.max(mx,l[1])});var tot=0;
 h+='<table class="nt"><tr><th>'+(monthly?T("Month","Mes"):T("Year","Año"))+'</th><th>'+T("Incidents","Incidentes")+'</th><th></th><th></th></tr>';
 L.forEach(function(l){tot+=l[1];h+='<tr><td>'+l[0]+'</td><td>'+fmt(l[1])+'</td><td class="bar"><i style="width:'+Math.max(1,Math.round(100*l[1]/mx))+'%"></i></td><td class="small">'+esc(l[2])+'</td></tr>'});
 if(L.length>1)h+='<tr class="sum"><td>'+T("Sum","Suma")+'</td><td colspan="3">'+fmt(tot)+'</td></tr>';
 return h+'</table><p class="small">'+T("Series break: this series ends in 2017. The victims series (sex, femicide, more detail) starts in 2015. Do not add or splice them.","Corte de serie: esta serie termina en 2017. La serie de víctimas (sexo, feminicidio, más detalle) empieza en 2015. No las sumes ni las empalmes.")+'</p>'+oldFoot()}
function oldRank(c,y){var ci=OLDD.crimes.indexOf(c[0]);var L=OLDD.states.map(function(s,i){var t=0;oldSel(ci,i,y,y).forEach(function(r){for(var m=0;m<12;m++)t+=oldMon(r,m)});return [s,t]}).sort(function(a,b){return b[1]-a[1]});var mx=Math.max(1,L[0][1]);
 var h='<h3>'+T("SESNSP OLD METHODOLOGY · INCIDENTS · ","SESNSP METODOLOGÍA ANTERIOR · INCIDENTES · ")+esc(T(c[2],c[3]))+' · '+T("ranking by state, ","ranking por estado, ")+y+'</h3><table class="nt"><tr><th>#</th><th>'+T("State","Estado")+'</th><th>'+T("Incidents","Incidentes")+'</th><th></th></tr>';
 L.forEach(function(l,i){h+='<tr><td>'+(i+1)+'</td><td>'+esc(l[0])+'</td><td>'+fmt(l[1])+'</td><td class="bar"><i style="width:'+Math.max(1,Math.round(100*l[1]/mx))+'%"></i></td></tr>'});return h+'</table>'+oldFoot()}
function oldRun(q,raw){var monthly=/\b(monthly|mensual|month|mes|meses)\b/.test(q),rank=/\b(ranking|rank|top)\b/.test(q);
 var c=null;for(var i=0;i<OC.length;i++)if(OC[i][1].test(q)){c=OC[i];break}
 if(/feminicid|femicid/.test(q)){out('<p class="err">'+T("Femicide is not a separate category in the old methodology (it starts in the 2015+ victims series). Try: incidents homicide, kidnapping, extortion, injuries, rape, vehicle theft, home burglary, business robbery, street robbery, highway robbery, fraud, threats.","El feminicidio no es una categoría aparte en la metodología anterior (empieza en la serie de víctimas 2015+). Prueba: incidentes homicidio, secuestro, extorsión, lesiones, violación, robo de vehículos, robo a casa habitación, robo a negocio, robo a transeúntes, robo en carreteras, fraude, amenazas.")+'</p>');return}
 if(!c){out('<p class="err">'+T("Add a crime: incidents homicide jalisco 1997-2014, incidents kidnapping, incidents extortion monthly 2012, incidents ranking homicide 2010. Crimes: homicide, negligent homicide, injuries, kidnapping, extortion, rape, vehicle theft, home burglary, business robbery, street robbery, highway robbery, fraud, threats.","Agrega un delito: incidentes homicidio jalisco 1997-2014, incidentes secuestro, incidentes extorsión mensual 2012, incidentes ranking homicidio 2010. Delitos: homicidio, homicidio culposo, lesiones, secuestro, extorsión, violación, robo de vehículos, robo a casa habitación, robo a negocio, robo a transeúntes, robo en carreteras, fraude, amenazas.")+'</p>');return}
 var yr=q.match(/\b(199[7-9]|20[01]\d)\s*(?:-|a|to)?\s*(199[7-9]|20[01]\d)?\b/);var y0=1997,y1=2017;if(yr){y0=+yr[1];y1=yr[2]?+yr[2]:+yr[1];if(y1<y0){var t=y0;y0=y1;y1=t}}if(monthly&&!yr)y0=y1=2017;
 var rest=q;OC.forEach(function(x){rest=rest.replace(new RegExp("(?:"+x[1].source+")\\w*","g")," ")});rest=rest.replace(/\b(19[89]\d|20\d\d)\b/g," ").replace(/\b(incidents?|incidentes?|incidencia|legacy|historic\w*|historico|old|anterior|metodologia|methodology|sesnsp|monthly|mensual|month|mes|meses|ranking|rank|top|robo|robos|theft|de|del|en|in|for|por|a|to|of|doloso|dolosas?|culposo|culposas?|la|el)\b/g," ").replace(/-/g," ").replace(/\s+/g," ").trim();
 var st=rest?findState(rest):"Nacional";if(!st){out('<p class="err">'+T("Unknown state: ","Estado desconocido: ")+esc(rest)+'.</p>');return}
 loadOld().then(function(){var h=rank?oldRank(c,yr?y1:2017):oldTable(c,st,y0,y1,monthly);P='<p class="cmd">'+esc(T("numbers","cifras"))+'&gt; '+esc(raw)+'</p>';out(h)},function(){out('<p class="err">'+T("Could not load the old SESNSP data.","No se pudo cargar los datos antiguos del SESNSP.")+'</p>')})}
var HIST=[],hi=0;
function run(line){var raw=line.trim();if(!raw)return;var q=nz(raw);
 P='<p class="cmd">'+esc(T("numbers","cifras"))+'&gt; '+esc(raw)+'</p>';
 if(/^(clear|limpiar|reset|reiniciar)$/.test(q)){$("log").innerHTML="";return}
 if(/^(help|ayuda|\?)$/.test(q)){out(help());return}
 if(/^(states|estados)$/.test(q)){out('<p>'+NAMES.map(esc).join(" · ")+'</p>');return}
 if(/\b(incidents?|incidentes?|incidencia|legacy|historic\w*|historico)\b/.test(q)){oldRun(q,raw);return}
 var cs=crimeOf(q),isS=/\b(sesnsp|fiscalias?|prosecutors?|monthly|mensual)\b/.test(q);if(cs&&(cs[0]!=="hd"||isS||(/^(ranking|rank|top)\b/.test(q)&&isS))||(isS&&!cs)){sesRun(q,raw,cs||CR[CR.length-1]);return}
 var rate=/\b(rate|tasa|rates|tasas)\b/.test(q);var sex=/\b(men|hombres|male|masculino)\b/.test(q)?"m":/\b(women|mujeres|female|femenino)\b/.test(q)?"w":"a";
 var yr=q.match(/\b(19[89]\d|20\d\d)\s*(?:-|a|to)?\s*(19[89]\d|20\d\d)?\b/);var y0=1990,y1=YMAX;if(yr){y0=+yr[1];y1=yr[2]?+yr[2]:+yr[1];if(y1<y0){var t=y0;y0=y1;y1=t}}
 if(/^(ranking|rank|top)\b/.test(q)){out(ranking(yr?y0:YMAX,rate));return}
 var m=q.match(/^(homicides?|homicidios?|muertes|deaths|killings|asesinatos)\b\s*(.*)$/);
 if(!m&&!findState(q)){out('<p class="err">'+T("Unknown command or state: ","Comando o estado desconocido: ")+esc(raw)+'. '+T("Type help.","Escribe ayuda.")+'</p>');return}
 var rest=m?m[2]:q;var restc=rest.replace(/\b(19[89]\d|20\d\d)\b/g," ").replace(/\b(rate|tasa|rates|tasas|men|hombres|women|mujeres|all|todos|male|female|a|to|of|de|en|in|for|por)\b/g," ").replace(/-/g," ").replace(/\s+/g," ").trim();
 var st=restc?findState(restc):"Nacional";if(!st){out('<p class="err">'+T("Unknown state: ","Estado desconocido: ")+esc(restc)+'. '+T("Type states for the list.","Escribe estados para ver la lista.")+'</p>');return}
 out(series(st,y0,y1,sex,rate))}
$("go").addEventListener("submit",function(e){e.preventDefault();var v=$("cmd").value;HIST.push(v);hi=HIST.length;run(v);$("cmd").value=""});
$("cmd").addEventListener("keydown",function(e){if(e.key==="ArrowUp"&&hi>0){hi--;this.value=HIST[hi];e.preventDefault()}else if(e.key==="ArrowDown"&&hi<HIST.length){hi++;this.value=HIST[hi]||"";e.preventDefault()}});
function stat(){$("srcl0").textContent=SRCTXT();document.querySelectorAll("[data-en]").forEach(function(n){n.textContent=es()?n.getAttribute("data-es"):n.getAttribute("data-en")});$("cmd").placeholder=T("type help, or: homicides jalisco 2015-2025","escribe ayuda, o: homicidios jalisco 2015-2025")}
document.addEventListener("langchange",function(){stat();$("log").innerHTML="";run("help");run("homicides 2015-2025")});
stat();$("cmd").value="";run("homicides 2015-2025");
})();</script>"""
    sp = ses_params()
    js = js.replace('__DATA__', data).replace('__YMAX__', str(ymax)).replace('__SYMAX__', str(sp['maxyear'])).replace('__SMON__', str(sp['through'])).replace('__SMETA__', json.dumps(sp['update'], ensure_ascii=False))
    S = lambda en, es: f'<span data-en="{en}" data-es="{es}">{en}</span>'
    body = (head('Mexico Docket // Numbers', '../') +
      '<header class="panel hero"><div><p class="eyebrow">' + S('NUMBERS // official statistics', 'CIFRAS // estadísticas oficiales') + '</p><h1>' + S('THE NUMBERS', 'LAS CIFRAS') + '</h1>'
      '<p class="tagline">' + S('Query official Mexican statistics like the news terminal. Every result shows its source and as-of date.', 'Consulta estadísticas oficiales de México como en la terminal de noticias. Cada resultado muestra su fuente y su fecha de corte.') + '</p></div></header>'
      '<div class="term"><div class="bar">analyst@mexico-docket:~# ./cifras</div><form id="go" class="prompt"><label for="cmd">' + S('numbers', 'cifras') + '&gt;</label><input id="cmd" class="srch" data-nolang="1" autocomplete="off" spellcheck="false"></form></div>'
      '<section class="panel" id="log"></section>'
      '<section class="panel"><h2>' + S('Series status', 'Estado de las series') + '</h2><table class="nt"><tr><th>' + S('Series', 'Serie') + '</th><th>' + S('Status', 'Estado') + '</th><th>' + S('Source', 'Fuente') + '</th></tr>'
      '<tr><td>' + S('Homicide victims by state, sex, year (1990 to ' + str(ymax) + ')', 'Víctimas de homicidio por estado, sexo y año (1990 a ' + str(ymax) + ')') + '</td><td>' + S('Loaded, annual', 'Cargada, anual') + '</td><td><a href="https://www.inegi.org.mx/sistemas/olap/Proyectos/bd/continuas/mortalidad/DefuncionesHom.asp?c=28820&amp;proy=mort_dh&amp;s=est" target="_blank" rel="noopener noreferrer">INEGI</a> via <a href="https://datamx.io/es/dataset/homicidios-dolosos-registrados-en-mexico-por-entidad-1990-2023" target="_blank" rel="noopener noreferrer">datamx.io</a></td></tr>'
      '<tr><td>' + S('Victims by crime type, state, sex, month, 2015 to 2026 (homicide, femicide, kidnapping, extortion, injuries, trafficking, abduction)', 'Víctimas por delito, estado, sexo y mes, 2015 a 2026 (homicidio, feminicidio, secuestro, extorsión, lesiones, trata, rapto)') + '</td><td>' + S('Loaded: 2015 to 2025 from a static file, 2026 updated monthly from datos.gob.mx (partial year, may be revised)', 'Cargada: 2015 a 2025 desde un archivo estático, 2026 se actualiza cada mes desde datos.gob.mx (año parcial, puede ser revisado)') + '</td><td><a href="https://www.datos.gob.mx/dataset/incidencia_delictiva" target="_blank" rel="noopener noreferrer">SESNSP / datos.gob.mx</a></td></tr>'
      '<tr><td>' + S('Incidents (not victims) by crime, state, month, 1997 to 2017, old methodology. A separate series with a break at 2015, not comparable with the victims series', 'Incidentes (no víctimas) por delito, estado y mes, 1997 a 2017, metodología anterior. Serie aparte con corte en 2015, no comparable con la serie de víctimas') + '</td><td>' + S('Loaded from a static file (Internet Archive copy of the SESNSP file)', 'Cargada desde un archivo estático (copia del Internet Archive del archivo del SESNSP)') + '</td><td><a href="https://historico.datos.gob.mx/busca/dataset/incidencia-delictiva-del-fuero-comun" target="_blank" rel="noopener noreferrer">SESNSP / datos.gob.mx</a></td></tr>'
      '<tr><td>' + S('Missing and unlocated persons', 'Personas desaparecidas y no localizadas') + '</td><td>' + S('Not loaded: official dashboard only, start year unconfirmed', 'No cargada: solo tablero oficial, año de inicio sin confirmar') + '</td><td><a href="https://versionpublicarnpdno.segob.gob.mx/Dashboard/Index" target="_blank" rel="noopener noreferrer">RNPDNO</a></td></tr>'
      '<tr><td>' + S('Press killings and attacks', 'Asesinatos y agresiones a la prensa') + '</td><td>' + S('Not loaded: annual reports (PDF)', 'No cargada: informes anuales (PDF)') + '</td><td><a href="https://articulo19.org/informes/" target="_blank" rel="noopener noreferrer">ARTICLE 19</a></td></tr>'
      '</table><p class="small" id="srcl0"></p></section>' + FOOT + js + '</body></html>')
    return body
