"""EVALUACION: mira el video antes de dibujarlo entero y corrige SOLO lo que falla.
1. Medidas sin IA, sacadas del motor: que esta cortado, encimado, minusculo o quieto.
2. Un critico (Claude, otro que el que dirigio) mira fotos de cada escena con esas medidas en la mano.
3. Cada falla va a quien la puede arreglar: el dibujo de una pieza, o la direccion de un acto. Lo demas no se toca.
4. Se vuelven a mirar solo las escenas tocadas. Si quedo peor, se vuelve atras. Maximo dos vueltas.
Gravedades y limites: cerebro/guias/evaluacion.md"""
import hashlib, json, pathlib, re, shutil, subprocess
import numpy as np
import conocimiento, cuento, direccion, guionista, medida, memoria, render, sonido

VUELTAS = 2
TEXTO = (200, 540)   # franja donde el motor pone la voz escrita (cuento.js, texto): nada importante debe taparla
TIPOS = {'cortado': 'queda cortado por el borde', 'pequeno': 'tan chico que no se distingue', 'encimado': 'cosas o personas una sobre otra', 'texto_compite': 'un letrero o rotulo choca con la voz escrita u otro texto',
         'flota': 'algo que debería apoyarse está flotando', 'vacio': 'gran parte del cuadro sin nada que ver', 'no_muestra': 'la imagen no muestra lo que dice la voz', 'ilegible': 'un texto no se puede leer',
         'tosco': 'el dibujo se ve roto, sucio o sin forma', 'quieto': 'nada cambia durante la frase', 'incoherente': 'cambia sin motivo entre escenas', 'otro': 'ninguno de los anteriores'}


def huella(f, carpeta):
    """Identifica lo que se evaluo: el motor, la direccion y los dibujos propios. Si algo cambia, la evaluacion ya no vale para ese video."""
    h = hashlib.sha1(); A = pathlib.Path(__file__).resolve().parent
    for n in render.MOTOR: h.update((A / n).read_bytes() if (A / n).exists() else b'')
    h.update(json.dumps([f.get('actos'), f.get('escenas'), f.get('actores')], ensure_ascii=False, sort_keys=True, default=str).encode())
    for n in sorted(f.get('propios') or []): q = carpeta / f'{n}.js'; h.update(q.read_bytes() if q.exists() else b'')
    return h.hexdigest()[:16]
GRAVE = ('critica', 'importante')
CRITICO = '''Eres crítico de animación. No hiciste este video y no lo defiendes. Miras fotos como las vería alguien mayor en el celular, sin sonido, que no conoce el tema. Respondes SOLO con un JSON válido.'''


