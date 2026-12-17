"""DIRECCION VISUAL: el manual del motor que lee el director y el control, sin IA, de lo que el director pide.
Las listas salen del motor (capacidades.py). Los criterios salen de cerebro/guias/animacion.md. Aqui no hay gustos, solo el contrato."""
import cerebro, capacidades, conocimiento, sonido
from guionista import medidas, numeros

CAP = capacidades.leer()
ROPA = 'uniforme casaca saco camisa chaleco poncho pollera vestido habito tunica armadura bata'.split()
SOMBREROS = 'ninguno gorra quepi bicornio morrion casco aviador sombrero paja copa boina chullo mascaypacha corona manto'.split()
PELOS = 'corto largo trenzas mono rulos calvo'.split()
MANO = 'espada lanza fusil libro papel carta bandera catalejo martillo pala pico microfono celular copa antorcha'.split()
CARAS = 'neutra feliz triste enojo sorpresa pensativa calma'.split()
COLORES, GESTOS, HORAS, CLIMAS, ANCHO = CAP['telas'], CAP['gestos'], CAP['horas'], CAP['climas'], CAP['objetos']
LUGARES = [x for x in CAP['lugares'] if x != 'vacio']; SIN_SUELO = ('estudio', 'espacio', 'aire', 'vacio')   # un escenario dibujado necesita un suelo donde apoyarse
MOV_PER = 'camina corre vuela entra sale mira aparece desaparece'.split()
MOV_OBJ = 'entra sale mueve vuela aparece desaparece se_convierte tiembla vibra late brilla cae se_hunde gira crece encoge dispara activa humea'.split()
MAX_DIBUJOS, MAX_TOMAS = 5, 3   # cada dibujo es una consulta a Claude

AUTOR = '''Eres director de videos cortos animados. Decides qué se ve, desde dónde y cómo cambia, para que una idea se entienda y se recuerde. Trabajas con un motor de dibujo que solo hace lo que está en su manual. Respondes SOLO con un JSON válido, sin comentarios.'''


def criterio(a=None, extra=''):
    return conocimiento.receta('imagen', a, extra) + '\n\nCÓMO SE DECIDE\n' + conocimiento.seccion('animacion', 'Elegir', 'Composicion', 'Camara', 'Ritmo', 'Continuidad', 'Luz', 'Personajes')


