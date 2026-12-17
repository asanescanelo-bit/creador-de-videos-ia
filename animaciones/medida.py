"""ESCENAS A MEDIDA: Claude dibuja en codigo una escena unica, mira fotos de su propio dibujo y la corrige.
Si algo falla, se usa una plantilla comun y el video sale igual."""
import concurrent.futures as cf
import threading
import json, os, re, shutil, subprocess
import memoria, render

UNO = threading.Lock()   # un solo navegador a la vez: cuida la memoria
GUIA = r'''Eres un director de animación de primer nivel: ilustración plana editorial, formas claras, humor visual y movimiento con peso. Escribes UNA escena para un video vertical de 1080x1920.

Entregas SOLO código JavaScript: una función flecha `(s, e, k) => { ... }`. Sin explicación ni markdown.

LIENZO: s es un <section> de 1080x1920 ya pintado con k.c.f. Lo importante va entre x 60-1020 e y 170-1350. La franja y 1390-1540 es de los subtítulos: ahí solo puede haber fondo. Debajo de 1540 solo decorado.
TIEMPO: la escena empieza en k.t y dura k.D segundos. Todo depende de anim(); nada de temporizadores, Date, Math.random, CSS animations, red, ni acceso a nada fuera de s. Para azar usa R() (0-1).
COLORES: k.c.f fondo, k.c.t texto, k.c.a acento, k.c.b suave. Puedes sumar colores propios de los objetos (piel neutra, madera, agua) que combinen. Siempre buen contraste con el fondo.

HERRAMIENTAS
- svg(s, `...contenido svg...`) crea un svg de 1080x1920 en coordenadas de pantalla y devuelve el elemento. Usa .querySelector('.clase') para animar partes. Dentro del svg las transformaciones giran y escalan desde el centro de cada pieza (transform-box:fill-box); para otro punto: el.style.transformOrigin = '50% 100%' o '0% 50%'.
- Nunca animes un elemento que ya tenga atributo transform: anim lo reemplaza. Envuélvelo en <g> y anima el <g>.
- anim(elemento, inicio, duracion, {prop:[desde,hasta]}, curva). Props: x, y (px), s, sx, sy, r (grados), o (opacidad), draw (0-1, dibuja un trazo: el path debe llevar pathLength="1"), num (contador de texto). Curvas: 'lin','out','inn','io','back','golpe' (rebote). Se pueden encadenar varias en el mismo elemento; antes de empezar, el elemento muestra el valor "desde" de la primera.
- caja(s, x, y, ancho, alto, 'tit'|'sec'|'txt', texto, tamañoMax, color) texto que se ajusta solo. emoji(s, x, y, tamaño, '🥔'); también sirve para banderas reales de países: '🇵🇪' (nunca dibujes una bandera a mano). disco(s, x, y, radio, color).
- Entradas listas: cae(el,t), salta(el,t), surge(el,t), estampa(el,t), crece(el,t), flota(el,t,duracion).
- k.cue(palabra, i, n): segundo en que se dice esa palabra.

CALIDAD
- Dibuja los objetos de verdad con varias piezas (volumen con 2-3 tonos planos, detalles, sombra simple en el suelo). Nada de rectángulos sueltos ni íconos genéricos. El objeto principal ocupa al menos media pantalla.
- Hay una acción que cuenta la idea: algo cambia entre el inicio y el final. Con anticipación, rebote, retraso entre piezas y movimiento secundario (humo, hojas, polvo, brillo). Siempre hay algo moviéndose, hasta el último instante.
- Compón en capas: fondo, medio, frente. Máximo un texto corto en pantalla, que no tape el dibujo.
- Sin rostros de personas reales, sin logos, sin texto inventado ni cifras que no te den.
- Menos de 130 líneas.'''
PROHIBIDO = re.compile(r'\b(fetch|XMLHttpRequest|WebSocket|EventSource|import|require|eval|Function|setTimeout|setInterval|requestAnimationFrame|localStorage|sessionStorage|indexedDB|globalThis|navigator|Worker)\b|\b(window|document\.cookie|location|parent|self)\s*[.\[]|\.(parentNode|parentElement|ownerDocument|constructor|defaultView)\b|Math\.random|new Date|Date\.now|https?://(?!www\.w3\.org)|<\s*(script|iframe|image|foreignObject|link|animate)\b|\son\w+\s*=\s*["\']')