# ---------- 1. Medidas del motor ----------
def _gris(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-vf', 'scale=54:96', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True); return np.frombuffer(r.stdout, np.uint8).astype(float)


def _fotos(f, carpeta, ids):
    """Dos fotos por escena (al empezar a actuar y al final) con sus medidas."""
    E = [e for e in f['escenas'] if e['id'] in ids]; T = [(e['id'], e['ini'] + (e['fin'] - e['ini']) * q) for e in E for q in (.3, .92)]
    d = carpeta / '_mirar'; shutil.rmtree(d, ignore_errors=True); M = []; av = render.fotos(carpeta, [t for _, t in T], d, M)
    return [dict(id=i, t=round(t, 2), foto=d / f'n{n:03d}.jpg', med=m) for n, ((i, t), m) in enumerate(zip(T, M))], av


def medir(f, F):
    """Problemas que se miden sin opinar. Devuelve {id de escena: [problemas]}."""
    sal, A = {}, f['actos']; por = {}
    for x in F: por.setdefault(x['id'], []).append(x)
    for e in f['escenas']:
        L = por.get(e['id']) or []
        if not L: continue
        a = A[e['acto']]; c = e.get('camara') or {}; act = {q.get('quien') for q in e.get('acciones') or []}; sale = {q.get('quien') for q in e.get('acciones') or [] if q.get('hace') in ('sale', 'desaparece', 'se_convierte')}
        mal = sal.setdefault(e['id'], [])
        for x in L:
            for k in (x['med'] or {}).get('cosas') or []:
                if k['id'] in sale or k.get('en'): continue
                w, h = k['x1'] - k['x0'], k['y1'] - k['y0']; vis = max(0, min(k['x1'], k['lim1']) - max(k['x0'], k['lim0'])) * max(0, min(k['y1'], 1920) - max(k['y0'], 0)) / max(1, w * h)
                importa = k['id'] == c.get('a') or k['id'] in act
                if importa and vis < .55: mal.append(f"[cortado] {k['id']} se ve solo en un {round(vis * 100)} % (cortado por el borde)")
                if k['id'] == c.get('a') and h < 230 and a.get('recurso', 'teatro') == 'teatro': mal.append(f"[pequeno] {k['id']} es el centro del plano pero mide {round(h)} px de alto: no se distingue")
                tapa = max(0, min(k['y1'], TEXTO[1]) - max(k['y0'], TEXTO[0])) / max(1, h)
                if k.get('tipo') in ('cartel', 'letrero', 'rotulo') and tapa > .3 and vis > .2: mal.append(f"[texto_compite] el letrero {k['id']} está a la altura de la voz escrita y compite con ella")
            P = [k for k in (x['med'] or {}).get('cosas') or [] if k['es'] == 'per' and not k.get('en')]
            for i, p in enumerate(P):
                for q in P[i + 1:]:
                    s = min(p['x1'], q['x1']) - max(p['x0'], q['x0'])
                    if s > .5 * min(p['x1'] - p['x0'], q['x1'] - q['x0']) and abs(p['y1'] - q['y1']) < 60: mal.append(f"[encimado] {p['id']} y {q['id']} están encimados")
        if len(L) == 2:
            dif = float(np.abs(_gris(L[0]['foto']) - _gris(L[1]['foto'])).mean())
            if dif < 2.2 and not e.get('acciones') and (e.get('camara') or {}).get('mueve') in (None, 'quieta'): mal.append('[quieto] la imagen casi no cambia en toda la frase')
        sal[e['id']] = list(dict.fromkeys(mal))
    return {k: v for k, v in sal.items() if v}


# ---------- 2. El critico ----------
def _hojas(F, carpeta, nombre):
    """Fotos en hojas de 12 (6 x 2), con el id de la escena debajo."""
    H = []
    for n in range(0, len(F), 12):
        G = F[n:n + 12]; d = carpeta / f'_{nombre}{n // 12}'; shutil.rmtree(d, ignore_errors=True); d.mkdir()
        for i, x in enumerate(G): shutil.copy(x['foto'], d / f'n{i:03d}.jpg')
        s = carpeta / f'_{nombre}{n // 12}.jpg'; subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(d / 'n%03d.jpg'), '-vf', f'scale=300:-1,tile=6x{-(-len(G) // 6)}:padding=6:color=white', '-frames:v', '1', str(s)], check=True); shutil.rmtree(d)
        H.append((s, [x['id'] for x in G]))
    return H


def piezas_de(f, a):
    """Que dibujos de Claude usa un acto: su toma, su fondo y sus objetos propios."""
    q = [a.get('toma'), *(s.get('fondo') for s in direccion.partes(a)), *(o['tipo'] for s in direccion.partes(a) for o in s.get('objetos') or [] if str(o.get('tipo')).startswith('propio'))]
    return [x for x in dict.fromkeys(q) if x and x in f['propios']]