MOTOR = f'''EL MOTOR
El video son de 1 a 5 "actos". Un acto es un espacio que dura una o varias frases. Cada frase es una "escena". Cada acto usa UN recurso:

"teatro": un lugar con objetos y, solo si hacen falta, personas ("elenco" puede ir vacío).
"toma": una ilustración de pantalla completa, dibujada y animada a medida, donde puede pasar cualquier cosa: ver por dentro, un fenómeno, una transformación, una escena amplia. Se describe en "tomas" y el acto la usa con "toma": "id". Cada acción del acto es un momento de la toma: {{"cuando": palabra, "quien": "toma", "hace": "momento", "que": "qué cambia en ese instante"}}. Máximo {MAX_TOMAS} en el video.
"grafico": datos reales que crecen o se comparan. "grafico": {{"tipo", "datos"}}. Acción: {{"cuando", "quien": "grafico", "hace": "avanza", "hasta": 0 a 1}}. Tipos:
  curva: {{"series": [{{"nombre", "color", "v": [números]}}], "x": [etiquetas], "unidad"}}; para interés compuesto, {{"interes": {{"capital", "tasa", "anios"}}, "unidad"}} y el programa hace la cuenta
  columnas: {{"items": [{{"nombre", "v", "pais": código de 2 letras}}], "unidad", "resalta": índice}} (2 a 6)
  pictograma: {{"total": 10 a 100, "parte", "texto"}}. linea_tiempo: {{"hitos": [{{"cuando", "que": máximo 4 palabras}}]}} (2 a 5). flujo: {{"pasos": [{{"texto": 1 o 2 palabras, "emoji"}}], "ciclo": true o false}} (2 a 5)
"comparacion": la pantalla partida en dos. "lados": [{{"id": "lado1", "nombre", "pais", "lugar", "hora", "fondo", "objetos", "elenco"}}, {{"id": "lado2", ...}}]. En cada lado solo se ve x de 27 a 73: pon uno o dos elementos cerca de 50 y con escala .6 a .9. Los ids no se repiten entre lados. {{"quien": "lado2", "hace": "aparece"}} lo hace entrar.

COSAS DE CADA ACTO
- lugar: {', '.join(LUGARES)}. "estudio" es un fondo liso para mirar una sola cosa. hora: {', '.join(HORAS)}. clima (opcional): {', '.join(CLIMAS)}.
- luz (opcional): {', '.join(CAP['luz'])}. frente (opcional, algo oscuro cerca de la cámara que da profundidad): {', '.join(CAP['frente'])}. entra (cómo llega este acto): {', '.join(CAP['pasos'])}.
- x va de 0 (izquierda) a 100 (derecha); y es la altura: 0 en el suelo, 100 arriba. Todo puede tener "y". Lo que se ve mejor está entre x 15 y 85. Una persona ocupa 22 de ancho; deja 24 entre personas.
- objetos (máximo 5): {{"id", "tipo", "x", "y", "escala" (.3 a 1.8), "mira", "color", "texto", "texto2", "pais", "delante": true, "en": id de otro objeto sobre el que está}}. Tipos y ancho: {', '.join(f'{k} {v}' for k, v in ANCHO.items())}.
  cartel, periodico, pergamino y numero muestran "texto" (máximo 14 letras) y "texto2" (máximo 26). balanza compara "texto" y "texto2". mapa es el del Perú; "ciudad" marca un punto. emoji dibuja el emoji de "texto": úsalo solo para cosas pequeñas; nunca para lo principal, ni para órganos.
- "fondos": hasta 3 escenarios dibujados para este video, cuando el país, la época o el sitio importan. {{"id": "qué se ve a lo lejos, época, país y detalles que lo hacen inconfundible, sin personas"}}. El acto lo usa con "fondo": "id" y un lugar con suelo (campo, desierto, plaza, mar, sala, bajo_agua). Con fondo no agregues casas, iglesias ni muros.
- "propios": hasta 2 objetos que no están en la lista. {{"id": "cómo es y qué hace al activarse"}}. En objetos, "tipo": "propio" y el mismo id. Ancho 39.
- "tomas": {{"id": "descripción para quien la dibuja: qué se ve cerca, al medio y lejos; qué es fijo; qué cambia en cada momento, numerados desde 0 igual que las acciones del acto; colores; qué debe entender quien mira"}}. Describe una imagen fuerte y sencilla, no un collage. Con "hora": "noche" el texto de arriba sale claro; con "dia", oscuro: elige la que contraste con la parte alta de la toma.
- Entre tomas, fondos y propios, máximo {MAX_DIBUJOS}.

PERSONAS, si hacen falta
- "actores" se definen una vez: ropa ({', '.join(ROPA)}), color y color2 ({', '.join(COLORES)}), piel (clara, trigue, morena, oscura), pelo ({', '.join(PELOS)}), pelo_color (negro, castano, canoso), barba (bigote, barba, patillas), lentes (true), banda (true: presidencial), sombrero ({', '.join(SOMBREROS)}), sombrero_color, escala (niños .7).
  uniforme = militar o marino; casaca = militar de la independencia; tunica = inca; pollera = mujer andina; habito = religioso; armadura = conquistador. Cada uno según su época y oficio.
- elenco: {{"id", "x", "mira": "izquierda" o "derecha", "pose", "mano", "en": id de barca, buque, velero, caballito o caballo}}. mano: {', '.join(MANO)}, o un emoji.

CADA ESCENA
{{"voz", "fuentes", "intencion": "entender, comparar, ver cambiar, ubicarse, sentir o descubrir", "fuerte": [1 o 2 trozos literales de la voz, de 1 a 4 palabras: salen gigantes], "camara": {{"a", "zoom", "mueve", "desde", "corte"}}, "acciones": [...]}}
- camara.a: id de algo, "todo", o en una toma o gráfico [x, y] de 0 a 100 de la pantalla. zoom 1 a 2.6 (1.4 medio, 2 cerca). mueve: {', '.join(CAP['mueve_camara'])}; "recorre" va de "desde" hasta "a". corte: true cambia de golpe.
- Acción: {{"cuando": palabra literal de la voz, "quien": id, "hace", "a": x de destino, "y": altura de destino, "desde"/"hacia": "izquierda" o "derecha", "factor": para crece y encoge, "en": id en que se_convierte, "cara", "mano", "sonido": opcional, uno de {', '.join(sonido.EFECTOS)}}}. Máximo 3 "sonido" en el video.
- Personas hacen: {', '.join(GESTOS)}; y se mueven: {', '.join(MOV_PER)}. cara: {', '.join(CARAS)}.
- Objetos hacen: {', '.join(MOV_OBJ)}. activa: abre el pergamino, golpea el mazo, inclina la balanza, deposita el voto, o lo que haga un objeto propio.
- Una frase puede no tener acciones si la cámara o la imagen ya lo dicen todo.

VERDAD DE LO QUE SE VE
- El dibujo también afirma. Quién gana, qué se hunde, quién muere, la hora, el uniforme, la bandera y el lugar deben ser ciertos. En cada acto escribe "hechos": lo que el dibujo da por cierto y la fuente. Si la fuente no dice la hora, usa "dia".
- En una toma científica o imaginaria, lo que no está a escala o es un supuesto no se presenta como foto: que se note que es un esquema.
- Los números de un gráfico salen de las fuentes; si es un ejemplo, la escena lleva "ejemplo": true.
- Personas vivas: no se dibujan; usa una figura genérica u objeto. Personajes históricos: solo haciendo lo documentado o algo neutro.'''