def preguntar(pedido, instrucciones, carpeta, ver=False, web=False, modelo='opus'):
    """Una pregunta a Claude (usa la sesión de Claude ya iniciada en esta PC). Sin herramientas, salvo mirar imágenes o buscar en internet."""
    exe = shutil.which('claude')
    if not exe: raise RuntimeError('Claude no está instalado en esta PC')
    guia = carpeta / f'_guia_{abs(hash((instrucciones, pedido)))}.txt'; guia.write_text(instrucciones, encoding='utf-8')   # por archivo: cmd.exe corta los saltos de linea
    env = {k: v for k, v in os.environ.items() if k != 'CLAUDECODE'}
    r = subprocess.run([exe, '-p', '--model', modelo, '--system-prompt-file', str(guia), '--tools', 'WebSearch' if web else 'Read' if ver else '', *(['--allowedTools', 'WebSearch'] if web else []), '--strict-mcp-config', '--setting-sources', '',
                        '--no-session-persistence', '--output-format', 'json'], input=pedido, capture_output=True, text=True, encoding='utf-8', cwd=carpeta, env=env, timeout=600)
    guia.unlink(missing_ok=True)
    try: d = json.loads(r.stdout)
    except ValueError: raise RuntimeError('Claude no respondió: ' + (r.stdout[:200] + ' | ' + r.stderr[:300])) from None
    u = d.get('usage') or {}; memoria.llamada(modelo=modelo, entrada=sum(int(u.get(k) or 0) for k in ('input_tokens', 'cache_creation_input_tokens', 'cache_read_input_tokens')), salida=int(u.get('output_tokens') or 0), usd=float(d.get('total_cost_usd') or 0), seg=round((d.get('duration_ms') or 0) / 1000, 1), bien=not d.get('is_error'))
    if d.get('is_error'): raise RuntimeError('Claude: ' + str(d.get('result'))[:300])
    return d['result']


def claude(pedido, carpeta, ver=False):
    c = preguntar(pedido, GUIA, carpeta, ver); m = re.search(r'```(?:javascript|js)?\s*(.*?)```', c, re.S); c = (m.group(1) if m else c).strip().rstrip(';')
    i = c.find('(s, e, k)'); c = c[i:] if i >= 0 else c
    if not c.startswith('(s, e, k)'): raise ValueError('Claude no entregó una escena')
    mal = PROHIBIDO.search(c)
    if mal: raise ValueError('La escena usa algo no permitido: ' + mal.group(0))
    return c


def guardar(f, carpeta):
    """ficha.js = datos. Cada escena a medida va en su propio archivo: si una falla, no arrastra a las demas."""
    E = [dict(e) for e in f['escenas']]
    for i, e in enumerate(E):
        if e['plantilla'] != 'medida': continue
        e['antetitulo'] = ''; e['plantilla'] = f'medida_{i}' if (carpeta / f'medida_{i}.js').exists() else 'dato'
    (carpeta / 'ficha.js').write_text('const FICHA = ' + json.dumps({**{k: f[k] for k in ('semilla', 'paleta', 'letras')}, 'escenas': E}, ensure_ascii=False, indent=1) + ';\n', encoding='utf-8')


def _leer(p): return p.read_text('utf-8').split(' = ', 1)[1].rstrip().rstrip(';')
def _escribir(p, codigo): p.write_text(f"P['{p.stem}'] = {codigo};\n", encoding='utf-8')


