import urllib.parse
import geo
# (name, lane, url)  lanes: fed | state | local | board | org
# 'News search' feeds are Google News searches (Mexico edition, Spanish): the source name comes from each headline.
def _g(q, lang='es'):
    if lang == 'es': return 'https://news.google.com/rss/search?q=' + urllib.parse.quote(q) + '&hl=es-419&gl=MX&ceid=MX:es-419'
    return 'https://news.google.com/rss/search?q=' + urllib.parse.quote(q) + '&hl=en-US&gl=US&ceid=US:en'
ACCS = '(detenido OR detenida OR arrestado OR "vinculado a proceso" OR investigación OR denuncia OR corrupción OR desvío OR fraude OR sentenciado OR "orden de aprehensión")'
STATE_FEEDS = []
for a, n in geo.STATES.items():
    STATE_FEEDS.append((f'State search: {n} (municipal)', 'st:' + a, _g(f'when:7d "{n}" (alcalde OR "presidente municipal" OR regidor OR síndico OR policía OR ayuntamiento) {ACCS}')))
    STATE_FEEDS.append((f'State search: {n} (state)', 'st:' + a, _g(f'when:7d "{n}" (gobernador OR diputado OR fiscalía OR "secretario de" OR funcionario OR cártel OR narco) {ACCS}')))
