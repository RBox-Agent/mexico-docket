"""Place detection, cartel tagging and story scoring for The Mexico Docket. Heuristic: a headline either names the place or it doesn't."""
import re, math, unicodedata
STATES = {'AGS':'Aguascalientes','BC':'Baja California','BCS':'Baja California Sur','CAM':'Campeche','CHP':'Chiapas','CHH':'Chihuahua','CDMX':'Ciudad de México','COA':'Coahuila','COL':'Colima','DGO':'Durango','GTO':'Guanajuato','GRO':'Guerrero','HGO':'Hidalgo','JAL':'Jalisco','MEX':'Estado de México','MICH':'Michoacán','MOR':'Morelos','NAY':'Nayarit','NL':'Nuevo León','OAX':'Oaxaca','PUE':'Puebla','QRO':'Querétaro','QROO':'Quintana Roo','SLP':'San Luis Potosí','SIN':'Sinaloa','SON':'Sonora','TAB':'Tabasco','TAM':'Tamaulipas','TLAX':'Tlaxcala','VER':'Veracruz','YUC':'Yucatán','ZAC':'Zacatecas'}
def deacc(s): return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
ALIAS = {'AGS':'aguascalientes','BC':'baja california(?! sur)|tijuana|mexicali|ensenada|tecate|rosarito','BCS':'baja california sur|la paz|los cabos|cabo san lucas','CAM':'campeche|ciudad del carmen','CHP':'chiapas|tapachula|tuxtla','CHH':'chihuahua|ciudad juarez|cd\\.? juarez','CDMX':'ciudad de mexico|cdmx|iztapalapa|coyoacan|cuauhtemoc|tlalpan|gustavo a\\.? madero','COA':'coahuila|saltillo|torreon|monclova','COL':'colima|manzanillo','DGO':'durango|gomez palacio','GTO':'guanajuato|leon,|celaya|irapuato|salamanca|silao','GRO':'guerrero|acapulco|chilpancingo|iguala|taxco','HGO':'hidalgo|pachuca','JAL':'jalisco|guadalajara|zapopan|tlaquepaque|tlajomulco|puerto vallarta','MEX':'estado de mexico|edomex|toluca|ecatepec|naucalpan|nezahualcoyotl|texcoco','MICH':'michoacan|morelia|uruapan|zamora|apatzingan','MOR':'morelos|cuernavaca|cuautla','NAY':'nayarit|tepic','NL':'nuevo leon|monterrey|san pedro garza|apodaca|guadalupe, nuevo','OAX':'oaxaca','PUE':'puebla|tehuacan','QRO':'queretaro','QROO':'quintana roo|cancun|playa del carmen|tulum|chetumal|cozumel','SLP':'san luis potosi','SIN':'sinaloa|culiacan|mazatlan|los mochis','SON':'sonora|hermosillo|cajeme|nogales|obregon|san luis rio colorado','TAB':'tabasco|villahermosa','TAM':'tamaulipas|reynosa|matamoros|nuevo laredo|tampico|ciudad victoria','TLAX':'tlaxcala','VER':'veracruz|xalapa|coatzacoalcos|poza rica','YUC':'yucatan|merida','ZAC':'zacatecas|fresnillo'}
STATE_RX = [(k, re.compile(r'\b(?:' + v + r')', re.I)) for k, v in ALIAS.items()]
# a state's own name outranks a city alias from another state
def find_state(t):
    d = deacc(t)
    for k, n in STATES.items():
        if re.search(r'\b' + re.escape(deacc(n)) + r'\b', d, re.I) and not (k == 'BC' and re.search('baja california sur', d, re.I)): return k
    for k, rx in STATE_RX:
        if rx.search(d): return k
    return None
CITY = [ 'Tijuana','Mexicali','Ensenada','Culiacán','Mazatlán','Los Mochis','Hermosillo','Ciudad Obregón','Nogales','Ciudad Juárez','Chihuahua','Torreón','Saltillo','Monclova','Monterrey','Apodaca','Reynosa','Matamoros','Nuevo Laredo','Tampico','Ciudad Victoria','Guadalajara','Zapopan','Tlaquepaque','Tlajomulco','Puerto Vallarta','Morelia','Uruapan','Zamora','Apatzingán','Acapulco','Chilpancingo','Iguala','Taxco','Cuernavaca','Cuautla','Toluca','Ecatepec','Naucalpan','Nezahualcóyotl','Texcoco','Puebla','Tehuacán','Querétaro','Celaya','Irapuato','Salamanca','León','Silao','Aguascalientes','Zacatecas','Fresnillo','Durango','Gómez Palacio','San Luis Potosí','Veracruz','Xalapa','Coatzacoalcos','Poza Rica','Villahermosa','Mérida','Cancún','Playa del Carmen','Tulum','Chetumal','Cozumel','Tapachula','Tuxtla Gutiérrez','Oaxaca','Tepic','Colima','Manzanillo','Pachuca','Tlaxcala','Campeche','La Paz','Los Cabos','Iztapalapa','Coyoacán','Cuauhtémoc','Tlalpan','Gustavo A. Madero','Culiacan']
CITY_RX = re.compile(r'\b(' + '|'.join(re.escape(c) for c in sorted(set(CITY), key=len, reverse=True)) + r')\b')
MUN_RX = [re.compile(r'(?:alcalde(?:sa)?|presidente municipal|presidenta municipal|municipio|ayuntamiento|regidor(?:a)?|s[ií]ndic[oa]) de ((?:[A-ZÁÉÍÓÚÑ][\wáéíóúñ.\'-]+)(?: (?:de |del |la |las |los )?[A-ZÁÉÍÓÚÑ][\wáéíóúñ.\'-]+){0,2})'),
          re.compile(r'\bin ((?:[A-Z][\w.\'-]+)(?: [A-Z][\w.\'-]+){0,2}),\s*(?:' + '|'.join(re.escape(n) for n in STATES.values()) + r')')]