def criticar(f, carpeta, F, med, av, nombre='critica'):
    H = _hojas(F, carpeta, nombre); P = cuento.piezas(f); C = f['cuento']
    E = [dict(id=e['id'], voz=e['voz'], intencion=e.get('intencion'), recurso=C['actos'][e['acto']].get('recurso', 'teatro'), lo_que_debe_verse=(C['tomas'] or {}).get(C['actos'][e['acto']].get('toma'), '')[:400] if C['actos'][e['acto']].get('toma') else None, piezas=piezas_de(f, f['actos'][e['acto']]), medido=med.get(e['id']), hechos=C['actos'][e['acto']].get('hechos'))
         for e in f['escenas'] if e['id'] in {x['id'] for x in F}]
    t = medida.preguntar(f'''Abre con Read estas imágenes: {', '.join(s.name for s, _ in H)}. Son fotos del video, dos por escena (cuando empieza a actuar y al final), de izquierda a derecha y de arriba abajo. Escena de cada foto, en orden: {' | '.join(f"{s.name}: {', '.join(i)}" for s, i in H)}.
El texto grande de arriba es la voz en subtítulos: está bien que esté ahí.
ESCENAS: {json.dumps(E, ensure_ascii=False)}
"medido" son medidas exactas del programa: tómalas como ciertas. AVISOS DEL DIBUJO: {av or 'ninguno'}

CÓMO MIRAR
{conocimiento.seccion('animacion', 'Control')}
GRAVEDAD
{conocimiento.guia('evaluacion')}
Solo fallas que se ven en las fotos o en las medidas. En "arreglo" di qué cambiar, en concreto. "parte": "dibujo" si el problema está DENTRO de una pieza de "piezas" (di cuál en "pieza"), o "direccion" si es la ubicación, el tamaño, la cámara, el lugar, quién aparece o qué hace.
"tipo", uno de estos: {json.dumps(TIPOS, ensure_ascii=False)}.
Devuelve JSON {{"nota": 0 a 10, "fallas": [{{"escena": "E3", "gravedad": "critica, importante o gusto", "tipo": "cortado", "parte": "dibujo o direccion", "pieza": null, "que": "", "arreglo": ""}}]}}
Nota: 9 = cada escena muestra con claridad y belleza lo que dice; 7 = se entiende todo, con planos flojos; 5 = varias escenas no muestran lo que dicen; 3 = confunde o se ve roto.''', CRITICO, carpeta, ver=True, modelo='sonnet')
    for s, _ in H: s.unlink(missing_ok=True)
    x = guionista.leer_json(t); ids = {e['id'] for e in E}
    L = [y for y in x.get('fallas') or [] if isinstance(y, dict) and y.get('escena') in ids and y.get('gravedad') in ('critica', 'importante', 'gusto')]
    R = {e['id']: f['actos'][e['acto']] for e in f['escenas']}
    for y in L: y['tipo'] = y.get('tipo') if y.get('tipo') in TIPOS else 'otro'
    for y in L:   # dentro de una toma todo es del dibujo; dentro de un grafico, del motor (no se arregla con IA)
        a = R[y['escena']]
        if a.get('recurso') == 'toma' and a.get('toma') in P: y['parte'], y['pieza'] = ('dibujo', a['toma']) if y.get('pieza') not in P else ('dibujo', y['pieza'])
        elif a.get('recurso') == 'grafico': y['parte'] = 'motor'
        elif y.get('parte') == 'dibujo' and y.get('pieza') not in P: y['parte'] = 'direccion'
    return float(x.get('nota') or 0), L


# ---------- 3. Arreglar por partes ----------
def _dirigir(f, carpeta, actos, fallas, fuentes):
    """Rehace solo los actos con problemas de direccion. La voz y lo demas no cambian."""
    C = json.loads(json.dumps(f['cuento']))
    t = medida.preguntar(f'''{direccion.MOTOR}

{direccion.criterio()}

GUION COMPLETO, como referencia: {json.dumps({k: C.get(k) for k in ('actores', 'propios', 'fondos', 'tomas')}, ensure_ascii=False)}
ACTOS QUE HAY QUE CORREGIR: {json.dumps({str(i): C['actos'][i] for i in actos}, ensure_ascii=False)}
QUÉ SE VE MAL (lo dijo un crítico mirando fotos): {json.dumps([{k: y[k] for k in ('escena', 'que', 'arreglo')} for y in fallas], ensure_ascii=False)}
Las escenas se numeran E1, E2... en todo el video, en orden.
Corrige solo eso. No cambies "voz", "fuentes", "ejemplo", "recurso" ni "hechos", ni agregues dibujos nuevos. Devuelve JSON {{"actos": {{"número": acto completo corregido}}}}.''', direccion.AUTOR, carpeta, modelo='sonnet')
    n = guionista.leer_json(t).get('actos') or {}
    for k, v in n.items():
        if str(k).isdigit() and int(k) in actos and isinstance(v, dict): C['actos'][int(k)] = {**v, **{q: C['actos'][int(k)][q] for q in ('recurso', 'hechos', 'toma', 'grafico') if q in C['actos'][int(k)]}}
    direccion.arreglar(C)
    if [e['voz'] for e in direccion.escenas(C)] != [e['voz'] for e in direccion.escenas(f['cuento'])]: raise ValueError('cambió la voz')
    mal = [m for m in direccion.revisar(C, fuentes, None, True) if 'palabras' not in m]
    if mal: raise ValueError('; '.join(mal[:3]))
    r = cuento.ficha(C, {'frases': f['escenas']})
    for e, v in zip(r['escenas'], f['escenas']): e.update({k: v[k] for k in ('ini', 'fin', 'palabras', 'fuente') if k in v})
    f.update({k: r[k] for k in ('actos', 'escenas', 'cuento')}); sonido.relojes(f)


