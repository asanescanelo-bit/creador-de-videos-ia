"""Convierte una ficha en video: abre Edge sin ventana, pide cada instante y lo une con FFmpeg.
Si el navegador se traba (pasa con poca memoria), lo reinicia y sigue desde el mismo cuadro."""
import hashlib, base64, json, os, pathlib, re, shutil, subprocess, tempfile, time, urllib.request
from urllib.parse import quote
from websockets.sync.client import connect

AQUI = pathlib.Path(__file__).resolve().parent
FPS = 30
NAVEGADORES = (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
               r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
               r'C:\Program Files\Google\Chrome\Application\chrome.exe')


class Navegador:
    def __init__(self, trabajo):
        self.n, self.ws = 0, None
        self.perfil = tempfile.mkdtemp(prefix='anim_')
        ruta = next(p for p in NAVEGADORES if os.path.exists(p))
        self.proc = subprocess.Popen([ruta, '--headless=new', '--remote-debugging-port=0', f'--user-data-dir={self.perfil}', '--no-first-run',
                                      '--hide-scrollbars', '--force-color-profile=srgb', '--disable-extensions', 'about:blank'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            f = pathlib.Path(self.perfil, 'DevToolsActivePort')
            for _ in range(200):
                if f.exists() and f.read_text().strip(): break
                time.sleep(.1)
            puerto = f.read_text().split()[0]
            tab = next(x for x in json.load(urllib.request.urlopen(f'http://127.0.0.1:{puerto}/json', timeout=10)) if x['type'] == 'page')
            self.ws = connect(tab['webSocketDebuggerUrl'], max_size=None)
            self.cmd('Emulation.setDeviceMetricsOverride', width=1080, height=1920, deviceScaleFactor=1, mobile=False)
            self.cmd('Page.navigate', url=(AQUI / 'video.html').as_uri() + '?' + quote(str(trabajo.relative_to(AQUI)).replace('\\', '/')))
            for _ in range(100):
                estado = self.js('window.LISTO||""')
                if estado: break
                time.sleep(.1)
            self.avisos = self.js('window.AVISOS') or []
            if estado != 'ok': raise ValueError('La ficha no se pudo dibujar: ' + str(estado)[:500])
        except BaseException:
            self.cerrar(); raise

    def cmd(self, m, espera=10, **p):
        self.n += 1
        self.ws.send(json.dumps({'id': self.n, 'method': m, 'params': p}))
        fin = time.time() + espera
        while True:
            r = json.loads(self.ws.recv(timeout=max(.1, fin - time.time())))
            if r.get('id') == self.n:
                if 'error' in r: raise RuntimeError(r['error'])
                return r['result']

    def js(self, x):
        r = self.cmd('Runtime.evaluate', expression=x, returnByValue=True)
        if 'exceptionDetails' in r: raise ValueError(json.dumps(r['exceptionDetails'])[:600])
        return r['result'].get('value')

    def foto(self, t):
        self.js(f'seek({t:.4f});1')
        return base64.b64decode(self.cmd('Page.captureScreenshot', format='jpeg', quality=95)['data'])

    def cerrar(self):
        # Solo se cierra el navegador que abrio este programa
        try: self.cmd('Browser.close', espera=2)
        except Exception: pass
        try: self.proc.wait(4)
        except subprocess.TimeoutExpired:
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(self.proc.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.rmtree(self.perfil, ignore_errors=True)


def cuadros(trabajo, tiempos, avisos=None, medidas=None):
    nav, fallos = Navegador(trabajo), 0
    if avisos is not None: avisos += nav.avisos
    try:
        for t in tiempos:
            while True:
                try:
                    j = nav.foto(t)
                    if medidas is not None: medidas.append(nav.js(f'window.MEDIR ? MEDIR({t:.4f}) : null'))
                    yield j; break
                except ValueError: raise
                except Exception:
                    fallos += 1
                    if fallos > 12: raise RuntimeError('El navegador se detuvo demasiadas veces. Cierra programas para liberar memoria.')
                    nav.cerrar(); time.sleep(1); nav = Navegador(trabajo)
    finally:
        nav.cerrar()
        if fallos: print(f'(el navegador se reinicio {fallos} veces y el video continuo)')


def fotos(trabajo, tiempos, carpeta, medidas=None):
    """Fotos de instantes sueltos. medidas (lista) recibe, por cada foto, donde cae cada cosa en la pantalla."""
    carpeta.mkdir(parents=True, exist_ok=True); avisos = []
    for i, j in enumerate(cuadros(trabajo, tiempos, avisos, medidas)): (carpeta / f'n{i:03d}.jpg').write_bytes(j)
    return avisos


MOTOR = ('video.html', 'motor.js', 'plantillas.js', 'personajes.js', 'lugares.js', 'objetos.js', 'pintar.js', 'graficos.js', 'direccion.js', 'cuento.js')


def _ficha(trabajo): t = (trabajo / 'ficha.js').read_text('utf-8'); return json.loads(t[t.index('=') + 1:].strip().rstrip(';'))


def tramos(trabajo, duracion):
    """Partes del video que se dibujan por separado: una por acto. Cada una tiene su huella;
    si se corrige un acto, solo se vuelve a dibujar ese y el siguiente (que entra mezclado con el)."""
    m = hashlib.sha256(b''.join(p.name.encode() + p.read_bytes() for p in (AQUI / x for x in MOTOR)))
    F = _ficha(trabajo) if (trabajo / 'ficha.js').exists() else {}
    if F.get('formato') != 'cuento':   # los videos de plantillas se dibujan de una vez
        h = m.copy(); h.update(f'{duracion:.3f}'.encode())
        for p in [trabajo / 'ficha.js', *sorted(trabajo.glob('medida_*.js')), *sorted(trabajo.glob('propio_*.js'))]: h.update(p.name.encode() + p.read_bytes())
        return [(0, round(duracion * FPS), h.hexdigest())]
    E, A = F['escenas'], F['actos']; ini = [min(e['ini'] for e in E if e['acto'] == i) if i else 0 for i in range(len(A))]; cortes = [0] + [round((x - .25) * FPS) for x in ini[1:]] + [round(duracion * FPS)]; sal = []
    for i in range(len(A)):
        a, b = cortes[i], cortes[i + 1]; usa = [A[j] for j in (i - 1, i) if j >= 0]; h = m.copy()
        L = json.dumps(dict(acts=usa, esc=[e for e in E if e['fin'] >= a / FPS - 1 and e['ini'] <= b / FPS + 1], ult=E[-1].get('fuente'), act=F.get('actores'), sem=F.get('semilla'), r=[a, b, round(duracion, 3)]), sort_keys=True, ensure_ascii=False); h.update(L.encode())
        for n in sorted(set(re.findall(r'propio_[a-z0-9_]+', L))):
            q = trabajo / f'{n}.js'; h.update(n.encode() + (q.read_bytes() if q.exists() else b'-'))
        if b > a: sal.append((a, b, h.hexdigest()))
    return sal


def _dibujar_tramo(trabajo, a, b, sal):
    parcial = sal.with_suffix('.parcial.mp4')
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '20', '-maxrate', '6M', '-bufsize', '12M', '-preset', 'veryfast', '-threads', '4',
                           '-vf', 'scale=in_range=pc:out_range=tv,format=yuv420p', str(parcial)], stdin=subprocess.PIPE)
    try:
        for j in cuadros(trabajo, [i / FPS for i in range(a, b)]): ff.stdin.write(j)
    finally: ff.stdin.close(); cod = ff.wait()
    if cod: raise RuntimeError('FFmpeg no pudo crear el video')
    parcial.replace(sal)


def video(trabajo, duracion):
    """Dibuja la imagen, sin sonido, por partes, y devuelve su ruta. Lo que no cambio se reutiliza. El sonido lo une sonido.exportar."""
    imagen, d = trabajo / 'imagen.mp4', trabajo / 'tramos'; d.mkdir(exist_ok=True); T = tramos(trabajo, duracion); nuevos = 0
    for a, b, h in T:
        s = d / f'{h[:16]}.mp4'
        if not s.exists(): _dibujar_tramo(trabajo, a, b, s); nuevos += 1
    print(f'  imagen: {nuevos} de {len(T)} partes dibujadas' + (', el resto ya estaba' if nuevos < len(T) else ''))
    lista = d / 'lista.txt'; lista.write_text(''.join(f"file '{h[:16]}.mp4'\n" for _, _, h in T), encoding='utf-8')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lista), '-c', 'copy', str(imagen.with_suffix('.parcial.mp4'))], check=True); imagen.with_suffix('.parcial.mp4').replace(imagen)
    usados = {f'{h[:16]}.mp4' for *_, h in T}
    for x in d.glob('*.mp4'):
        if x.name not in usados and x.stat().st_mtime < time.time() - 7 * 86400: x.unlink()   # partes viejas: se guardan una semana, por si se vuelve atras
    return imagen
