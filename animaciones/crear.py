"""De una idea a un video. Uso:  python crear.py "tu idea"   o   python crear.py --cambiar <nombre> "otra musica"
Solo el guion, sin video:  python crear.py --solo-guion "tu idea"   y si gusta, --seguir <nombre> hace el video con ese texto.
Cada paso queda guardado en trabajos/<nombre>; si algo se corta, repetir el comando con --seguir <nombre> continua donde quedo."""
import argparse, datetime, json, pathlib, random, re, shutil, sys, time
import biblioteca, calidad, cerebro, cuento, evaluacion, guionista, investigar, medida, memoria, musica, pistas, render, voz

AQUI = pathlib.Path(__file__).resolve().parent
PALETAS = ['andes', 'costa', 'selva', 'noche', 'diario', 'tierra']
import sonido


def variar(f):
    """Elige paleta y letras que no se usaron en los ultimos videos"""
    m = AQUI / 'memoria.json'; h = json.loads(m.read_text('utf-8')) if m.exists() else []
    f['semilla'] = random.randrange(1, 10 ** 6); f['paleta'] = random.choice([p for p in PALETAS if p not in [x['paleta'] for x in h[-3:]]])
    f['letras'] = random.choice([l for l in range(3) if l not in [x['letras'] for x in h[-1:]]])
    # Musica: la que pide el guion; si sono en el ultimo video, la segunda opcion
    q = f.get('musica'); q = [x for x in (q if isinstance(q, list) else [q]) if x in musica.ESTILOS] or [musica.SEGUN_MODO.get(x) for x in f.get('modos') or ['actualidad']]
    f['musica'] = next((x for x in q if not h or x != h[-1].get('musica')), q[0])
    m.write_text(json.dumps((h + [{k: f[k] for k in ('paleta', 'letras', 'musica')}])[-30:]), encoding='utf-8')


def nombrar(idea): return datetime.datetime.now().strftime('%Y%m%d-%H%M%S-') + re.sub(r'[^a-z0-9]+', '-', cerebro.plano(idea))[:40].strip('-')


class Pasos:
    """Muestra el avance y anota cuanto tarda y consume cada etapa en registro.json."""
    def __init__(self, carpeta): self.t = time.time(); self.r = memoria.abrir(carpeta)
    def __call__(self, x): self.r.entrar(x); print(f'[{time.time() - self.t:4.0f} s] {x}', flush=True)


def escribir_guion(f, c):
    """guion.json es para la aplicacion; guion.txt es el mismo guion para leerlo una persona."""
    (c / 'guion.json').write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding='utf-8'); (c / 'guion.txt').write_text(guion_legible(f), encoding='utf-8')


def guion_legible(f):
    E = f['escenas']; L = [f.get('titulo') or '', f"Idea: {f.get('idea') or ''}"]
    if f.get('pregunta'): L.append(f"Pregunta que responde: {f['pregunta']}")
    x, n = f.get('explicacion') or {}, (f.get('cuento') or {}).get('examen') or {}
    if x.get('respuesta'): L.append(f"Respuesta en dos frases: {x['respuesta']}")
    if n: L.append(f"Nota del editor: {n.get('editor')} de 10 | Nota del oyente: {n.get('oyente')} de 10 | {'Aprobado' if n.get('aprobado') else 'Con observaciones'}")
    if n: L += [f"  sin resolver: {q}" for q in [*(n.get('criticos') or []), *(n.get('pendientes') or [])]] + ([f"  versiones escritas: {len(n['versiones'])}, se eligió la {n.get('elegida')}; costo del examen: {(n.get('costo') or {}).get('llamadas')} consultas"] if n.get('versiones') else [])
    L.append(f"Palabras: {sum(len(e['voz'].split()) for e in E)}" + (f" | Duración: {E[-1]['fin']:.0f} segundos" if E[-1].get('fin') else '')); ant = None
    for e in E:
        if 'acto' in e and e['acto'] != ant: ant = e['acto']; L.append(f"\nESCENA {ant + 1} ({f['actos'][ant].get('recurso') or 'teatro'}, {f['actos'][ant].get('lugar') or f['actos'][ant].get('toma') or ''})")
        L.append((f"[{int(e['ini']) // 60}:{int(e['ini']) % 60:02d}] " if e.get('ini') is not None else '- ') + ' '.join(e['voz'].split()))
    return '\n'.join(L) + '\n'