def _copia(f, carpeta): return json.loads(json.dumps({k: f[k] for k in ('actos', 'escenas', 'cuento')})), {p.name: p.read_text('utf-8') for p in carpeta.glob('propio_*.js')}
def _volver(f, carpeta, c):
    f.update(c[0])
    for n, t in c[1].items(): (carpeta / n).write_text(t, encoding='utf-8')


def arreglar(f, carpeta, fallas, fuentes, F):
    """Cada falla a quien la arregla. Devuelve los ids de las escenas tocadas."""
    por_id = {e['id']: e for e in f['escenas']}; tocadas = set(); dib = {}
    for y in fallas:
        if y['parte'] == 'motor': memoria.problema('imagen', 'motor', 'gráfico: ' + y['que'][:70], y['que'], y['arreglo']); continue   # lo corrige una persona en graficos.js
        (dib.setdefault(y['pieza'], []) if y['parte'] == 'dibujo' else dib.setdefault(None, [])).append(y)
    P = cuento.piezas(f)
    for pieza, L in dib.items():
        if pieza is None: continue
        H = _hojas([x for x in F if x['id'] in {y['escena'] for y in L}], carpeta, 'pieza')[0][0]
        if cuento._dibujar(f, carpeta, *P[pieza], corrige='\n'.join(f"- {y['escena']}: {y['que']}. Arreglo: {y['arreglo']}" for y in L), foto=H.name):
            tocadas |= {e['id'] for e in f['escenas'] if pieza in piezas_de(f, f['actos'][e['acto']])}
        H.unlink(missing_ok=True)
    if dib.get(None):
        actos = sorted({por_id[y['escena']]['acto'] for y in dib[None]})
        try: _dirigir(f, carpeta, actos, dib[None], fuentes); tocadas |= {e['id'] for e in f['escenas'] if e['acto'] in actos}
        except Exception as x: print(f'  la corrección de dirección no sirvió ({type(x).__name__}: {str(x)[:160]})'); memoria.problema('imagen', 'visual', 'corrección de dirección rechazada', x)
    return tocadas


def _cuenta(L, ids=None): return sum(1 for y in L if y['gravedad'] in GRAVE and (ids is None or y['escena'] in ids)), sum(1 for y in L if y['gravedad'] == 'critica' and (ids is None or y['escena'] in ids))


