"""Compara la direccion visual de dos versiones de la app con los MISMOS guiones (pruebas/casos.json).
Solo cambia como se pone en imagenes: no hay investigacion, voz ni musica; los tiempos salen de contar palabras.
  python pruebas/comparar.py nuevo [caso ...]                  usa animaciones/ (la version actual)
  python pruebas/comparar.py antes <carpeta de animaciones vieja> [caso ...]   la version anterior, sacada de git
Deja en 'Para revisar/comparacion' una hoja por caso y version, y en pruebas/resultados/ los datos."""
import json, pathlib, shutil, subprocess, sys, time

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CASOS = {c['id']: c for c in json.loads((RAIZ / 'pruebas' / 'casos.json').read_text('utf-8'))['casos']}
SALIDA = RAIZ / 'Para revisar' / 'comparacion'; DATOS = RAIZ / 'pruebas' / 'resultados'


def preparar(version, args):
    app = RAIZ / 'animaciones' if version == 'nuevo' else pathlib.Path(args.pop(0)).resolve()
    sys.path.insert(0, str(app)); import cerebro, voz
    cerebro.MPT = voz.MPT = RAIZ / 'MoneyPrinterTurbo'   # la copia vieja no trae el motor de voz
    return app, args or list(CASOS)


def tiempos(f, ritmo=2.6):
    """Sin voz grabada: cada palabra dura lo que dura en nuestra voz, y una pausa corta entre frases."""
    t = .3
    for e in f['escenas']:
        W = e['voz'].split(); e['ini'] = round(t, 3); e['palabras'] = []
        for w in W: e['palabras'].append([round(t, 3), round(t + .9 / ritmo, 3), w]); t += 1 / ritmo
        e['fin'] = round(t + .25, 3); t += .45
    return t + .4


def caso(version, app, c):
    import cuento, medida, sonido, render
    try: import memoria
    except ImportError: memoria = None
    d = app / 'trabajos' / f'_cmp_{version}_{c["id"]}'; d.mkdir(parents=True, exist_ok=True); t0 = time.time()
    if memoria: memoria.abrir(d)
    fu = [dict(id='F1', tipo='estudio', medio='Prueba', titulo=c['idea'], fecha='', url='', texto=c['fuente'])]
    rel = dict(titulo=c['idea'].capitalize(), descripcion=c['idea'], frases=[dict(voz=v, fuentes=['F1'], **({'ejemplo': True} if c.get('ejemplo') else {})) for v in c['frases']], examen=dict(aprobado=True, editor=None, oyente=None, pendientes=[]))
    a = dict(idea=c['idea'], pregunta=c['pregunta'], activos=['curiosidad'], postura=None, complejo=False, relato=rel)
    g = d / 'guion.json'
    if g.exists(): f = json.loads(g.read_text('utf-8'))
    else:
        cu = cuento.escribir(c['idea'], a, fu, d); f = cuento.ficha(cu, rel) if version == 'nuevo' else cuento.ficha(cu)
        f.update(semilla=7, fuentes=fu, idea=c['idea']); dur = tiempos(f); sonido.relojes(f); f['dur'] = dur
        cuento.objetos(f, d); cuento.guardar(f, d)
        if version == 'nuevo': import evaluacion; f = evaluacion.revisar(f, d, fu)
        else: f = cuento.repasar(f, d, fu)
        sonido.relojes(f); cuento.guardar(f, d); g.write_text(json.dumps(f, ensure_ascii=False, indent=1), encoding='utf-8')
    E = f['escenas']; T = [e['ini'] + (e['fin'] - e['ini']) * q for e in E for q in (.35, .9)]
    tmp = d / '_hoja'; shutil.rmtree(tmp, ignore_errors=True); av = render.fotos(d, T, tmp); SALIDA.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(tmp / 'n%03d.jpg'), '-vf', 'scale=270:-1,tile=8x2:padding=6:color=white', '-frames:v', '1', str(SALIDA / f'{c["id"]}-{version}.jpg')], check=True); shutil.rmtree(tmp)
    if version == 'nuevo' and not (d / 'video_mudo.mp4').exists(): shutil.copy(render.video(d, f['dur']), d / 'video_mudo.mp4')
    r = dict(caso=c['id'], version=version, segundos=round(time.time() - t0), avisos=av, recursos=[x.get('recurso', 'teatro') for x in f['actos']],
             personas_en_escenas=round(sum(1 for e in E if any(f['actos'][e['acto']].get(k) for k in ('elenco',)) or any(s.get('elenco') for s in f['actos'][e['acto']].get('lados') or [])) / len(E), 2),
             cerca=round(sum(1 for e in E if (e.get('camara') or {}).get('zoom', 1) >= 1.4) / len(E), 2), mueve=sorted({(e.get('camara') or {}).get('mueve', 'quieta') for e in E}),
             pasos=[x.get('entra', 'fundido') for x in f['actos'][1:]], dibujos=len(f.get('propios') or []), evaluacion={k: (f.get('evaluacion') or {}).get(k) for k in ('nota', 'vueltas', 'fallas')})
    if memoria and memoria.ACTUAL: r['consumo'] = memoria.ACTUAL.consumo()
    DATOS.mkdir(exist_ok=True); (DATOS / f'{c["id"]}-{version}.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8'); print(json.dumps({k: r[k] for k in ('caso', 'recursos', 'personas_en_escenas', 'cerca', 'evaluacion')}, ensure_ascii=False)[:400])


if __name__ == '__main__':
    v, *q = sys.argv[1:]; app, L = preparar(v, q)
    for n in L:
        print(f'===== {n} ({v})', flush=True)
        try: caso(v, app, CASOS[n])
        except Exception as x: print(f'  falló: {type(x).__name__}: {str(x)[:300]}'); (DATOS / f'{n}-{v}.error').write_text(repr(x), encoding='utf-8') if DATOS.exists() else None