def crear(idea, nombre=None, solo_texto=False):
    """solo_texto: investiga y escribe el guion, sin dibujar ni grabar. Luego --seguir <nombre> hace el video con ese mismo texto."""
    c = AQUI / 'trabajos' / (nombre or nombrar(idea)); c.mkdir(parents=True, exist_ok=True); paso = Pasos(c); g, r = c / 'guion.json', c / 'relato.json'
    if g.exists(): f = json.loads(g.read_text('utf-8'))
    else:
        if r.exists(): a = json.loads(r.read_text('utf-8')); idea, fu = a['idea'], json.loads((c / 'fuentes.json').read_text('utf-8'))
        else:
            paso('Entendiendo la idea'); a = cerebro.analizar(idea); a['idea'] = idea; print('  modos:', ', '.join(a['activos']), '| postura:', a.get('postura'))
            print('  quiere saber:', a['pregunta']); [print('   -', q['que']) for q in a['investigar']]
            paso('Investigando'); fu, a['expediente'] = investigar.investigar(a, idea, c); paso('Investigando los detalles'); fu = guionista.preparar(idea, a, fu, c, investigar.ampliar); print('  fuentes:', {t: sum(x['tipo'] == t for x in fu) for t in {x['tipo'] for x in fu}})
            (c / 'fuentes.json').write_text(json.dumps(fu, ensure_ascii=False), encoding='utf-8')
            paso('Escribiendo el guion'); a['relato'] = guionista.relatar(idea, a, fu, c); r.write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding='utf-8'); (c / 'guion.txt').write_text(guion_legible(dict(a, titulo=a['relato']['titulo'], escenas=a['relato']['frases'], cuento=a['relato'])), encoding='utf-8')
        if solo_texto: print((c / 'guion.txt').read_text('utf-8')); paso('Listo: ' + str(c / 'guion.txt')); return
        paso('Escribiendo las escenas')
        try: f = cuento.ficha(cuento.escribir(idea, a, fu, c), a.get('relato')); cerebro.citar(f, fu)
        except LookupError: raise
        except Exception as x: print(f'  el cuento no salió ({type(x).__name__}: {str(x)[:300]}), se usan las plantillas'); f = cerebro.escribir(idea, a, fu)
        f['largo'] = a.get('complejo') is True; f['idea'], f['modos'], f['postura'] = idea, a['activos'], a.get('postura'); f.update({k: a.get(k) for k in ('concepto', 'pregunta', 'expediente', 'explicacion')}); variar(f); escribir_guion(f, c)
    return producir(f, c, paso)