BADPL = re.compile(r'^(?:Mexico|México|Estado|Gobierno|La|El|Los|Las|Hidalgo|Morelos)$')
def find_place(t):
    m = CITY_RX.search(t)
    if m: return m.group(1) if m.group(1) != 'Culiacan' else 'Culiacán'
    for rx in MUN_RX:
        m = rx.search(t)
        if m and not BADPL.match(m.group(1)) and m.group(1) not in STATES.values(): return m.group(1)
    return None
def locate(it):
    t = it['title']
    st = find_state(t) or it.get('qs')
    pl = find_place(t)
    if pl and not st: st = find_state(pl)
    return st, (pl if st else None)

CARTELS = [
 ('CJNG', r'cjng|jalisco nueva generaci|c[aá]rtel (?:de )?jalisco|cartel jalisco|new generation cartel|el mencho'),
 ('Sinaloa Cartel', r'c[aá]rtel de sinaloa|sinaloa cartel|chapitos|mayiza|mayo zambada|zambada|el chapo|chapo guzm|ovidio guzm|iv[aá]n archivaldo|joaqu[ií]n guzm|los chapitos'),
 ('Gulf Cartel', r'c[aá]rtel del golfo|gulf cartel|\bscorpions\b|escorpiones'),
 ('Zetas / Noreste', r'zetas|c[aá]rtel del noreste|northeast cartel|cartel del noreste|\bcdn\b'),
 ('Familia Michoacana', r'familia michoacana|templarios|c[aá]rteles unidos|carteles unidos|la nueva familia|los viagras'),
 ('Beltrán Leyva', r'beltr[aá]n leyva|h-?2\b|c[aá]rtel de los beltr'),
 ('Juárez / La Línea', r'c[aá]rtel de ju[aá]rez|juarez cartel|la l[ií]nea|los mexicles|los aztecas'),
 ('Tijuana / CAF', r'arellano f[eé]lix|c[aá]rtel de tijuana|tijuana cartel'),
 ('Santa Rosa de Lima / CSRL', r'santa rosa de lima|csrl'),
 ('Other / unspecified cartel', r'c[aá]rtel|cartel|narco|crimen organizado|organized crime|sicario|fentan|cartel|delincuencia organizada|huachicol|lavado de dinero|money laundering|trafficking|traficante|tr[aá]fico de drogas|drug'),
]
CART_RX = [(n, re.compile(p, re.I)) for n, p in CARTELS]
def cartel(t):
    for n, rx in CART_RX:
        if rx.search(t): return n
    return ''

MAJOR_OUT = re.compile(r'associated press|\bap\b|reuters|new york times|washington post|cnn|bbc|infobae|el universal|reforma|milenio|proceso|la jornada|animal pol|aristegui|el financiero|excelsior|excélsior|expansi|latinus|mcci|contra la corrupci|insight crime|justice\.gov|doj|treasury|ofac|fgr|uif|dea\b', re.I)
OFFICE = re.compile(r'president[ea]|sheinbaum|l[oó]pez obrador|amlo|gobernador|governor|senador|senator|diputad|fiscal general|fiscal[ií]a general|\bfgr\b|alcalde|mayor|presidente municipal|\bjuez|\bjudge|ministr|scjn|secretari|sedena|semar|guardia nacional|garc[ií]a luna|\buif\b|\bdea\b|\bdoj\b|extradit|general\b|comisionad|rector|c[oó]nsul|embajador|ambassador|cabinet|gabinete', re.I)
BASE = {'convicted':3,'charged':3,'investigated':2,'alleged':1.5,'cleared':1.5,'reported':.5}
def toks(t): return {w for w in re.findall(r"[a-z0-9']{4,}", deacc(t).lower())}
def score_all(items, now, eff):
    """Adds sc (score), n (outlets in cluster) and rep (cluster leader) to each item dict (in memory only)."""
    ts = [toks(i['title']) for i in items]
    parent = list(range(len(items)))
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    inv = {}
    for idx, t in enumerate(ts):
        for w in t: inv.setdefault(w, []).append(idx)
    for idx, t in enumerate(ts):
        if len(t) < 4: continue
        cand = {}
        for w in t:
            lst = inv[w]
            if len(lst) > 40: continue
            for j in lst:
                if j != idx: cand[j] = cand.get(j, 0) + 1
        for j, c in cand.items():
            u = len(t | ts[j])
            if c / u >= .45 and c >= 4: parent[find(idx)] = find(j)
    groups = {}
    for idx in range(len(items)): groups.setdefault(find(idx), []).append(idx)
    for g in groups.values():
        for idx in g:
            i = items[idx]; age = max((now - eff(i)).total_seconds() / 3600, 0)
            s = BASE[i['st']] + (1.5 if OFFICE.search(i['title']) else 0) + (1 if MAJOR_OUT.search(i['src']) else 0) + min(len({items[k]['src'] for k in g}) - 1, 4) + 2 * math.exp(-age / 48)
            i['sc'] = round(s, 2)
        lead = max(g, key=lambda k: items[k]['sc'])
        for idx in g:
            items[idx]['rep'] = (idx == lead); items[idx]['n'] = len({items[k]['src'] for k in g})

