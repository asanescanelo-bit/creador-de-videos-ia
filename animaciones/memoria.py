"""MEMORIA: que se hizo en cada video, cuanto costo y que se aprendio. Vive en cerebro/memoria.db, solo en esta PC.
  python memoria.py                 resumen y lecciones por aprobar
  python memoria.py aprobar|apagar|descartar <leccion>
  python memoria.py olvidar <video> borra lo guardado de un video
La app propone lecciones; una persona las aprueba. Ver cerebro/guias/aprendizaje.md"""
import collections, json, pathlib, re, sqlite3, sys, time
import biblioteca

DB = biblioteca.CEREBRO / 'memoria.db'; LECCIONES = biblioteca.CEREBRO / 'guias' / 'lecciones.md'
CLASES = 'factual tecnico narrativo visual sonoro preferencia motor'.split()
REPETIDO = 3   # en cuantos videos distintos tiene que verse un problema para proponer una leccion


def _db():
    c = sqlite3.connect(DB, timeout=30)
    c.executescript('''CREATE TABLE IF NOT EXISTS videos(nombre TEXT PRIMARY KEY, cuando REAL, idea TEXT, pregunta TEXT, enfoque TEXT, tema TEXT, recursos TEXT, notas TEXT, estado TEXT, consumo TEXT);
    CREATE TABLE IF NOT EXISTS experiencias(id INTEGER PRIMARY KEY, video TEXT, cuando REAL, etapa TEXT, clase TEXT, tipo TEXT, detalle TEXT, correccion TEXT, resultado TEXT);'''); return c


# ---------- Registro de un trabajo ----------
class Registro:
    """Anota cada llamada a la IA, cada etapa y cada problema en registro.json, dentro de la carpeta del video."""
    def __init__(s, carpeta):
        s.p = pathlib.Path(carpeta) / 'registro.json'; s.etapa, s.t0 = 'inicio', time.time()
        s.d = json.loads(s.p.read_text('utf-8')) if s.p.exists() else dict(llamadas=[], etapas=[], problemas=[])
    def entrar(s, etapa): s.cerrar_etapa(); s.etapa, s.t0 = etapa, time.time()
    def cerrar_etapa(s):
        if s.etapa != 'inicio': s.d['etapas'].append(dict(etapa=s.etapa, seg=round(time.time() - s.t0, 1))); s.guardar()
        s.etapa = 'inicio'
    def llamada(s, **k): s.d['llamadas'].append(dict(etapa=s.etapa, **k)); s.guardar()
    def problema(s, etapa, clase, tipo, detalle, correccion='', resultado=''): s.d['problemas'].append(dict(etapa=etapa, clase=clase, tipo=tipo, detalle=str(detalle)[:400], correccion=str(correccion)[:300], resultado=resultado)); s.guardar()
    def guardar(s): s.p.write_text(json.dumps(s.d, ensure_ascii=False, indent=1), encoding='utf-8')
    def consumo(s):
        L = s.d['llamadas']; por = collections.OrderedDict()
        for x in L: y = por.setdefault(x['etapa'], dict(llamadas=0, entrada=0, salida=0, seg=0)); y['llamadas'] += 1; y['entrada'] += x.get('entrada', 0); y['salida'] += x.get('salida', 0); y['seg'] = round(y['seg'] + x.get('seg', 0), 1)
        return dict(llamadas=len(L), entrada=sum(x.get('entrada', 0) for x in L), salida=sum(x.get('salida', 0) for x in L), equivale_usd=round(sum(x.get('usd', 0) for x in L), 3), seg=round(sum(x['seg'] for x in s.d['etapas'])), por_etapa=por)


ACTUAL = None   # el trabajo en curso; un proceso hace un video a la vez
def abrir(carpeta): global ACTUAL; ACTUAL = Registro(carpeta); return ACTUAL
def llamada(**k):
    if ACTUAL: ACTUAL.llamada(**k)