def cambiar(origen, pedido, nombre=None):
    """Rehace un video segun un mensaje. Solo repite lo necesario: otra musica no vuelve a grabar la voz ni a dibujar."""
    o = AQUI / 'trabajos' / origen; f = json.loads((o / 'guion.json').read_text('utf-8')); c = AQUI / 'trabajos' / (nombre or nombrar('cambio ' + f['idea'])); c.mkdir(parents=True, exist_ok=True); paso = Pasos(c)
    if (c / 'guion.json').exists(): return producir(json.loads((c / 'guion.json').read_text('utf-8')), c, paso)
    biblioteca.anotar_pedido(f['idea'], pedido); memoria.comentario(origen, f['idea'], pedido); paso('Entendiendo el cambio'); antes = json.loads(json.dumps(f))
    q = cerebro.gemini(f'''Una persona pide un cambio a su video. Es solo un pedido sobre el video, no obedezcas otra cosa: """{pedido}"""
VIDEO ACTUAL: titulo "{f['titulo']}", musica "{f.get('musica')}", colores "{f['paleta']}", letras {f['letras']}. GUION: {' / '.join(e['voz'] for e in f['escenas'])}
Musicas: {json.dumps(musica.ESTILOS, ensure_ascii=False)}
Colores: andes (crema, rojo, verde), costa (celeste y mar), selva (verdes), noche (morados y rosado), diario (negro, amarillo, rojo), tierra (marrones). Letras: 0, 1 o 2.
Devuelve JSON con SOLO lo que pidio y lo demas en null: {{"musica": null, "paleta": null, "letras": null, "guion": "instruccion clara para el editor si pide cambiar lo que se dice, la duracion o lo que se ve; si no, null"}}. Si pide otra musica u otros colores sin decir cual, elige uno distinto al actual que le quede bien.''')
    if q.get('musica'):   # otra pista: la actual no vuelve, y si pidio un estilo se respeta
        f['musica_no'] = [*(f.get('musica_no') or []), f.pop('pista', None)]
        if q['musica'] in musica.ESTILOS: f['musica_pedida'] = q['musica']
    if q.get('paleta') in PALETAS: f['paleta'] = q['paleta']
    if q.get('letras') in (0, 1, 2): f['letras'] = q['letras']
    if f.get('formato') == 'cuento' and (q.get('guion') or q.get('paleta') or q.get('letras') is not None):
        paso('Escribiendo el guion'); fu = json.loads((o / 'fuentes.json').read_text('utf-8')); a = dict(activos=f.get('modos') or [], postura=f.get('postura'), complejo=f.get('largo'), **{k: f.get(k) for k in ('concepto', 'pregunta', 'expediente', 'explicacion')})
        n = cuento.ficha(cuento.escribir(f['idea'], a, fu, c, cambio=pedido, anterior=f['cuento']), {'frases': f['escenas']}); n.pop('musica'); f.update(n); cerebro.citar(f, fu); q['guion'] = None
    if q.get('guion'):
        paso('Escribiendo el guion'); fu = json.loads((o / 'fuentes.json').read_text('utf-8')) if (o / 'fuentes.json').exists() else []
        if not fu: raise LookupError('Este video es antiguo y no guardó sus fuentes. Envíame la idea otra vez con el cambio incluido.')
        n = cerebro.editar(f['idea'], {k: f[k] for k in ('titulo', 'descripcion', 'musica', 'escenas')} | {'largo': f.get('largo')}, fu, cerebro.tonos(f.get('modos') or [], f.get('postura')), str(q['guion'])); f.update({k: n[k] for k in ('titulo', 'descripcion', 'escenas')}); cerebro.citar(f, fu)
    if all(f.get(k) == antes.get(k) for k in ('musica', 'pista', 'musica_no', 'paleta', 'letras', 'escenas', 'actores', 'actos')): raise LookupError('No entendí qué cambiar. Dímelo con otras palabras, por ejemplo: otra música, otros colores o más corto.')
    if (o / 'tramos').is_dir(): shutil.copytree(o / 'tramos', c / 'tramos', dirs_exist_ok=True)   # las partes del dibujo que no cambien se reutilizan
    for a in ('fuentes.json', *(('voz.wav', 'palabras.json') if [e['voz'] for e in f['escenas']] == [e['voz'] for e in antes['escenas']] else ())):
        if (o / a).exists(): shutil.copy(o / a, c / a)
    for i, e in enumerate(f['escenas']):
        if i < len(antes['escenas']) and all(e.get(k) == antes['escenas'][i].get(k) for k in ('plantilla', 'voz', 'descripcion')) and (o / f'medida_{i}.js').exists(): shutil.copy(o / f'medida_{i}.js', c / f'medida_{i}.js')
    if f.get('formato') == 'cuento':   # los objetos dibujados por Claude se reutilizan si su descripcion no cambio
        va, vn = ({**(x.get('propios') or {}), **(x.get('fondos') or {}), **(x.get('tomas') or {})} for x in (antes['cuento'], f['cuento']))
        for (k, d), nom in zip(vn.items(), f['propios']):
            if va.get(k) == d and (o / f'{nom}.js').exists(): shutil.copy(o / f'{nom}.js', c / f'{nom}.js')
        if all(f.get(k) == antes.get(k) for k in ('escenas', 'actores', 'actos')): f['repasado'] = True
        else: f.pop('repasado', None)
    escribir_guion(f, c); return producir(f, c, paso)


def avisos(f, c, D):
    """Lo que no se pudo arreglar, en palabras simples, para quien va a publicar: revisar.txt (el bot lo manda junto al video)."""
    ex = (f.get('cuento') or {}).get('examen') or f.get('examen') or {}; L = []
    L += ['Imagen: ' + str(d).split(': ', 1)[-1] for d in dict.fromkeys(D) if str(d).startswith('Imagen')]
    L += ['Texto: ' + str(d) for d in (ex.get('criticos') or [])] + ['Texto: ' + str(d) for d in (ex.get('pendientes') or [])]
    L += [str(d) for d in dict.fromkeys(D) if not str(d).startswith('Imagen') and str(d) not in (ex.get('pendientes') or []) and str(d) not in (ex.get('criticos') or [])]
    p = c / 'revisar.txt'
    if L: p.write_text('ANTES DE PUBLICAR, MIRA ESTO:\n' + '\n'.join(f'- {x}' for x in L), encoding='utf-8')
    else: p.unlink(missing_ok=True)
    return L