EJEMPLO = '''FORMA DEL JSON (solo la estructura; no copies sus decisiones):
{"suficiente": true, "falta": "", "plan": "en dos frases: qué recurso usa cada acto y por qué", "titulo": "...", "descripcion": "...", "musica": ["estilo", "segunda opción"],
 "actores": {}, "propios": {}, "fondos": {}, "tomas": {"volcan": "Corte de una montaña... Momento 0: ... Momento 1: ..."},
 "actos": [
  {"recurso": "toma", "toma": "volcan", "hora": "noche", "luz": "natural", "frente": null, "entra": "corte", "hechos": "...", "escenas": [{"voz": "...", "fuentes": ["F2"], "intencion": "descubrir", "fuerte": ["..."], "camara": {"a": [50, 70], "zoom": 1.5, "mueve": "aleja"}, "acciones": [{"cuando": "sube", "quien": "toma", "hace": "momento", "que": "el magma llega a la grieta"}]}]},
  {"recurso": "teatro", "lugar": "costa", "hora": "amanecer", "fondo": null, "entra": "fundido", "hechos": "...", "objetos": [{"id": "bote", "tipo": "barca", "x": 40}], "elenco": [], "escenas": []}]}'''


def texto_total(r): return ' '.join(str(x.get('voz', '')) for x in r.get('frases') or [])
def escenas(f): return [e for a in f.get('actos') or [] for e in a.get('escenas') or []]


def partes(a):
    """Donde hay objetos y personas: el acto mismo, o sus dos lados."""
    return (a.get('lados') or []) if a.get('recurso') == 'comparacion' else [a]


