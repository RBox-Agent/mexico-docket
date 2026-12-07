"""Numbers page for the Mexico Docket: a terminal over official-statistics series. Each result shows source and as-of date."""
import csv, json
SRC = 'data/homicidios_inegi_datamx.csv'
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
"homicides                      national, all years\nhomicides jalisco              one state, all years\nhomicides jalisco 2015-2025    a year range\nhomicides sinaloa 2019 women   men | women | all\nhomicides chihuahua rate       per-100,000 rate\nranking 2019                   states ranked, add: rate\nstates                         list of states\nhelp | clear",
"homicidios                     nacional, todos los años\nhomicidios jalisco             un estado, todos los años\nhomicidios jalisco 2015-2025   un rango de años\nhomicidios sinaloa 2019 mujeres  hombres | mujeres | todos\nhomicidios chihuahua tasa      tasa por 100 mil\nranking 2019                   estados en orden, agrega: tasa\nestados                        lista de estados\nayuda | limpiar"))+'</pre><p class="small">'+T("The only series loaded now is homicide (INEGI, 1990 to "+YMAX+"). Other categories (femicide, kidnapping, extortion, missing persons) are listed below as not loaded yet.","La única serie cargada ahora es homicidio (INEGI, 1990 a "+YMAX+"). Otras categorías (feminicidio, secuestro, extorsión, desaparecidos) aparecen abajo como aún no cargadas.")+'</p>'}
var HIST=[],hi=0;
function run(line){var raw=line.trim();if(!raw)return;var q=nz(raw);
 P='<p class="cmd">'+esc(T("numbers","cifras"))+'&gt; '+esc(raw)+'</p>';
 if(/^(clear|limpiar|reset|reiniciar)$/.test(q)){$("log").innerHTML="";return}
 if(/^(help|ayuda|\?)$/.test(q)){out(help());return}
 if(/^(states|estados)$/.test(q)){out('<p>'+NAMES.map(esc).join(" · ")+'</p>');return}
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
    js = js.replace('__DATA__', data).replace('__YMAX__', str(ymax))
    S = lambda en, es: f'<span data-en="{en}" data-es="{es}">{en}</span>'
    body = (head('Mexico Docket // Numbers', '../') +
      '<header class="panel hero"><div><p class="eyebrow">' + S('NUMBERS // official statistics', 'CIFRAS // estadísticas oficiales') + '</p><h1>' + S('THE NUMBERS', 'LAS CIFRAS') + '</h1>'
      '<p class="tagline">' + S('Query official Mexican statistics like the news terminal. Every result shows its source and as-of date.', 'Consulta estadísticas oficiales de México como en la terminal de noticias. Cada resultado muestra su fuente y su fecha de corte.') + '</p></div></header>'
      '<div class="term"><div class="bar">analyst@mexico-docket:~# ./cifras</div><form id="go" class="prompt"><label for="cmd">' + S('numbers', 'cifras') + '&gt;</label><input id="cmd" class="srch" data-nolang="1" autocomplete="off" spellcheck="false"></form></div>'
      '<section class="panel" id="log"></section>'
      '<section class="panel"><h2>' + S('Series status', 'Estado de las series') + '</h2><table class="nt"><tr><th>' + S('Series', 'Serie') + '</th><th>' + S('Status', 'Estado') + '</th><th>' + S('Source', 'Fuente') + '</th></tr>'
      '<tr><td>' + S('Homicide victims by state, sex, year (1990 to ' + str(ymax) + ')', 'Víctimas de homicidio por estado, sexo y año (1990 a ' + str(ymax) + ')') + '</td><td>' + S('Loaded, annual', 'Cargada, anual') + '</td><td><a href="https://www.inegi.org.mx/sistemas/olap/Proyectos/bd/continuas/mortalidad/DefuncionesHom.asp?c=28820&amp;proy=mort_dh&amp;s=est" target="_blank" rel="noopener noreferrer">INEGI</a> via <a href="https://datamx.io/es/dataset/homicidios-dolosos-registrados-en-mexico-por-entidad-1990-2023" target="_blank" rel="noopener noreferrer">datamx.io</a></td></tr>'
      '<tr><td>' + S('Victims by crime type, monthly 2015 to 2025 (femicide, kidnapping, extortion, homicide)', 'Víctimas por delito, mensual 2015 a 2025 (feminicidio, secuestro, extorsión, homicidio)') + '</td><td>' + S('Not loaded: the official files block automated downloads', 'No cargada: los archivos oficiales bloquean descargas automáticas') + '</td><td><a href="https://www.datos.gob.mx/dataset/incidencia_delictiva" target="_blank" rel="noopener noreferrer">SESNSP / datos.gob.mx</a></td></tr>'
      '<tr><td>' + S('Missing and unlocated persons', 'Personas desaparecidas y no localizadas') + '</td><td>' + S('Not loaded: official dashboard only, start year unconfirmed', 'No cargada: solo tablero oficial, año de inicio sin confirmar') + '</td><td><a href="https://versionpublicarnpdno.segob.gob.mx/Dashboard/Index" target="_blank" rel="noopener noreferrer">RNPDNO</a></td></tr>'
      '<tr><td>' + S('Press killings and attacks', 'Asesinatos y agresiones a la prensa') + '</td><td>' + S('Not loaded: annual reports (PDF)', 'No cargada: informes anuales (PDF)') + '</td><td><a href="https://articulo19.org/informes/" target="_blank" rel="noopener noreferrer">ARTICLE 19</a></td></tr>'
      '</table><p class="small" id="srcl0"></p></section>' + FOOT + js + '</body></html>')
    return body