def revisar(f, carpeta, fuentes):
    """Mira, corrige lo grave y vuelve a mirar lo tocado. Deja el resultado en f['evaluacion']."""
    ids = [e['id'] for e in f['escenas']]
    try:
        cuento.guardar(f, carpeta); F, av = _fotos(f, carpeta, ids); med = medir(f, F); nota, L = criticar(f, carpeta, F, med, av)
    except Exception as x:
        print(f'  crítico no disponible ({type(x).__name__}: {str(x)[:150]})'); f['evaluacion'] = dict(nota=None, fallas=[], medidas={}, vueltas=0); return f
    print(f'  crítico: {nota} de 10 | ' + ' / '.join(f"{y['escena']} {y['gravedad']}: {y['que']}" for y in L if y['gravedad'] in GRAVE)[:600])
    for k, v in med.items(): print(f'  medido en {k}: {"; ".join(v)}')
    hist = [dict(nota=nota, fallas=len(L))]; v = 0
    for v in range(1, VUELTAS + 1):
        G = [y for y in L if (y['gravedad'] in GRAVE if v == 1 else y['gravedad'] == 'critica')][:8]   # la segunda vuelta solo para lo critico: cada vuelta vuelve a dibujar
        if not G: break
        antes = _copia(f, carpeta); t = arreglar(f, carpeta, G, fuentes, F)
        if not t: break
        cuento.guardar(f, carpeta)
        try: F2, av2 = _fotos(f, carpeta, t); med2 = medir(f, F2); n2, L2 = criticar(f, carpeta, F2, med2, av2, f'vuelta{v}')
        except Exception as x: print(f'  no se pudo volver a mirar ({type(x).__name__}); se deja lo anterior'); _volver(f, carpeta, antes); break
        if _cuenta(L2) > _cuenta(L, t):   # quedo peor: se vuelve atras
            print(f'  vuelta {v}: quedó peor, se deja lo anterior'); _volver(f, carpeta, antes); cuento.guardar(f, carpeta)
            for y in G: memoria.problema('imagen', 'visual', y.get('tipo', 'otro'), y['que'], y['arreglo'], 'mal')
            break
        for y in G: memoria.problema('imagen', 'visual', y.get('tipo', 'otro'), y['que'], y['arreglo'], 'mal' if any(z['escena'] == y['escena'] and z['gravedad'] in GRAVE for z in L2) else 'bien')
        L = [y for y in L if y['escena'] not in t] + L2; med = {**{k: x for k, x in med.items() if k not in t}, **med2}; F = [x for x in F if x['id'] not in t] + F2; hist.append(dict(nota=n2, fallas=len(L2), escenas=sorted(t)))
        print(f'  vuelta {v}: corregidas {sorted(t)} | ahora: ' + (' / '.join(f"{y['escena']} {y['gravedad']}: {y['que']}" for y in L2 if y['gravedad'] in GRAVE) or 'sin fallas graves')[:500])
    shutil.rmtree(carpeta / '_mirar', ignore_errors=True)
    f['evaluacion'] = dict(nota=nota, vueltas=v, historia=hist, fallas=[y for y in L if y['gravedad'] in GRAVE], gustos=[y for y in L if y['gravedad'] == 'gusto'], medidas=med)
    for k, v2 in med.items():
        for m in v2: memoria.problema('imagen', 'medido', (re.match(r'\[(\w+)\]', m) or [None, 'otro'])[1], f'{k}: {m}', '', 'sin resolver al entregar')
    for y in f['evaluacion']['fallas']: memoria.problema('imagen', 'visual', y.get('tipo', 'otro'), y['que'], y['arreglo'], 'sin resolver al entregar')
    for y in f['evaluacion']['fallas']:
        if y['gravedad'] == 'critica': f.setdefault('dudas', []).append(f"Imagen, {y['escena']}: {y['que']}")
    f['repasado'] = True; cuento.guardar(f, carpeta); f['evaluacion']['huella'] = huella(f, carpeta); cuento.guardar(f, carpeta); return f


# ---------- 4. El archivo final ----------
def final(mp4):
    """Pantalla negra o congelada, tamaño y cuadros por segundo del archivo que se entrega."""
    mal = []; r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', str(mp4)], capture_output=True, text=True).stdout.strip().split(',')
    if r[:2] != ['1080', '1920']: mal.append(f'el video mide {"x".join(r[:2])}; debe ser 1080x1920')
    if len(r) > 2 and r[2] not in ('30/1', '30'): mal.append(f'el video va a {r[2]} cuadros por segundo')
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(mp4), '-vf', 'blackdetect=d=0.5:pix_th=0.06,freezedetect=n=0.002:d=2.5', '-an', '-f', 'null', '-'], capture_output=True, text=True, errors='ignore').stderr
    for a, b in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', t): mal.append(f'pantalla negra del segundo {float(a):.1f} al {float(b):.1f}')
    for a in re.findall(r'freeze_start: ([\d.]+)', t): mal.append(f'la imagen se congela desde el segundo {float(a):.1f}')
    return mal
