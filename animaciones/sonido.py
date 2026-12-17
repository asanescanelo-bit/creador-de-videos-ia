"""SONIDO: mezcla y volumen. Voz, musica, ambiente y efectos van por canales separados y cada uno tiene su nivel.
Los objetivos estan en cerebro/sonido.json: son los mismos para todos los videos, y eso da la identidad sonora."""
import json, pathlib, re, subprocess
import numpy as np
import biblioteca, musica

SR = 48000
META = json.loads((biblioteca.CEREBRO / 'sonido.json').read_text('utf-8'))
db = lambda x: 10 ** (x / 20)


# ---------- Medir (norma EBU R128 / ITU BS.1770, con FFmpeg) ----------
def medir(x):
    """x: ruta de un archivo, o un arreglo (2, N). Devuelve volumen percibido, pico real y rango."""
    if isinstance(x, np.ndarray): en, dato = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-'], np.asarray(x, dtype='<f4').T.tobytes()
    else: en, dato = ['-i', str(x)], None
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *en, '-map', '0:a:0', '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], input=dato, capture_output=True)
    t = r.stderr.decode('utf-8', 'ignore'); t = t[t.rfind('Summary:'):]
    def n(k): m = re.search(k + r':\s+(-?inf|-?[\d.]+)', t); return float(m[1]) if m else float('-inf')
    if r.returncode or 'Integrated' not in t: raise RuntimeError('No se pudo medir el audio')
    return dict(lufs=n('I'), pico=n('Peak'), rango=n('LRA'))