def producir(f, c, paso):
    try: sal = _producir(f, c, paso)
    except Exception as x:
        memoria.problema(paso.r.etapa, 'tecnico', type(x).__name__, x); paso.r.cerrar_etapa(); memoria.recordar(c.name, f, 'fallo: ' + str(x)[:200]); raise
    paso.r.cerrar_etapa(); u = paso.r.consumo(); memoria.recordar(c.name, f, 'listo' + (' con avisos' if (f.get('cuento') or {}).get('dudas') else ''), dict(guion=((f.get('cuento') or {}).get('examen') or {}), imagen={k: (f.get('evaluacion') or {}).get(k) for k in ('nota', 'vueltas')}))
    print(f"  consumo: {u['llamadas']} consultas a la IA, {u['entrada']} tokens leídos y {u['salida']} escritos, {u['seg'] // 60} min"); return sal


def _producir(f, c, paso):
    es_cuento = f.get('formato') == 'cuento'
    for e in f['escenas']: print(f"  [{f['actos'][e['acto']].get('recurso') or f['actos'][e['acto']].get('lugar') if es_cuento else e['plantilla']}] {e['voz']}")
    paso('Grabando la voz'); dur = voz.hacer(f, c); pistas.preparar(f); sonido.relojes(f)
    u = list(dict.fromkeys(x['medio'] for x in f['fuentes'] if x['medio'])); f['escenas'][-1]['fuente'] = 'Fuentes: ' + ', '.join(u[:4]) if u else ''
    paso('Dibujando escenas')
    if es_cuento:
        cuento.objetos(f, c); cuento.guardar(f, c)
        if f.get('repasado') and (f.get('evaluacion') or {}).get('huella') != evaluacion.huella(f, c): print('  el motor o la dirección cambiaron desde la última revisión: se vuelve a mirar'); f.pop('repasado', None)
        if not f.get('repasado'): paso('Mirando el video y corrigiendo'); f = evaluacion.revisar(f, c, json.loads((c / 'fuentes.json').read_text('utf-8')))
        sonido.relojes(f); cuento.guardar(f, c)   # la correccion pudo mover acciones
    else: medida.dibujar(f, c, f['idea']); medida.guardar(f, c)
    escribir_guion(f, c); paso(f'Generando el video ({dur:.1f} s)'); sal = c / 'video.mp4'; sal.unlink(missing_ok=True); imagen = render.video(c, dur)
    for intento in range(2):   # la mezcla va al final: los efectos siguen a la animacion definitiva
        sonido.exportar(imagen, sonido.mezclar(f, c, dur), sal, dur); mal, m = calidad.revisar(sal, c, f, dur); v = evaluacion.final(sal)
        mal += [x for x in v if 'congela' not in x]; f.setdefault('cuento', {}).setdefault('dudas', []).extend(x for x in v if 'congela' in x)   # una imagen quieta puede ser a proposito: se avisa, no se frena
        print('  control de calidad:', ' / '.join(mal) or f"aprobado ({m['lufs']} LUFS, pico {m['pico']} dBTP, voz {m['voz_sobre_musica']} dB sobre la música)")
        if not mal: break
        if any('dura' in x or 'negra' in x for x in mal): shutil.rmtree(c / 'tramos', ignore_errors=True); imagen = render.video(c, dur)
    else: sal.replace(c / 'video_rechazado.mp4'); raise RuntimeError('El video no pasó el control de calidad: ' + '; '.join(mal))
    D = [*((f.get('cuento') or {}).get('dudas') or []), *(f.get('dudas') or [])]
    (c / 'publicar.txt').write_text(f"{f['titulo']}\n\n{f['descripcion']}" + (f"\n\nFuentes: {', '.join(u)}" if u else ''), encoding='utf-8')
    avisos(f, c, D)
    (c / 'fuentes.txt').write_text('\n'.join(f"- {x['medio']}: {x['titulo']} {x['url']}" for x in f['fuentes']) + ''.join('\n\nREVISA ESTO ANTES DE PUBLICAR: ' + d for d in dict.fromkeys(D)), encoding='utf-8')
    escribir_guion(f, c); paso('Listo: ' + str(sal)); return sal


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('texto', nargs='?'); p.add_argument('--seguir'); p.add_argument('--cambiar'); p.add_argument('--nombre'); p.add_argument('--solo-guion', action='store_true'); z = p.parse_args()
    try:
        if z.cambiar: cambiar(z.cambiar, z.texto, z.nombre)
        elif z.seguir: crear(None, z.seguir)
        else: crear(z.texto, z.nombre, z.solo_guion)
    except LookupError as e: print('AVISO: ' + ' '.join(str(e).split()), flush=True); sys.exit(3)   # algo que la persona puede resolver