def arreglar(f):
    """Detalles menores que no valen otra consulta a la IA."""
    F, TM = f.get('fondos') or {}, f.get('tomas') or {}; lista = lambda v: [o for o in v or [] if isinstance(o, dict)]
    for a in f.get('actos') or []:
        if a.get('recurso') not in CAP['recursos']: a['recurso'] = 'toma' if a.get('toma') in TM else 'teatro'
        for k, ok, d in (('luz', CAP['luz'], None), ('frente', CAP['frente'], None), ('entra', CAP['pasos'], 'fundido'), ('clima', CLIMAS, None), ('hora', HORAS, 'dia')):
            if a.get(k) not in ok: a[k] = d
        a['objetos'], a['elenco'] = (lista(a.get('objetos')), lista(a.get('elenco'))) if a['recurso'] == 'teatro' else ([], [])
        if a['recurso'] == 'grafico' and a.get('lugar') not in LUGARES: a['lugar'] = 'estudio'
        if a['recurso'] == 'comparacion':
            for i, s in enumerate(a.get('lados') or [], 1): s.update(id=f'lado{i}', objetos=lista(s.get('objetos')), elenco=lista(s.get('elenco')), hora=s.get('hora') if s.get('hora') in HORAS else a['hora'])
        for s in partes(a):
            if s.get('fondo') not in F: s['fondo'] = None
            for o in s['objetos'] + s['elenco']:
                for k, lo, hi, d in (('x', -20, 120, 50), ('y', 0, 100, None), ('escala', .3, 1.8, None)):
                    try: o[k] = max(lo, min(hi, float(o[k])))
                    except (KeyError, TypeError, ValueError):
                        o.pop(k, None)
                        if d is not None: o[k] = d
                for k in ('color', 'color2', 'mano', 'en', 'pose', 'texto', 'texto2', 'pais'):
                    if o.get(k) in (None, '', 'ninguno', 'null'): o.pop(k, None)
        ids = {o.get('id') for s in partes(a) for o in s['objetos'] + s['elenco']}; libre = a['recurso'] in ('toma', 'grafico')
        def punto(v):
            if libre: return [max(0., min(100., float(q))) for q in v] if isinstance(v, list) and len(v) == 2 and all(isinstance(q, (int, float)) for q in v) else None
            return v if isinstance(v, str) and v in ids else None
        for e in a.get('escenas') or []:
            voz = cerebro.plano(e.get('voz', '')); e['fuerte'] = [x for x in e.get('fuerte') or [] if isinstance(x, str) and cerebro.plano(x).strip(' .,;:¿?¡!') in voz][:2]; e['acciones'] = lista(e.get('acciones'))
            for c in e['acciones']:
                if cerebro.plano(c.get('cuando') or '').strip(' .,;:¿?¡!') not in voz: c.pop('cuando', None)
                if c.get('cara') not in CARAS: c.pop('cara', None)
                if a['recurso'] == 'toma': c.update(quien='toma', hace='momento')
                if a['recurso'] == 'grafico': c.update(quien='grafico', hace='avanza')
                for k, lo, hi in (('a', -34, 134), ('y', 0, 110), ('factor', .15, 3), ('hasta', 0, 1)):
                    if k in c:
                        try: c[k] = max(lo, min(hi, float(c[k])))
                        except (TypeError, ValueError): c.pop(k)
            m = e.get('camara') if isinstance(e.get('camara'), dict) else {}
            try: z = float(m.get('zoom') or 1)
            except (TypeError, ValueError): z = 1.
            e['camara'] = {'a': punto(m.get('a')) or 'todo', 'zoom': max(1., min(2.6, z)), 'mueve': m['mueve'] if m.get('mueve') in CAP['mueve_camara'] else 'quieta', **({'desde': punto(m['desde'])} if punto(m.get('desde')) else {}), **({'corte': True} if m.get('corte') is True else {})}
    for p in (f.get('actores') or {}).values():
        for k in list(p):
            if p[k] in (None, '', 'ninguno', 'ninguna', False): p.pop(k)
    return f


def _num(v): return isinstance(v, (int, float)) and not isinstance(v, bool)