def limitar(x, techo):
    """Limitador de pico real: trabaja a 192 kHz para atrapar tambien los picos entre muestras."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', f'aresample=192000,alimiter=limit={db(techo):.5f}:attack=4:release=70:level=false:latency=true,aresample={SR}', '-f', 'f32le', '-ac', '2', '-'],
                       input=np.asarray(x, dtype='<f4').T.tobytes(), capture_output=True, check=True)
    y = np.frombuffer(r.stdout, '<f4').reshape(-1, 2).T.astype(float); N = x.shape[1]; return np.pad(y, ((0, 0), (0, max(0, N - y.shape[1]))))[:, :N]


def masterizar(x, lufs=None, techo=None):
    """Una sola ganancia para todo el video (no sube y baja el volumen) y un limitador suave al final."""
    lufs, techo = META['lufs'] if lufs is None else lufs, META['pico'] - .6 if techo is None else techo; g = lufs - medir(x)['lufs']
    for _ in range(5):
        y = limitar(x * db(g), techo); m = medir(y)
        if abs(m['lufs'] - lufs) <= .15: break
        g += lufs - m['lufs']
    return y


def normalizar_archivo(mp4):
    """Para videos hechos por otro camino (Crear Video.bat): mismo volumen que el resto, sin tocar la imagen."""
    mp4 = pathlib.Path(mp4); r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp4), '-map', '0:a:0', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'], capture_output=True, check=True)
    exportar(mp4, masterizar(np.frombuffer(r.stdout, '<f4').reshape(-1, 2).T.astype(float)), mp4)


def exportar(imagen, x, salida, dur=None):
    """Une imagen y audio, mide el archivo YA comprimido y, si la compresion lo movio, corrige y repite."""
    salida = pathlib.Path(salida); wav, parcial = salida.with_suffix('.tmp.wav'), salida.with_suffix('.parcial.mp4'); y = x
    try:
        for v in range(4):
            musica.guardar(y, wav)
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(imagen), '-i', str(wav), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', *(['-t', f'{dur:.3f}'] if dur else []), str(parcial)], check=True)
            m = medir(parcial)
            if m['pico'] <= META['pico'] and abs(m['lufs'] - META['lufs']) <= META['tolerancia'] / 2 or v == 3: break
            y = masterizar(x, techo=META['pico'] - .6 - .5 * (v + 1))
        parcial.replace(salida); return m
    finally: wav.unlink(missing_ok=True); parcial.unlink(missing_ok=True)


# ---------- Voz ----------
def voz_pareja(v, E):
    """Quita el retumbe, empareja las frases que salieron mas bajas o mas altas y suaviza los gritos."""
    N = len(v); f = np.fft.rfftfreq(N, 1 / SR); v = np.fft.irfft(np.fft.rfft(v) / np.sqrt(1 + (70 / np.maximum(f, 1)) ** 6), N); R = []
    for e in E:
        x = np.concatenate([v[int(p[0] * SR):int(p[1] * SR)] for p in e['palabras']] or [np.zeros(1)]); R.append(np.sqrt((x ** 2).mean()) if len(x) else 0)
    med = np.median([r for r in R if r > 1e-4] or [.05]); t, g = [], []
    for e, r in zip(E, R): k = float(np.clip(20 * np.log10(med / max(r, 1e-4)), -5, 5)); t += [e['palabras'][0][0], e['palabras'][-1][1]]; g += [k, k]
    v = v * db(np.interp(np.arange(N) / SR, t, g)); h = int(.02 * SR); q = np.cumsum(np.pad(v ** 2, (h + 1, h))); env = np.sqrt(np.maximum((q[2 * h:] - q[:-2 * h])[:N] / (2 * h), 1e-10))
    sobra = np.maximum(0, 20 * np.log10(env / (med * 1.5))); c = np.cumsum(np.pad(sobra, (2401, 2400), 'edge')); return v * db(-.5 * (c[4800:] - c[:-4800])[:N] / 4800)


def presencia(E, N, entra=.2, sale=.55, junta=.7):
    """1 cuando alguien habla, 0 cuando no. Se adelanta a la voz y no reacciona a las pausas cortas: usa los tiempos de las palabras."""
    I = []
    for a, b in ((p[0], p[1]) for e in E for p in e['palabras']):
        if I and a - I[-1][1] < junta: I[-1][1] = max(b, I[-1][1])
        else: I.append([a, b])
    t, g = [0.], [0.]
    for a, b in I: t += [max(t[-1], a - entra), max(t[-1], a - .02), b + .05, b + sale]; g += [0 if a - entra > 0 else 1, 1, 1, 0]
    return np.interp(np.arange(N) / SR, t, g)


# ---------- Efectos y ambientes (creados aqui, sin archivos de terceros) ----------
def _t(d): return np.arange(int(d * SR)) / SR
def _banda(x, c, w): return np.fft.irfft(np.fft.rfft(x) * np.exp(-((np.fft.rfftfreq(len(x), 1 / SR) - c) / w) ** 2), len(x))
def _pico(x): return x / max(abs(x).max(), 1e-9)


def _golpe(r, d, grave, ruido, corte):
    """Golpe seco o explosion: un tono grave que cae mas ruido filtrado"""
    t = _t(d); n = np.fft.irfft(np.fft.rfft(r.normal(0, 1, len(t))) * np.exp(-np.fft.rfftfreq(len(t), 1 / SR) / corte), len(t)); return (np.sin(2 * np.pi * grave * t * np.exp(-t * 2.5)) * np.exp(-t * 5 / d) * (1 - ruido) + _pico(n) * np.exp(-t * 6 / d) * ruido) * np.minimum(1, t / .004)


def _campana(r): t = _t(2.2); return sum(a * np.sin(2 * np.pi * 523 * k * t) * np.exp(-t * c) for k, a, c in ((.5, .5, 1.2), (1, 1, 1.8), (1.19, .5, 2.4), (2, .6, 3), (2.74, .35, 4.5), (4.1, .2, 7)))
def _latido(r): x = np.zeros(int(1. * SR)); a, b = _golpe(r, .25, 62, .1, 200), _golpe(r, .22, 55, .1, 200) * .7; x[:len(a)] += a; x[int(.28 * SR):int(.28 * SR) + len(b)] += b; return x
def _papel(r): t = _t(.5); return _banda(r.normal(0, 1, len(t)), 4200, 2600) * np.sin(np.pi * t / .5) ** 2 * (.35 + .65 * np.abs(np.sin(2 * np.pi * 9 * t + 2 * np.sin(17 * t))))
def _soplo(r): t = _t(.5); return _banda(r.normal(0, 1, len(t)), 1300, 850) * np.sin(np.pi * t / .5) ** 2
def _agua(r): t = _t(1.6); return _banda(r.normal(0, 1, len(t)), 700, 600) * np.sin(np.pi * t / 1.6) ** 1.5
def _pop(r): t = _t(.14); return np.sin(2 * np.pi * (380 + 900 * t / .14) * t) * np.sin(np.pi * t / .14) ** 1.5
def _tic(r): t = _t(.09); return np.sin(2 * np.pi * 1250 * t) * np.exp(-t * 60)


def _moneda(r):
    x = np.zeros(int(.7 * SR))
    for k, f in ((0, 2637), (.07, 3520), (.15, 3136)): t = _t(.5); a = int(k * SR); x[a:a + len(t)] += (np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 2.4 * t)) * np.exp(-t * 11)
    return x


def _aplauso(r):
    x = np.zeros(int(2. * SR)); p = _t(.03)
    for a in np.sort(r.uniform(0, 1.9, 150)): i = int(a * SR); y = _banda(r.normal(0, 1, len(p)), 1500, 1000) * np.exp(-p * 160) * r.uniform(.4, 1); k = min(len(y), len(x) - i); x[i:i + k] += y[:k]
    return x * np.sin(np.pi * _t(2.)[:len(x)] / 2.) ** .7


def _pasos(r):
    x = np.zeros(int(1.3 * SR))
    for k in range(4): y = _golpe(r, .12, 95, .65, 900) * r.uniform(.7, 1); a = int(k * .31 * SR); x[a:a + len(y)] += y
    return x


# nombre: (sonido, nivel respecto a la voz en dB, segundos hasta el instante del golpe)
EFECTOS = {'canon': (lambda r: _golpe(r, 1.3, 70, .6, 500), -3, 0), 'golpe': (lambda r: _golpe(r, .35, 90, .4, 900), -8, 0), 'mazo': (lambda r: _golpe(r, .22, 180, .35, 1800), -9, 0), 'temblor': (lambda r: _golpe(r, 1.1, 46, .5, 240), -6, 0), 'trueno': (lambda r: _golpe(r, 2., 42, .75, 330), -6, 0),
           'agua': (_agua, -11, 0), 'campana': (_campana, -12, 0), 'latido': (_latido, -6, 0), 'papel': (_papel, -14, .1), 'moneda': (_moneda, -17, 0), 'aplauso': (_aplauso, -14, 0), 'pasos': (_pasos, -14, 0), 'pop': (_pop, -18, 0), 'tic': (_tic, -19, 0), 'soplo': (_soplo, -19, .25)}
DE_ACCION = {'dispara': ('canon', 0), 'se_hunde': ('agua', .1), 'cae': ('golpe', .8), 'late': ('latido', 0), 'se_convierte': ('pop', .05), 'brilla': ('campana', 0), 'vuela': ('soplo', 0)}   # segundos desde que empieza el movimiento hasta que suena
GRANDES = {'casa', 'casona', 'iglesia', 'muro', 'buque', 'avion', 'tren', 'carro'}   # solo lo grande retumba; una balanza que tiembla apenas suena
DE_ACTIVA = {'mazo': ('mazo', .25), 'pergamino': ('papel', 0), 'saco_dinero': ('moneda', .2), 'billetes': ('moneda', .1), 'balanza': ('tic', .2), 'urna': ('papel', .3), 'periodico': ('papel', 0), 'barras': ('tic', .1)}


def eventos(f):
    """Que suena y cuando. Sale de las mismas acciones y del mismo reloj (c['t']) que usa el dibujo."""
    L, A = [], f.get('actos') or []
    for ant, e in zip([None, *f['escenas']], f['escenas']):
        nuevo = ant is not None and ('acto' not in e or e['acto'] != ant['acto'])
        a = A[e['acto']] if 'acto' in e and e['acto'] < len(A) else {}; S = a.get('lados') or [a]; tipo = {o['id']: o['tipo'] for s in S for o in s.get('objetos') or []}; gente = {o['id'] for s in S for o in s.get('elenco') or []}
        if nuevo and a.get('entra') != 'corte': L.append((e['ini'] + .05, 'golpe' if a.get('entra') == 'destello' else 'soplo', 0))   # un corte seco no suena: el silencio tambien marca
        for c in e.get('acciones') or []:
            if c.get('t') is None: continue
            h, q = c.get('hace'), c.get('quien'); s = None
            if c.get('sonido') in EFECTOS: s = (c['sonido'], 0)
            elif h == 'cae' and q in gente: s = ('golpe', .35)
            elif h == 'activa': s = DE_ACTIVA.get(tipo.get(q))
            elif h == 'aparece' and q in tipo: s = ('tic' if tipo[q] == 'numero' else 'pop', .1)
            elif h == 'tiembla': s = ('temblor' if tipo.get(q) in GRANDES else 'tic', 0)
            elif h == 'se_hunde' and tipo.get(q) not in ('barca', 'caballito', 'buque', 'velero') and a.get('lugar') not in ('mar', 'costa'): s = None
            else: s = DE_ACCION.get(h)
            if s: L.append((c['t'] + s[1], s[0], 1 if c.get('sonido') else 0))
    sal, por = [], {}
    for t, n, pedido in sorted(L, key=lambda x: (-EFECTOS[x[1]][1], x[0])):   # los importantes primero; nunca dos encima ni mas de 3 en la misma frase
        i = next((j for j, e in enumerate(f['escenas']) if t < e['fin']), len(f['escenas']) - 1)
        if any(abs(t - x[0]) < .3 for x in sal) or por.get(i, 0) >= 3: continue
        sal.append((round(t, 3), n)); por[i] = por.get(i, 0) + 1
    return sorted(sal)


def ambiente(f, N, r):
    """Mar, viento o lluvia muy suaves, segun el lugar: hacen creer la escena sin distraer."""
    T = f['escenas'][-1]['fin']; sal = np.zeros(N); t = np.arange(N) / SR
    for i, a in enumerate(f.get('actos') or []):
        E = [e for e in f['escenas'] if e.get('acto') == i]
        if not E: continue
        lugar = a.get('lugar') or ((a.get('lados') or [{}])[0]).get('lugar')
        c, w, vel = (3800, 2600, .0) if a.get('clima') == 'lluvia' else (260, 200, .09) if lugar == 'bajo_agua' else (520, 420, .13) if lugar in ('mar', 'costa') else (420, 260, .07) if lugar in ('sierra', 'desierto', 'aire') or a.get('clima') in ('nieve', 'ceniza') else (0, 0, 0)
        if not c: continue
        x = _banda(r.normal(0, 1, N), c, w); x /= np.sqrt((x ** 2).mean()); sal += x * (1 if not vel else .55 + .45 * np.sin(2 * np.pi * vel * t)) * np.clip(np.minimum((t - E[0]['ini'] + .3) / .8, (min(T, E[-1]['fin']) + .3 - t) / .8), 0, 1)
    return sal


# ---------- Mezcla ----------
def relojes(f):
    """Fija el segundo exacto de cada accion. El dibujo y el sonido leen este mismo numero."""
    from cerebro import plano
    lim = lambda s: re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', '', plano(s))).strip(); ini = {}
    for e in f['escenas']: ini.setdefault(e.get('acto'), e['ini'])
    for e in f['escenas']:
        L = e.get('acciones') or []; ant = e['ini']
        for j, c in enumerate(L):
            W = lim(c.get('cuando') or '').split(); h = None
            if W: h = next((p for p in e['palabras'] if lim(p[2]) == W[0] and p[0] >= ant - .2), None) or next((p for p in e['palabras'] if lim(p[2]) in W), None)
            t = h[0] - .12 if h else e['ini'] + (e['fin'] - e['ini']) * (j + .15) / (len(L) + .3); c['t'] = round(max(ini[e.get('acto')], t), 3); ant = max(ant, c['t'])


def mezclar(f, carpeta, dur):
    """Devuelve la mezcla terminada (2, N) y deja en sonido.json lo que se hizo, para el control de calidad."""
    import wave, pistas
    with wave.open(str(carpeta / 'narracion.wav')) as w: v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    E, N = f['escenas'], round(dur * SR); v = np.pad(v, (0, max(0, N - len(v))))[:N]; r = np.random.default_rng(f.get('semilla', 7)); S = META['niveles']
    v = voz_pareja(v, E); v *= db(-20 - medir(np.stack([v, v]))['lufs']); rv = np.sqrt((v[abs(v) > .01] ** 2).mean()); habla = presencia(E, N); t = np.arange(N) / SR
    # Musica: un hueco donde se entienden las palabras, baja con la voz y sube en las pausas
    m = pistas.sonar(f, dur)[:, :N]; m = np.pad(m, ((0, 0), (0, N - m.shape[1]))); fr = np.maximum(np.fft.rfftfreq(N, 1 / SR), 1); m = np.fft.irfft(np.fft.rfft(m) * (1 - .45 * np.exp(-(np.log2(fr / 2200) / 1.1) ** 2)), N)
    m *= db(-20 - medir(m)['lufs']); curva = S['musica_sola'] + (S['musica_con_voz'] - S['musica_sola']) * habla
    k = (f.get('animo') or {}).get('clave')
    if isinstance(k, int) and 0 < k < len(E):   # un respiro justo antes del momento mas fuerte; si es muy intenso, casi silencio
        x = E[k]['ini']; hondo = -14 if max((f.get('animo') or {}).get('intensidad') or [0]) >= 8.5 else -7; curva += np.interp(t, [x - 1.1, x - .5, x + .1, x + .45], [0, hondo, hondo, 0])
    m *= db(curva) * np.clip(t / META['entrada'], 0, 1) ** .7 * np.clip((dur - .05 - t) / META['salida'], 0, 1)
    # Efectos: cada uno con su nivel respecto a la voz; si coinciden con palabras, bajan un poco
    fx, ev = np.zeros(N), eventos(f)
    for s, n in ev:
        fn, nivel, golpe = EFECTOS[n]; x = _pico(fn(r)); h = int(.05 * SR); q = np.cumsum(np.pad(x ** 2, (1, h))); x = x / np.sqrt(max((q[h:] - q[:-h]).max() / h, 1e-9)); a = int((s - golpe) * SR); i0 = max(0, -a); a = max(0, a); n1 = min(len(x) - i0, N - a)
        if n1 > 0: x = x[i0:i0 + n1].copy(); z = min(n1, 400); x[-z:] *= np.linspace(1, 0, z); fx[a:a + n1] += x * rv * db(nivel + S['efectos'])
    fx *= db(-3 * habla); am = ambiente(f, N, r) * rv * db(S['ambiente']) * db(-4 * habla) * np.clip((dur - .05 - t) / META['salida'], 0, 1)
    lados = np.stack([am, np.roll(am, int(.011 * SR))]); mezcla = masterizar(np.stack([v, v]) + m + fx + lados)
    con = habla > .95; nivel = lambda x: float(20 * np.log10(max(np.sqrt((x[..., con] ** 2).mean()), 1e-9)))
    (carpeta / 'sonido.json').write_text(json.dumps(dict(pista=f.get('pista'), animo=f.get('animo'), efectos=ev, voz_sobre_musica=round(nivel(v) - nivel(m), 1), voz_sobre_efectos=round(nivel(v) - nivel(fx), 1)), ensure_ascii=False, indent=1), encoding='utf-8')
    return mezcla