def problema(*a, **k):
    if ACTUAL: ACTUAL.problema(*a, **k)


# ---------- Lo vivido ----------
def recursos(f):
    """Con que se conto cada acto: teatro, toma, grafico..."""
    return [a.get('recurso') or 'teatro' for a in f.get('actos') or []]


def recordar(nombre, f, estado, notas=None):
    """Guarda el video terminado (o fallido) y sus problemas. Repetirlo reemplaza lo anterior."""
    c = _db(); r = ACTUAL; x = f.get('concepto') or {}
    c.execute('INSERT OR REPLACE INTO videos VALUES(?,?,?,?,?,?,?,?,?,?)', (nombre, time.time(), f.get('idea'), f.get('pregunta'), x.get('enfoque'), f.get('tema'), json.dumps(recursos(f)), json.dumps(notas or {}, ensure_ascii=False), estado, json.dumps(r.consumo() if r else {}, ensure_ascii=False)))
    c.execute("DELETE FROM experiencias WHERE video=? AND clase!='preferencia'", (nombre,))
    for p in (r.d['problemas'] if r else []): c.execute('INSERT INTO experiencias(video,cuando,etapa,clase,tipo,detalle,correccion,resultado) VALUES(?,?,?,?,?,?,?,?)', (nombre, time.time(), p['etapa'], p['clase'], p['tipo'], p['detalle'], p['correccion'], p['resultado']))
    c.commit(); c.close(); proponer()


def comentario(video, idea, texto):
    """Lo que dijo la persona de un video. Es una experiencia, no una regla."""
    c = _db(); c.execute('INSERT INTO experiencias(video,cuando,etapa,clase,tipo,detalle,correccion,resultado) VALUES(?,?,?,?,?,?,?,?)', (video, time.time(), 'todo', 'preferencia', 'comentario', f'{texto} (sobre: {idea})'[:500], '', '')); c.commit(); c.close()


def ultimos(n=5):
    """Enfoques y recursos de los ultimos videos, para no repetir la misma formula."""
    c = _db(); L = [dict(enfoque=e, recursos=json.loads(r or '[]')) for e, r in c.execute("SELECT enfoque, recursos FROM videos WHERE estado LIKE 'listo%' ORDER BY cuando DESC LIMIT ?", (n,))]; c.close(); return L


def parecidos(a, n=2):
    """Que se aprendio en videos de tema o enfoque parecido: solo problemas que se corrigieron bien."""
    import conocimiento as k
    c = _db(); F = [dict(id=v, tema=f'{t} {i}', enfoque=e or '') for v, t, i, e in c.execute('SELECT nombre, tema, idea, enfoque FROM videos')]; q, e = k._consulta(a); sal = []
    for f in k.buscar(F, q, dict(tema=2), n, 4): sal += [f'{t}: {d} -> se arregló con: {x}' for t, d, x in c.execute("SELECT tipo, detalle, correccion FROM experiencias WHERE video=? AND resultado='bien' AND correccion!='' LIMIT 3", (f['id'],))]
    c.close(); return sal