def _tira(f, carpeta, i, n=6):
    """Fotos de la escena en una sola imagen, para que Claude las mire"""
    e = f['escenas'][i]; d = e['fin'] - e['ini']; tmp = carpeta / f'_ver{i}'
    avisos = render.fotos(carpeta, [e['ini'] + .45 + (d - .5) * j / (n - 1) for j in range(n)], tmp)
    mal = [x for x in avisos if x.startswith(f'medida_{i}:')]
    if mal: shutil.rmtree(tmp); raise SyntaxError(mal[0])
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(tmp / 'n%03d.jpg'), '-vf', f'scale=360:-1,tile={n}x1:padding=8', '-frames:v', '1', str(carpeta / f'_ver{i}.jpg')], check=True)
    shutil.rmtree(tmp); return carpeta / f'_ver{i}.jpg'


def dibujar(f, carpeta, idea):
    I = [i for i, e in enumerate(f['escenas']) if e['plantilla'] == 'medida' and not (carpeta / f'medida_{i}.js').exists()]
    relato = ' / '.join(e['voz'] for e in f['escenas'])
    def base(i):
        e = f['escenas'][i]; d = round(e['fin'] - e['ini'], 2)
        return f'''Relato completo del video: {relato}
ESCENA QUE DEBES DIBUJAR. Se oye: "{e['voz']}" (dura {d} s; segundos relativos de cada palabra: {', '.join(f"{p[2]} {p[0] - e['ini']:.1f}" for p in e['palabras'])})
Dirección: {e['descripcion']}
Texto corto disponible ({'obligatorio, grande: es el gancho' if not i else 'opcional'}): "{e['titulo']}"''' + ('\nES LA PRIMERA ESCENA DEL VIDEO: en el primer cuadro (segundo 0) el objeto principal y el título ya deben estar a la vista, en plena acción; nada de empezar vacío.' if not i else '')
    def primera(i):
        try: _escribir(carpeta / f'medida_{i}.js', claude(base(i), carpeta)); return None
        except Exception as x: return f'{type(x).__name__}: {x}'
    with cf.ThreadPoolExecutor(3) as ex:
        for i, err in zip(I, ex.map(primera, I)): print(f'  escena a medida {i + 1}: ' + (err or 'dibujada'))
    def revisar(i):
        """Claude mira su dibujo y lo corrige; si el codigo falla, recibe el error exacto"""
        p = carpeta / f'medida_{i}.js'; buena = None
        if not p.exists(): return
        for vuelta in range(4):
            try:
                with UNO: guardar(f, carpeta); foto = _tira(f, carpeta, i)
                buena, falla = _leer(p), None
            except Exception as x: falla = str(x)[:600]
            if vuelta == 3 or (vuelta == 2 and not falla): break   # ya se miro y corrigio dos veces
            ped = base(i) + '\n\nTU CÓDIGO ACTUAL:\n' + _leer(p) + '\n\n'
            ped += f'Ese código da este error, corrígelo:\n{falla}' if falla else f'Mira con Read la imagen {foto.name}: son 6 momentos de tu escena en orden. Sé exigente: objeto principal descentrado o cortado por el borde sin motivo, cosas que deberían estar una encima de otra y no lo están, círculos o manchas sueltas sin sentido, piezas mal unidas o fuera de lugar, objetos irreconocibles, zonas vacías, texto tapado o ilegible, falta de acción, algo importante en la franja de subtítulos. Corrige lo que esté mal y sube el nivel.'
            try: _escribir(p, claude(ped + '\nDevuelve la función completa.', carpeta, ver=not falla))
            except Exception as x: print(f'  escena {i + 1}: {type(x).__name__}: {str(x)[:200]}'); break
        if falla:
            p.replace(p.with_suffix('.descartada'))
            if buena: _escribir(p, buena)
        print(f'  escena a medida {i + 1}: ' + ('lista' if buena else 'se usa una plantilla: ' + str(falla)[:200]))
    with cf.ThreadPoolExecutor(3) as ex: list(ex.map(revisar, I))
    guardar(f, carpeta)