V = r'asesin|matan|mataron|ejecut|ataque|atacad|amenaz|desaparec|secuestr|killed|shot|murder|threat|hallan muert|privad[oa] de la vida|homicidio'
TOPICS = [
 ('Missing persons & fosas', r'desaparecid|fosas?\b|fosa clandestina|restos humanos|crematorio clandest|inhumaci[oó]n clandest|hallazgo de (?:cuerpos|restos)|localizan (?:cuerpos|restos)|no localizad|desaparici[oó]n|mass grave|disappeared|missing persons'),
 ('Madres buscadoras & search collectives', r'buscadoras?\b|buscadores\b|madres buscadoras|colectivos? de (?:b[uú]squeda|madres|familiares|desaparecid)|madres en b[uú]squeda|guerreros buscadores|solecito|rastreadoras|searching mothers|search mothers'),
 ('Journalists & activists attacked', r'(?:periodista|comunicador|reportero|fot[oó]grafo|defensor(?:a)? (?:de derechos|ambiental|del territorio)|activista|l[ií]der (?:social|ind[ií]gena|comunitari[oa])|journalist|activist).{0,80}(?:' + V + r')|(?:' + V + r').{0,60}(?:periodista|comunicador|reportero|activista|defensor(?:a)? (?:de derechos|ambiental)|journalist|activist)'),
 ('Femicide', r'feminicid|femicid'),
 ('Extortion & kidnapping', r'extorsi|secuestr|kidnap|cobro de piso|derecho de piso|extortion'),
 ('Fuel theft', r'huachicol|robo de combustible|fuel theft|toma clandestina|combustible robado'),
 ('Migrants', r'(?:migrante|migrant|indocumentad).{0,80}(?:abus|violaci|muert|asesin|secuestr|desaparec|masacre|tortur|detenid|extorsi|abuse|killed|kidnap)|(?:abus|masacre|secuestr).{0,60}(?:migrante|migrant)'),
 ('Military & police abuse', r'(?:ej[eé]rcito|militar|sedena|marina|semar|guardia nacional|polic[ií]a).{0,80}(?:abus|tortur|ejecuci[oó]n extrajudicial|desaparici[oó]n forzada|violaci[oó]n a los derechos|derechos humanos|masacre|uso excesivo)|tortura|ejecuci[oó]n extrajudicial|desaparici[oó]n forzada'),
 ('US cases: indictments, sanctions, extraditions', r'\bofac\b|treasury|extradit|\bdea\b|departamento de justicia|justice department|departamento del tesoro|(?:estados unidos|eu\b|eeuu).{0,50}(?:acusa|sanci|extradit|inculp)|indict|unsealed'),
 ('Official-cartel collusion', r'(?:alcald|polic[ií]a|funcionari|gobernador|militar|diputad|regidor|ex?alcalde|jefe de polic).{0,70}(?:c[aá]rtel|narco|crimen organizado|delincuencia organizada|cjng|chapitos|vinculad[oa]s? (?:al|con) (?:c[aá]rtel|crimen))|(?:c[aá]rtel|narco|crimen organizado|delincuencia organizada).{0,60}(?:alcald|polic[ií]a municipal|funcionari|gobernador|diputad|regidor)|narcopol[ií]tic|narcoalcald|narcogobernador'),
 ('Homicide', r'homicid|asesin|\bmatan\b|mataron|masacre|ejecutad[oa]s?\b|ejecutan|ejecutaron|balacera|killed|murder|massacre|shot dead|hallan muert|privad[oa] de la vida'),
 ('Fosas & remains found', r'fosa clandestina|fosas clandestinas|crematorio|restos (?:humanos|[oó]seos)|osamenta|cuerpos (?:enterrados|hallados|localizados)|hallan (?:cuerpos|restos)|pozo con restos'),
]
TOP_RX = [(n, re.compile(p, re.I)) for n, p in TOPICS]
def topics(t):
    d = t
    return [n for n, rx in TOP_RX if rx.search(d)]
def admit_topics(t):
    # Homicide is a tag only: it does not by itself admit a headline into the archive
    return [n for n in topics(t) if n != 'Homicide']