# ---------- De la experiencia a la leccion ----------
def proponer():
    """Un problema repetido en varios videos se vuelve una leccion PROPUESTA. No se usa hasta que alguien la apruebe."""
    import conocimiento as k
    c = _db(); L = c.execute("SELECT tipo, etapa, clase, count(DISTINCT video), group_concat(DISTINCT video), max(correccion) FROM experiencias WHERE clase NOT IN ('preferencia','motor') GROUP BY tipo HAVING count(DISTINCT video)>=?", (REPETIDO,)).fetchall(); c.close(); ya = {f['id'] for f in k.fichas('lecciones')}; n = 0
    for tipo, etapa, clase, veces, videos, arreglo in L:
        if tipo == 'otro': continue   # sin un tipo fijo no se sabe si es el mismo problema
        c = _db(); b = c.execute("SELECT correccion FROM experiencias WHERE tipo=? AND resultado='bien' AND correccion NOT IN ('', 'sin resolver al entregar') ORDER BY rowid DESC LIMIT 1", (tipo,)).fetchone()
        ej = c.execute("SELECT detalle FROM experiencias WHERE tipo=? ORDER BY rowid DESC LIMIT 1", (tipo,)).fetchone(); c.close()
        arreglo = (b[0] if b else '') + (f' Ejemplo del problema: {ej[0][:200]}' if ej else '')
        i = 'repetido-' + re.sub(r'[^a-z0-9]+', '-', k._plano(tipo)).strip('-')[:40]
        if i in ya: continue
        t = LECCIONES.read_text('utf-8'); corte = t.find('\n## Ya convertidas'); corte = len(t) if corte < 0 else corte
        ficha = f"\n### {i}\netapa: {etapa if etapa in ('guion', 'imagen', 'sonido', 'investigacion') else 'imagen'} | cuando: siempre | clase: {clase} | estado: propuesta | confianza: baja | origen: {veces} videos ({videos[:120]})\nProblema repetido: {tipo}. {'Se arregló así: ' + arreglo if arreglo else 'Escribe aquí qué hacer.'}\n"
        LECCIONES.write_text(t[:corte] + ficha + t[corte:], encoding='utf-8'); n += 1; print(f'  memoria: nueva lección propuesta, {i} (falta aprobarla)')
    return n


def estado(nombre, nuevo):
    t = LECCIONES.read_text('utf-8'); m = re.search(rf'^### {re.escape(nombre)}\n(.*)$', t, re.M)
    if not m: raise LookupError('No existe la lección ' + nombre)
    if nuevo == 'descartada': fin = re.search(r'^##', t[m.end():], re.M); t = t[:m.start()] + (t[m.end() + fin.start():] if fin else '')
    else: t = t[:m.start(1)] + re.sub(r'estado: \w+', 'estado: ' + nuevo, m[1]) + t[m.end(1):]
    LECCIONES.write_text(t, encoding='utf-8')


def olvidar(video): c = _db(); c.execute('DELETE FROM videos WHERE nombre=?', (video,)); n = c.execute('DELETE FROM experiencias WHERE video=?', (video,)).rowcount; c.commit(); c.close(); return n


if __name__ == '__main__':
    import conocimiento as k
    q = sys.argv[1:]
    if len(q) == 2 and q[0] in ('aprobar', 'apagar', 'descartar'): estado(q[1], dict(aprobar='activa', apagar='apagada', descartar='descartada')[q[0]]); print('Listo:', q[1], q[0])
    elif len(q) == 2 and q[0] == 'olvidar': print('Borrado:', olvidar(q[1]), 'experiencias')
    else:
        c = _db(); print('ÚLTIMOS VIDEOS')
        for n, e, r, s, u in c.execute('SELECT nombre, enfoque, recursos, estado, consumo FROM videos ORDER BY cuando DESC LIMIT 12'): u = json.loads(u or '{}'); print(f"  {n[:44]:44} {str(e)[:18]:18} {', '.join(json.loads(r or '[]')):32} {s} | {u.get('llamadas', '?')} llamadas, {u.get('salida', 0)} tokens escritos, {u.get('seg', 0) / 60:.0f} min")
        print('\nPROBLEMAS MÁS FRECUENTES')
        for t, n in c.execute("SELECT tipo, count(DISTINCT video) n FROM experiencias WHERE clase!='preferencia' GROUP BY tipo ORDER BY n DESC LIMIT 8"): print(f'  {n} videos: {t}')
        P = [f for f in k.fichas('lecciones') if f.get('estado') == 'propuesta']; print('\nLECCIONES POR APROBAR' if P else '\nNo hay lecciones por aprobar')
        for f in P: print(f"  {f['id']}: {f['texto']}")