def revisar_grafico(g, d):
    """Los datos de un grafico tienen que estar completos y ser numeros."""
    t, q = g.get('tipo'), g.get('datos') or {}
    if t not in CAP['graficos']: return [f'{d}: el gráfico "{t}" no existe; usa {", ".join(CAP["graficos"])}']
    if t == 'curva': ok = all(_num((q.get('interes') or {}).get(k)) for k in ('capital', 'tasa', 'anios')) or bool(q.get('series')) and all(len(s.get('v') or []) > 1 and all(map(_num, s['v'])) for s in q['series'])
    elif t == 'columnas': ok = 2 <= len(q.get('items') or []) <= 6 and all(_num(i.get('v')) and i.get('nombre') for i in q['items'])
    elif t == 'pictograma': ok = _num(q.get('total')) and _num(q.get('parte')) and 10 <= q['total'] <= 100 and 0 <= q['parte'] <= q['total']
    elif t == 'linea_tiempo': ok = 2 <= len(q.get('hitos') or []) <= 5 and all(h.get('cuando') and h.get('que') for h in q['hitos'])
    else: ok = 2 <= len(q.get('pasos') or []) <= 5 and all(p.get('texto') for p in q['pasos'])
    return [] if ok else [f'{d}: los datos del gráfico "{t}" están incompletos o no son números']


def cifras_grafico(g):
    """Los numeros que el publico lee en el grafico. De una curva, el inicio y el final."""
    q = g.get('datos') or {}; L = [i.get('v') for i in q.get('items') or []] + [q.get('total'), q.get('parte')] + [h.get('cuando') for h in q.get('hitos') or []]
    for s in q.get('series') or []: L += [s['v'][0], s['v'][-1]] if s.get('v') else []
    return ' '.join(str(int(v)) if isinstance(v, float) and v == int(v) else str(v) for v in L if v is not None)