FEEDS0 = [
 ("La Jornada","fed","https://www.jornada.com.mx/rss/edicion.xml"),
 ("Infobae México","fed","https://www.infobae.com/arc/outboundfeeds/rss/category/mexico/"),
 ("MCCI (Mexicanos contra la Corrupción)","fed","https://contralacorrupcion.mx/feed/"),
 ("SinEmbargo","fed","https://www.sinembargo.mx/feed"),
 ("Reforma","fed","https://www.reforma.com/rss/portada.xml"),
 ("InSight Crime","org","https://www.insightcrime.org/feed/"),
 ("Borderland Beat","org","https://www.borderlandbeat.com/feeds/posts/default?alt=rss"),
 ("Mexico Daily Post","fed","https://mexicodailypost.com/feed/"),
 ("US DOJ press releases","fed","https://www.justice.gov/news/rss?type=press_release&m=1"),
 ("News search: cartels (ES)","org",_g('when:7d (cártel OR cártel OR narcotráfico OR "crimen organizado") (detenido OR capturado OR vinculado OR sentenciado OR extraditado OR sanción)')),
 ("News search: cartels (EN)","org",_g('when:7d Mexico cartel (arrested OR indicted OR sentenced OR extradited OR sanctioned OR charged)','en')),
 ("News search: CJNG","org",_g('when:7d CJNG OR "Jalisco Nueva Generación" OR "El Mencho" (detenido OR capturado OR investigación OR sanción)')),
 ("News search: Sinaloa Cartel","org",_g('when:7d "Cártel de Sinaloa" OR Chapitos OR Mayiza OR "Mayo Zambada" (detenido OR capturado OR sentenciado OR extradición OR acusación)')),
 ("News search: other cartels","org",_g('when:7d ("Cártel del Golfo" OR "Cártel del Noreste" OR "La Familia Michoacana" OR "Cárteles Unidos" OR "Beltrán Leyva" OR "Cártel de Juárez" OR "Santa Rosa de Lima") (detenido OR capturado OR investigación OR sentenciado)')),
 ("News search: officials and cartels","fed",_g('when:7d (alcalde OR gobernador OR diputado OR policía OR militar OR funcionario) (cártel OR "crimen organizado" OR narco) (detenido OR investigado OR vinculado OR acusado)')),
 ("News search: FGR","fed",_g('when:7d FGR OR "Fiscalía General de la República" (vincula OR detiene OR acusa OR "orden de aprehensión" OR cateo OR investigación)')),
 ("News search: UIF and money laundering","fed",_g('when:7d UIF OR "Unidad de Inteligencia Financiera" OR "lavado de dinero" (congela OR cuentas OR denuncia OR investigación OR sanción)')),
 ("News search: federal corruption","fed",_g('when:7d (corrupción OR desvío OR peculado OR "Auditoría Superior" OR ASF) (secretaría OR "gobierno federal" OR Pemex OR IMSS OR "funcionario federal")')),
 ("News search: governors","state",_g('when:7d (gobernador OR exgobernador OR "fiscal estatal") (detenido OR investigado OR acusado OR desafuero OR corrupción OR "orden de aprehensión")')),
 ("News search: legislators","state",_g('when:7d (diputado OR senador OR legislador) (detenido OR investigado OR desafuero OR acusado OR corrupción)')),
 ("News search: mayors","local",_g('when:7d (alcalde OR alcaldesa OR "presidente municipal" OR exalcalde) (detenido OR investigado OR vinculado OR acusado OR corrupción OR renuncia)')),
 ("News search: police","local",_g('when:7d (policía OR "policía municipal" OR "guardia nacional" OR "director de seguridad") (detenidos OR investigados OR vinculados OR "ligados" OR corrupción)')),
 ("News search: judges and prosecutors","board",_g('when:7d (juez OR magistrado OR fiscal OR ministerio público) (investigación OR denuncia OR "juicio político" OR corrupción OR sanción)')),
 ("News search: INE, courts and public bodies","board",_g('when:7d (INE OR "Poder Judicial" OR IMSS OR ISSSTE OR Pemex OR CFE OR universidad) (corrupción OR fraude OR desvío OR investigación OR denuncia)')),
 ("News search: extraditions to the US","fed",_g('when:7d extradición OR extraditado OR extraditan Estados Unidos México narcotraficante')),
 ("News search: US charges and sanctions","fed",_g('when:7d (OFAC OR Treasury OR DEA OR "Justice Department") Mexico cartel (sanctions OR indictment OR charges OR sentenced)','en')),
 ("News search: contractors and business","org",_g('when:7d (empresa OR contratista OR "empresas fantasma" OR huachicol) (fraude OR lavado OR desvío OR investigación OR detenido)')),
 ("News search: nonprofits and unions","org",_g('when:7d (sindicato OR "asociación civil" OR ONG) (fraude OR desvío OR corrupción OR investigación)')),
 ("Pie de Página","org","https://piedepagina.mx/feed/"),
 ("Zona Docs","org","https://www.zonadocs.mx/feed/"),
 ("Quinto Elemento Lab","org","https://quintoelab.org/feed"),
 ("Artículo 19","org","https://articulo19.org/feed/"),
 ("Data Cívica","org","https://datacivica.org/feed/"),
 ("A dónde van los desaparecidos","org","https://adondevanlosdesaparecidos.org/feed/"),
 ("SERAPAZ","org","https://serapaz.org.mx/feed/"),
 ("La Jornada: política","fed","https://www.jornada.com.mx/rss/politica.xml"),
 ("News search: madres buscadoras","org",_g('when:7d ("madres buscadoras" OR buscadoras OR "colectivo de búsqueda" OR "madre buscadora")')),
 ("News search: fosas and remains found","org",_g('when:7d ("fosa clandestina" OR "fosas clandestinas" OR "restos humanos" OR crematorio OR osamenta OR "hallazgo de cuerpos")')),
 ("News search: buscadoras attacked","org",_g('when:7d (buscadora OR "madre buscadora" OR "colectivo de búsqueda") (asesinada OR amenazada OR atacada OR desaparecida OR agredida OR secuestrada)')),
 ("News search: journalists and activists attacked","org",_g('when:7d (periodista OR activista OR "defensor ambiental" OR "defensora de derechos") (asesinado OR asesinada OR atacado OR amenazado OR desaparecido OR secuestrado)')),
 ("News search: missing persons","org",_g('when:7d ("persona desaparecida" OR desaparecidos OR "desaparición forzada" OR "ficha de búsqueda" OR "Comisión Nacional de Búsqueda")')),
 ("News search: extortion and kidnapping","org",_g('when:7d (extorsión OR secuestro OR "cobro de piso") (detenido OR vinculado OR sentenciado OR banda OR rescatan)')),
 ("News search: femicide","org",_g('when:7d (feminicidio OR feminicidios OR feminicida) (detenido OR vinculado OR sentenciado OR fiscalía OR víctima)')),
 ("News search: homicides of officials and journalists","org",_g('when:7d (asesinado OR asesinan OR homicidio) (alcalde OR candidato OR funcionario OR regidor OR policía OR periodista)')),
 ("News search: fuel theft","org",_g('when:7d (huachicol OR "robo de combustible" OR "toma clandestina") (detenido OR aseguran OR Pemex OR investigación)')),
 ("News search: migrant abuses","org",_g('when:7d migrantes (abuso OR secuestro OR masacre OR asesinados OR tortura OR extorsión OR detenidos) México')),
 ("News search: military and police abuses","fed",_g('when:7d (ejército OR militares OR "guardia nacional" OR policía) (tortura OR "ejecución extrajudicial" OR "desaparición forzada" OR "derechos humanos" OR abuso)')),
]
FEEDS = STATE_FEEDS + FEEDS0