def revisar(f, fuentes, largo, libre=False):
    """Control sin IA: estructura, nombres que existen en el motor y ninguna cifra que no este en las fuentes citadas."""
    mal = []; act, act_ = f.get('actos') or [], f.get('actores') or {}; E = escenas(f); TM = f.get('tomas') or {}
    if not f.get('titulo') or not f.get('descripcion'): mal.append('Falta titulo o descripcion')
    if not libre and 'comentario' in cerebro.plano(str(E[-1].get('voz', '') if E else '')): mal.append('El final no debe pedir comentarios: termina en la frase que se recuerda')
    if not 1 <= len(act) <= 6: mal.append(f'Debe haber de 1 a 5 actos, hay {len(act)}')
    if not libre and len(E) >= 7 and len(act) < 2: mal.append('Todo pasa en un solo espacio: usa al menos dos actos')
    if any(not a.get('escenas') for a in act): mal.append('Hay un acto sin escenas')
    pal = sum(len(str(e.get('voz', '')).split()) for e in E); M = medidas(largo); lo, hi = (8, 190) if libre else M['rango']
    if not lo <= pal <= hi: mal.append(f"La voz total debe tener de {M['pal']} palabras, tiene {pal}")
    for n, p in act_.items():
        for k, ok in (('ropa', ROPA), ('sombrero', SOMBREROS), ('pelo', PELOS), ('color', COLORES), ('color2', COLORES), ('piel', ['clara', 'trigue', 'morena', 'oscura']), ('barba', ['bigote', 'barba', 'patillas'])):
            if k in p and p[k] not in ok: mal.append(f'Actor {n}: {k} "{p[k]}" no existe; usa uno de: {", ".join(ok)}')
    for i, a in enumerate(act, 1):
        R = a['recurso']; ob, el = {}, {}; citadas = {x for e in a.get('escenas') or [] for x in e.get('fuentes') or []}; cuenta = any(e.get('ejemplo') for e in a.get('escenas') or [])   # en un calculo de ejemplo los numeros son del ejemplo
        if R == 'toma' and a.get('toma') not in TM: mal.append(f'Acto {i}: la toma "{a.get("toma")}" no está descrita en "tomas"')
        if R == 'grafico':
            g = a.get('grafico') or {}; m = revisar_grafico(g, f'Acto {i}'); mal += m or ([] if cuenta else numeros(cifras_grafico(g), citadas, fuentes, f'Acto {i}, gráfico'))
        if R == 'comparacion' and len(a.get('lados') or []) != 2: mal.append(f'Acto {i}: una comparación necesita 2 lados')
        for s in partes(a):
            if R in ('teatro', 'comparacion') and s.get('lugar') not in LUGARES: mal.append(f'Acto {i}: lugar "{s.get("lugar")}" no existe')
            if s.get('fondo') and s.get('lugar') in SIN_SUELO: mal.append(f'Acto {i}: "{s["lugar"]}" no tiene suelo para el fondo "{s["fondo"]}"; usa campo, plaza, sala, desierto, mar o bajo_agua, o convierte la escena en una toma')
            o1, e1 = {o.get('id'): o for o in s['objetos']}, {o.get('id'): o for o in s['elenco']}
            if set(o1) & set(e1) or (set(o1) | set(e1)) & (set(ob) | set(el)): mal.append(f'Acto {i}: hay dos cosas con el mismo id')
            ob.update(o1); el.update(e1)
            for o in o1.values():
                if o.get('en') and (o['en'] not in o1 or o['en'] == o['id'] or o1[o['en']].get('en')): mal.append(f'Acto {i}: {o["id"]} está apoyado en "{o["en"]}", que no es un objeto del suelo de este acto')
            for o in e1.values():
                if o.get('en') and o['en'] not in o1: mal.append(f'Acto {i}: {o["id"]} va encima de "{o["en"]}", que no está en objetos')
        for n, o in el.items():
            if n not in act_: mal.append(f'Acto {i}: "{n}" está en el elenco pero no en actores')
            if o.get('pose') and o['pose'] not in GESTOS: mal.append(f'Acto {i}: la pose "{o["pose"]}" no existe')
        for n, o in ob.items():
            if o.get('tipo') == 'propio':
                if n not in (f.get('propios') or {}): mal.append(f'Acto {i}: el objeto propio "{n}" no está descrito en "propios"')
            elif o.get('tipo') not in ANCHO: mal.append(f'Acto {i}: el tipo de objeto "{o.get("tipo")}" no existe')
            mal += [] if cuenta else numeros(f"{o.get('texto', '')} {o.get('texto2', '')}", citadas, fuentes, f'Acto {i}, objeto {n}')
        for j, e in enumerate(a.get('escenas') or [], 1):
            d = f'Acto {i}, escena {j}'; n = len(str(e.get('voz', '')).split()); mal += [] if e.get('ejemplo') else numeros(e.get('voz', ''), e.get('fuentes') or [], fuentes, d)
            if not 2 <= n <= 28: mal.append(f'{d}: la frase tiene {n} palabras; divídela o complétala (6 a 18)')
            for c in e['acciones']:
                q, h = c.get('quien'), c.get('hace')
                if R in ('toma', 'grafico') or R == 'comparacion' and q in ('lado1', 'lado2') and h == 'aparece': continue
                if q not in ob and q not in el: mal.append(f'{d}: "{q}" no está en el lugar')
                elif q in el and h not in GESTOS + MOV_PER: mal.append(f'{d}: una persona no puede hacer "{h}"')
                elif q in ob and h not in MOV_OBJ + ['mira']: mal.append(f'{d}: un objeto no puede hacer "{h}"')
                elif h == 'se_convierte' and c.get('en') not in ob: mal.append(f'{d}: "{q}" se convierte en "{c.get("en")}", que no está en objetos')
    if len(f.get('propios') or {}) > 2: mal.append('Máximo 2 objetos propios')
    if len(TM) > MAX_TOMAS: mal.append(f'Máximo {MAX_TOMAS} tomas')
    if sum(len(f.get(k) or {}) for k in ('propios', 'fondos', 'tomas')) > MAX_DIBUJOS: mal.append(f'Máximo {MAX_DIBUJOS} dibujos entre tomas, fondos y propios')
    return list(dict.fromkeys(mal))
