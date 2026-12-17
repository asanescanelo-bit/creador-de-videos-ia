"""MUSICA PROPIA: compone y toca una pista distinta para cada video. Todo se calcula aqui, sin grabaciones de terceros.
Cada estilo tiene sus instrumentos y su ritmo. La semilla cambia tono, acordes, melodia y velocidad.
La musica sigue la historia: cada escena tiene su energia y el tempo se ajusta para que los cortes caigan en el pulso."""
import numpy as np

SR = 48000
ESTILOS = {
    'andino': 'charango, quena y bombo: sierra, tradiciones, Incas, naturaleza, orgullo alegre',
    'festejo': 'cajón y guitarra criolla rápida: comida, fiesta, costa, orgullo, humor',
    'vals': 'guitarra criolla en tres tiempos: nostalgia, Lima antigua, familia, recuerdos',
    'cumbia': 'guitarra eléctrica, güiro y congas: selva, calle, vida diaria, curiosidades divertidas',
    'suspenso': 'notas graves, reloj y golpes: crisis, misterio, delincuencia, desastres, alertas',
    'emotivo': 'piano suave y cuerdas: vida, familia, pérdidas, fe, temas sensibles, reflexión',
    'moderno': 'ritmo electrónico ágil: noticias, tecnología, economía, política, consejos',
    'epico': 'tambores grandes y cuerdas: batallas, héroes, independencia, hazañas',
}
SEGUN_MODO = {'historia': 'epico', 'actualidad': 'moderno', 'opinion': 'moderno', 'debate': 'suspenso', 'curiosidad': 'cumbia', 'consejo': 'emotivo'}

# Acordes: (semitonos desde la tonica, tipo)
m, M, S = (0, 3, 7), (0, 4, 7), (0, 4, 7, 10)
ACORDES = {
    'andino': [[(0, m), (3, M), (10, M), (0, m)], [(8, M), (3, M), (7, S), (0, m)], [(0, m), (8, M), (3, M), (10, M)], [(3, M), (3, M), (7, m), (0, m)]],
    'festejo': [[(0, m), (7, S), (7, S), (0, m)], [(0, m), (5, m), (7, S), (0, m)], [(0, M), (5, M), (7, S), (0, M)], [(0, m), (10, M), (8, M), (7, S)]],
    'vals': [[(0, m), (0, m), (7, S), (7, S), (7, S), (7, S), (0, m), (0, m)], [(0, m), (5, m), (10, S), (3, M), (8, M), (5, m), (7, S), (0, m)]],
    'cumbia': [[(0, m), (0, m), (7, S), (0, m)], [(0, m), (10, M), (8, M), (7, S)], [(0, m), (3, M), (10, M), (0, m)]],
    'suspenso': [[(0, m), (0, m), (8, M), (7, M)], [(0, m), (1, M), (0, m), (10, m)], [(0, m), (8, M), (5, m), (7, S)]],
    'emotivo': [[(0, M), (7, M), (9, m), (5, M)], [(9, m), (5, M), (0, M), (7, M)], [(0, M), (4, m), (5, M), (7, M)], [(0, m), (8, M), (3, M), (10, M)]],
    'moderno': [[(0, m), (8, M), (3, M), (10, M)], [(0, m), (10, M), (8, M), (10, M)], [(0, M), (9, m), (5, M), (7, M)]],
    'epico': [[(0, m), (8, M), (3, M), (10, M)], [(0, m), (5, m), (8, M), (7, M)], [(0, m), (10, M), (8, M), (7, M)]],
}
BPM = {'andino': (98, 116), 'festejo': (112, 130), 'vals': (150, 176), 'cumbia': (92, 106), 'suspenso': (82, 100), 'emotivo': (68, 84), 'moderno': (102, 120), 'epico': (84, 102)}
PERC, GOLPES = 1.7, {'bombo', 'aro', 'cajon', 'tapa', 'conga', 'conga2', 'guiro', 'guiro2', 'semillas', 'plato', 'plato2', 'kick', 'palma', 'taiko', 'toque', 'reloj', 'quijada'}
PASOS = {'festejo': (12, 3), 'vals': (6, 2)}   # (pasos por compas, pasos por pulso); los demas 16 y 4


def _fil(x, bajo=None, alto=None, orden=2):
    """Filtro suave por frecuencia: deja pasar de 'alto' a 'bajo' Hz"""
    n = len(x); X = np.fft.rfft(x, n + 2048); f = np.maximum(np.fft.rfftfreq(n + 2048, 1 / SR), 1e-3); h = np.ones(len(f))
    if bajo: h /= np.sqrt(1 + (f / bajo) ** (2 * orden))
    if alto: h /= np.sqrt(1 + (alto / f) ** (2 * orden))
    return np.fft.irfft(X * h)[:n]


class Banda:
    """Instrumentos. Cada nota se calcula una vez y se reutiliza."""
    def __init__(s, rng): s.r, s.c = rng, {}

    def __call__(s, nombre, nota=0, d=1.0):
        k = (nombre, nota, round(d, 2), int(s.r.integers(2)))
        if k not in s.c:
            x = getattr(s, nombre)(440 * 2 ** ((nota - 69) / 12), d); n = min(len(x), 480); x[-n:] *= np.linspace(1, 0, n); s.c[k] = x / max(abs(x).max(), 1e-6)
        return s.c[k]

    t = staticmethod(lambda d: np.arange(int(d * SR)) / SR)

    def _cuerda(s, f, d, brillo, apaga):
        n = SR / f; N = int(n); b = _fil(s.r.uniform(-1, 1, N), brillo); p = .17 * N; b = b - .7 * np.roll(b, int(p)); L = int(d * SR); o = np.zeros(L + N)
        for i in range(0, L, N): o[i:i + N] = b[:len(o[i:i + N])]; b = apaga * (.5 * b + .5 * np.roll(b, 1))
        x = np.arange(L) * (N / n); return np.interp(np.minimum(x, L - 1), np.arange(L), o[:L])   # afina la parte fraccionaria

    def guitarra(s, f, d):
        x = s._cuerda(f, d, 3800, .9985); return (x + .6 * _fil(x, 240, 80) + .25 * _fil(x, 460, 200)) * np.exp(-s.t(d)[:len(x)] * 1.3)

    def charango(s, f, d): return (s._cuerda(f, d, 9000, .997) + s._cuerda(f * 1.004, d, 8000, .997) + .35 * s._cuerda(f * 2, d, 9000, .995)) * np.exp(-s.t(d) * 4)

    def electrica(s, f, d):
        x = np.tanh(2.2 * s._cuerda(f, d, 5200, .9992)); t = s.t(d); return _fil(x, 3600) * (1 - .3 * np.sin(2 * np.pi * 6.2 * t) ** 2) * np.exp(-t * 1.6)

    def quena(s, f, d):
        t = s.t(d); v = 1 + .006 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - .15) / .25, 0, 1) - .03 * np.exp(-t * 45); p = 2 * np.pi * f * np.cumsum(v) / SR
        x = np.sin(p) + .28 * np.sin(2 * p) + .14 * np.sin(3 * p) + .04 * np.sin(4 * p); a = _fil(s.r.normal(0, 1, len(t)), f * 3, f * .9)
        env = np.clip(t / .05, 0, 1) * np.clip((d - t) / .09, 0, 1); return (x + a / abs(a).max() * (.16 + .5 * np.exp(-t * 28))) * env

    def piano(s, f, d):
        t = s.t(d); x = sum(np.sin(2 * np.pi * f * k * np.sqrt(1 + .0004 * k * k) * t + k) * np.exp(-t * (1.1 + .55 * k) * (f / 330) ** .4) / k ** 1.35 for k in range(1, 9) if f * k < 15000)
        return (x + .12 * _fil(s.r.normal(0, 1, len(t)), 1800) * np.exp(-t * 90)) * np.clip(t / .004, 0, 1)

    def marimba(s, f, d): t = s.t(d); return np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + .35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 22)

    def pulso(s, f, d):
        t = s.t(d); x = sum(np.sign(np.sin(2 * np.pi * f * q * t)) for q in (1, 1.006)); return _fil(x, min(6000, f * 5)) * np.exp(-t * 8) + .5 * _fil(x, f * 2) * np.exp(-t * 4)

    def cuerdas(s, f, d):
        t = s.t(d); x = sum(((f * q * t + s.r.random()) % 1) * 2 - 1 for q in (.994, .998, 1, 1.003, 1.007)); return _fil(x, min(3200, f * 6), f * .7) * np.clip(t / min(.5, d * .3), 0, 1) * np.clip((d - t) / min(.6, d * .3), 0, 1)

    def arco(s, f, d):
        t = s.t(d); x = sum(((f * q * t + s.r.random()) % 1) * 2 - 1 for q in (.996, 1, 1.004)); return _fil(x, min(2600, f * 8), f * .7) * np.clip(t / .018, 0, 1) * np.exp(-t * 6)

    def bajo(s, f, d): t = s.t(d); return np.tanh(1.6 * (np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t) + .15 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 2.6)) * np.clip(t / .006, 0, 1)

    def sub(s, f, d): t = s.t(d); return np.tanh(1.3 * (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t))) * np.clip(t / .08, 0, 1) * np.clip((d - t) / .12, 0, 1)

    def _tambor(s, f0, f1, cae, dura, ruido=0., corte=900):
        t = s.t(.9); x = np.sin(2 * np.pi * (f1 * t + (f0 - f1) / cae * (1 - np.exp(-t * cae)))) * np.exp(-t * dura); return x + ruido * _fil(s.r.normal(0, 1, len(t)), corte) * np.exp(-t * 38)

    def _ruido(s, d, apaga, bajo, alto): t = s.t(d); return _fil(s.r.normal(0, 1, len(t)), bajo, alto) * np.exp(-t * apaga)
    def bombo(s, f, d): return s._tambor(120, 62, 22, 6.5, 2.2)
    def aro(s, f, d): return s._ruido(.12, 55, 5200, 900) + .02 * np.sin(2 * np.pi * 820 * s.t(.12)) * np.exp(-s.t(.12) * 60)
    def cajon(s, f, d): return s._tambor(135, 74, 30, 13, 3.5, 700)
    def tapa(s, f, d): x = s._ruido(.2, 34, 6500, 700); x[:len(s.t(.2))] += .12 * np.sin(2 * np.pi * 310 * s.t(.2)) * np.exp(-s.t(.2) * 40); return x
    def conga(s, f, d): return s._tambor(250, 205, 40, 14, 1.5, 2500)
    def conga2(s, f, d): return s._tambor(190, 150, 40, 11, 1.5, 2000)
    def guiro(s, f, d): t = s.t(.17); return _fil(s.r.normal(0, 1, len(t)), 7500, 2600) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 62 * t))) * np.sin(np.pi * t / .17)
    def guiro2(s, f, d): return s._ruido(.05, 70, 7500, 2600)
    def semillas(s, f, d): t = s.t(.14); return _fil(s.r.normal(0, 1, len(t)), 9500, 3600) * np.sin(np.pi * np.clip(t / .14, 0, 1)) ** 1.5
    def plato(s, f, d): return s._ruido(.07, 75, 14000, 7000)
    def plato2(s, f, d): return s._ruido(.3, 14, 14000, 6500)
    def kick(s, f, d): return s._tambor(170, 50, 34, 8.5, 1.2, 2500)
    def palma(s, f, d): x = s._ruido(.25, 22, 5200, 900); a = int(.011 * SR); x[a:] += .8 * x[:-a].copy(); return x
    def taiko(s, f, d): return s._tambor(105, 52, 16, 4.6, 4, 600)
    def toque(s, f, d): return s._tambor(210, 130, 30, 13, 2.5, 1500)
    def reloj(s, f, d): t = s.t(.06); return np.sin(2 * np.pi * 2300 * t) * np.exp(-t * 130) + .5 * s._ruido(.06, 120, 9000, 3000)
    def quijada(s, f, d): t = s.t(.5); return _fil(s.r.normal(0, 1, len(t)), 6000, 1800) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 27 * t))) * np.exp(-t * 7)
    def subida(s, f, d): t = s.t(d); x = s.r.normal(0, 1, len(t)); return (_fil(x, 1200, 300) * (1 - t / d) + _fil(x, 7000, 1500) * (t / d)) * (t / d) ** 2.5


def _tempo(estilo, E, rng):
    """Busca la velocidad cuyos pulsos quedan mas cerca de los cambios de escena"""
    a, b = BPM[estilo]; cortes = [e['ini'] for e in E[1:]]; mejor = (9, (a + b) / 2)
    for q in np.linspace(a, b, 60):
        p = 60 / q; err = np.mean([abs((c / p + .5) % 1 - .5) for c in cortes]) if cortes else 0; mejor = min(mejor, (err + rng.random() * .015, q))
    return 60 / mejor[1]


def _energias(E):
    """Arranca con fuerza, baja para contar, crece, respira antes del final y cierra arriba"""
    n = len(E); S = []
    for i, e in enumerate(E):
        x = .7 if i == 0 else .45 + .5 * i / max(1, n - 1)
        if i == n - 2: x = .4
        if i == n - 1: x = .95
        if e.get('plantilla') in ('cifra', 'comparacion', 'contraste') and 0 < i < n - 2: x += .12
        if e.get('plantilla') in ('cita', 'pregunta'): x -= .2
        S.append(min(1, max(.25, x)))
    return S


def componer(estilo, E, dur, semilla, ene=None):
    """Devuelve la pista estereo (2, N) con volumen normalizado"""
    estilo = estilo if estilo in ESTILOS else 'moderno'; rng = np.random.default_rng(semilla); B = Banda(rng); N = int(dur * SR); seco = np.zeros((2, N + 5 * SR)); sala = np.zeros((2, N + 5 * SR))
    pp, pb = PASOS.get(estilo, (16, 4)); paso = _tempo(estilo, E, rng) / pb; compas = paso * pp; fin = dur - 1.5; ene = ene or _energias(E)
    tono = int(rng.integers(0, 8)); orden = rng.permutation(len(ACORDES[estilo])); prog = ACORDES[estilo][int(orden[0])]; menor = prog[0][1] == m or estilo == 'andino'; base = 45 + tono   # tonica entre la y mi
    if prog[0][0] == 9: menor = False
    escala = ([0, 3, 5, 7, 10] if estilo in ('andino', 'cumbia', 'suspenso') else [0, 2, 3, 5, 7, 8, 10]) if menor else ([0, 2, 4, 7, 9] if estilo in ('emotivo', 'moderno') else [0, 2, 4, 5, 7, 9, 11])

    # Tres partes: tema, cambio (otros acordes, otra melodia y otro instrumento) y regreso con todo
    prog2 = next((ACORDES[estilo][int(o)] for o in orden[1:] if (ACORDES[estilo][int(o)][0][1] == m) == (prog[0][1] == m)), prog[len(prog) // 2:] + prog[:len(prog) // 2])
    lento = {}   # cada instrumento toca un pelo antes o despues, como una persona

    def toca(ins, t, g, nota=0, d=1., pan=0., eco=.15, firma=False):
        if t < -.01 or t >= fin + .05 and not firma: return
        x = B(ins, nota, d); g *= rng.uniform(.74, 1.12) * (PERC if ins in GOLPES else 1) * (1.12 if abs(t / (paso * pb) - round(t / (paso * pb))) < .05 else .92); lento.setdefault(ins, rng.uniform(-.004, .011)); i = max(0, int((t + lento[ins] + rng.normal(0, .006)) * SR)); a = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)])[:, None] * g * x[None, :]
        k = min(a.shape[1], seco.shape[1] - i); seco[:, i:i + k] += a[:, :k] * (1 - eco * .5); sala[:, i:i + k] += a[:, :k] * eco

    def abierto(r, tipo, centro, n=4):
        """Notas del acorde repartidas cerca de 'centro'"""
        c = sorted({base + r + x + 12 * o for x in tipo for o in range(-2, 5)}); j = min(range(len(c)), key=lambda q: abs(c[q] - centro)); return c[j:j + n]

    # Melodia: una idea corta (motivo) que se repite, se responde y cambia de final
    ritmos = {'andino': [[0, 2, 3, 4, 8, 10, 11, 12], [0, 3, 4, 8, 12], [0, 4, 6, 8, 11, 12]], 'festejo': [[0, 2, 3, 5, 6, 9], [1, 3, 4, 6, 8, 9], [0, 3, 5, 6, 8]], 'vals': [[0, 2, 3, 4], [0, 4], [0, 2, 4, 5]],
              'cumbia': [[0, 3, 6, 8, 10, 12], [2, 3, 6, 8, 11, 14], [0, 2, 4, 7, 10, 12]], 'suspenso': [[0, 6], [0, 10]], 'emotivo': [[0, 6, 8], [0, 4, 8, 12], [0, 8, 12]], 'moderno': [[0, 3, 6, 10], [0, 3, 6, 8, 11, 14]], 'epico': [[0, 6, 8], [0, 8, 12], [0, 4, 8]]}[estilo]
    idea, resp = (ritmos[int(i)] for i in rng.choice(len(ritmos), 2, replace=len(ritmos) < 2)); cont = [rng.integers(-1, 2, 12), rng.integers(-2, 2, 12)]
    voz_mel = {'andino': 'quena', 'festejo': 'guitarra', 'vals': 'guitarra', 'cumbia': 'electrica', 'suspenso': 'piano', 'emotivo': 'piano', 'moderno': ['marimba', 'pulso'][int(rng.integers(2))], 'epico': 'cuerdas'}[estilo]
    alto = base + {'quena': 29, 'guitarra': 24, 'electrica': 24, 'piano': 27, 'marimba': 27, 'pulso': 24, 'cuerdas': 24}[voz_mel]; notas = [base + 12 * o + x for o in range(1, 5) for x in escala]
    variantes = rng.permutation(3); mel2 = {'andino': 'charango', 'festejo': 'marimba', 'vals': 'piano', 'cumbia': 'quena', 'suspenso': 'arco', 'emotivo': 'cuerdas', 'moderno': 'electrica', 'epico': 'quena'}[estilo]; motivos = [(idea, resp), tuple(ritmos[int(i)] for i in rng.choice(len(ritmos), 2))]; giros = [cont, [rng.integers(-2, 3, 12), rng.integers(-1, 2, 12)]]; mel1 = voz_mel

    nc = int(np.ceil(fin / compas)); pos = min(range(len(notas)), key=lambda q: abs(notas[q] - alto))
    for c in range(nc):
        t0 = c * compas; parte = int(.36 < (c + .5) / nc < .68); variante = int(variantes[parte]); voz_mel = mel2 if parte else mel1; (idea, resp), cont = motivos[parte], giros[parte]; pr = prog2 if parte else prog; r, tipo = pr[c % len(pr)]; i = next((j for j, e in enumerate(E) if t0 + compas * .4 < e['fin']), len(E) - 1); e = ene[i]; R = lambda k: t0 + k * paso
        cambia = any(t0 + compas * .55 < x['ini'] <= t0 + compas * 1.3 for x in E[1:]); fond = base - 12 + r if r <= 7 else base - 24 + r; ac = abierto(r, tipo, base + 12); ag = abierto(r, tipo, base + 24); quinta = fond + 7
        # --- acompanamiento de cada estilo ---
        if estilo == 'andino':
            for k in [[0, 2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15], [0, 3, 4, 7, 8, 11, 12, 15], [0, 2, 3, 4, 8, 10, 11, 12]][variante]:
                for j, q in enumerate(ag if k % 4 == 0 else ag[::-1]): toca('charango', R(k) + j * .011, (.2 if k % 4 == 0 else .12) * (.5 + e / 2), q, .5, .35)
            for k, q in ((0, fond), (6, quinta), (8, fond), (14, quinta)): toca('guitarra', R(k), .34, q + 12, .8, -.25)
            if e > .42: [toca('bombo', R(k), g * e) for k, g in ((0, .8), (6, .4), (8, .7), (14, .35))]
            if e > .6: [toca('semillas', R(k), .13 if k % 4 else .2, pan=-.5) for k in range(0, 16, 2)]; [toca('aro', R(k), .13, pan=.2) for k in (4, 12)]
        if estilo == 'festejo':
            for k, q in ((0, fond), (3, quinta), (6, fond + 12), (9, quinta)): toca('guitarra', R(k), .42, q + 12, .7, -.3)
            for k in [(2, 4, 5, 8, 10, 11), (1, 2, 5, 7, 8, 11), (2, 5, 7, 8, 11)][variante]:
                for j, q in enumerate(ac): toca('guitarra', R(k) + j * .007, .15 * (.5 + e / 2), q, .35, .3)
            for k, g in ((0, .75), (5, .35), (6, .6), (11, .3)): toca('cajon', R(k), g * (.35 + .65 * e))
            if e > .42: [toca('tapa', R(k), g * e, pan=.12) for k, g in ((3, .42), (4, .16), (8, .18), (9, .45), (10, .2))]
            if e > .65: [toca('aro', R(k), .12, pan=-.5) for k in (0, 2, 4, 6, 7, 9, 11)]
            if e > .75 and c % 2 == 0: toca('quijada', R(3), .2, pan=.5)
        if estilo == 'vals':
            toca('guitarra', R(0), .5, (fond if c % 2 == 0 else quinta) + 12, 1.1, -.2)
            for k in (2, 4):
                for j, q in enumerate(ac): toca('guitarra', R(k) + j * .009, .17 * (.5 + e / 2), q, .4, .25)
            if e > .5: toca('cajon', R(0), .4 * e); [toca('tapa', R(k), .16 * e) for k in (2, 4)]
            if e > .65 and c % 2: [toca('guitarra', R(k), .2, q + 12, .4, .4) for k, q in zip((3, 4, 5), ac)]
        if estilo == 'cumbia':
            for k, q in [((0, fond), (6, quinta), (8, fond + 12), (12, quinta)), ((0, fond), (4, quinta), (8, fond), (12, quinta)), ((0, fond), (6, fond + 12), (8, quinta), (14, quinta))][variante]: toca('bajo', R(k), .5, q + 12, .45, eco=.02)
            for k in (4, 12, *((6, 14) if variante else ())):
                for j, q in enumerate(ac[:3]): toca('electrica', R(k) + j * .004, .13, q + 12, .16, .4, .3)
            [toca('guiro' if k % 4 == 0 else 'guiro2', R(k), .17 if k % 4 == 0 else .12, pan=-.45) for k in (0, 2, 3, 4, 6, 7, 8, 10, 11, 12, 14, 15) if e > .35 and (k % 4 == 0 or e > .5)]
            if e > .45: [toca(x, R(k), g * e, pan=.25) for x, k, g in (('conga2', 0, .3), ('conga', 4, .42), ('conga2', 6, .4), ('conga2', 7, .34), ('conga', 12, .45), ('conga2', 14, .42), ('conga2', 15, .34))]
            if e > .6: [toca('kick', R(k), .5 * e, eco=.02) for k in (0, 8)]
        if estilo == 'suspenso':
            toca('sub', R(0), .42, fond, compas * .98, eco=.05); [toca('cuerdas', R(0), .1 + .05 * e, q, compas * 1.1, p, .5) for q, p in zip(ac[:3], (-.5, 0, .5))]
            for k in range(0, 16, 2 if variante else 4): toca('reloj', R(k), .12 if k % 8 else .2, pan=.4 if k % 8 else -.4)
            if e > .4: [toca('arco', R(k), (.26 if k % 8 == 0 else .17) * (.4 + e * .6), q + 12, .3, -.15) for k, q in zip(range(0, 16, 2), [fond, fond, quinta, fond, fond + 12, fond, quinta, fond + tipo[1]])]
            if e > .55: [toca('taiko', R(k), g * e) for k, g in ((0, .75), (6, .35), (10, .5))]
            elif c % 2 == 0: [toca('taiko', R(k), .4) for k in (0, 1.6)]
        if estilo == 'emotivo':
            arp = [fond + 12, *ac, ac[-1], *ac[::-1]][:8]
            for j, q in enumerate(arp): toca('piano', R(j * 2), (.3 if j == 0 else .17) * (.6 + .4 * e), q, 1.8, -.2 + j * .05, .4)
            [toca('cuerdas', R(0), .07 + .1 * e, q, compas * 1.12, p, .5) for q, p in zip((*ac[:3], fond + 12), (-.6, .1, .6, 0))]
            if e > .5: toca('sub', R(0), .24 * e, fond, compas * .95, eco=.02)
            if e > .6: [toca('semillas', R(k), .07 if k % 4 else .11, pan=.4) for k in range(0, 16, 2)]; toca('kick', R(0), .35, eco=.1); toca('kick', R(8), .28, eco=.1)
        if estilo == 'moderno':
            for k in [(0, 3, 6, 8, 11, 14), (0, 4, 7, 8, 12, 15), (0, 2, 6, 8, 10, 14)][variante]: toca('bajo', R(k), .42, fond + 12, .28, eco=.02)
            for k, j in zip(range(0, 16, 2), (0, 2, 1, 3, 0, 2, 3, 1)): toca('pulso', R(k), .13 * (.5 + e / 2), ag[j], .3, .45 if j % 2 else -.45, .3)
            if e > .5: [toca('cuerdas', R(0), .07, q, compas * 1.05, p, .4) for q, p in zip(ac[:3], (-.6, 0, .6))]
            if e > .38: [toca('kick', R(k), .68 * (.6 + .4 * e), eco=.02) for k in ((0, 4, 8, 12) if e > .7 else (0, 8, 10))]
            if e > .45: [toca('palma', R(k), .26, eco=.25) for k in (4, 12)]
            if e > .55: [toca('plato2' if k % 4 == 2 and e > .8 else 'plato', R(k), .09, pan=.3) for k in range(0, 16, 2 if e < .8 else 1)]
        if estilo == 'epico':
            [toca('arco', R(k), (.3 if k % 8 == 0 else .18) * (.45 + e * .55), q, .28, -.2) for k, q in zip((0, 2, 3, 4, 6, 8, 10, 11, 12, 14), [x + 12 for x in (fond, fond, fond, quinta, fond, fond, fond, fond, quinta, fond + 12)])]
            [toca('cuerdas', R(0), .08 + .1 * e, q, compas * 1.1, p, .5) for q, p in zip((fond + 12, *ac[:3]), (0, -.6, .1, .6))]
            [toca('taiko', R(k), g * (.3 + .7 * e), eco=.35) for k, g in ((0, .8), (6, .45), (8, .6), (14, .4)) if e > .4 or k == 0]
            if e > .6: [toca('toque', R(k), .2 + .1 * (k % 4 == 0), pan=.35) for k in (0, 2, 3, 4, 6, 8, 10, 11, 12, 14, 15)]
        # --- melodia ---
        if e > .36 and (c % 4 != 3 or e > .8):
            L, q0 = (idea, cont[0]) if c % 2 == 0 else (resp, cont[1])
            for j, k in enumerate(L):
                pos += int(q0[j]); pos = max(0, min(len(notas) - 1, pos))
                if k % pb == 0 or j == 0:   # en el pulso fuerte cae en una nota del acorde
                    pos = min((q for q in range(len(notas)) if (notas[q] - base - r) % 12 in tipo), key=lambda q: abs(q - pos) + .12 * abs(notas[q] - alto), default=pos)
                d = ((L[j + 1] if j + 1 < len(L) else pp) - k) * paso; g = {'quena': .15, 'cuerdas': .16, 'guitarra': .34, 'electrica': .24, 'piano': .26, 'marimba': .22, 'pulso': .18, 'charango': .26, 'arco': .24}[voz_mel] * (.6 + .4 * e)
                toca(voz_mel, R(k), g, notas[pos], max(.25, min(2, d * (.95 if voz_mel in ('quena', 'cuerdas') else 1.6))), .15, .4)
                if not parte and (c + .5) / nc > .68 and voz_mel != 'cuerdas': toca({'quena': 'quena', 'guitarra': 'guitarra'}.get(voz_mel, voz_mel), R(k) + .012, g * .5, notas[pos] + (12 if notas[pos] < 76 else -12), .5, -.35, .4)
                if estilo in ('festejo', 'vals') and e > .7: toca('guitarra', R(k), g * .6, min((x for x in notas if x < notas[pos] - 2), key=lambda x: abs(x - notas[pos] + 4), default=notas[pos]), .6, .3, .3)
        # --- redoble antes de un cambio de escena ---
        if cambia and e > .4:
            x = {'andino': 'bombo', 'festejo': 'tapa', 'vals': 'tapa', 'cumbia': 'conga', 'suspenso': 'toque', 'emotivo': None, 'moderno': 'palma', 'epico': 'taiko'}[estilo]
            if x: [toca(x, R(pp - pb + k * pb / 4), .14 + .07 * k) for k in range(4)]

    # Subidas hacia los momentos fuertes, golpe al llegar y acorde final que queda sonando
    for j in range(1, len(E)):
        if ene[j] - ene[j - 1] > .04 and estilo in ('suspenso', 'moderno', 'epico', 'emotivo'): toca('subida', E[j]['ini'] - 1.1, .1, d=1.1, eco=.3)
    r, tipo = (prog[0] if prog[0][0] == 0 else (0, M)); ins = {'andino': 'charango', 'festejo': 'guitarra', 'vals': 'guitarra', 'cumbia': 'electrica', 'suspenso': 'piano', 'emotivo': 'piano', 'moderno': 'piano', 'epico': 'cuerdas'}[estilo]; tf = min(fin, max(E[-1]['fin'] - 1.5, 0))
    for j, q in enumerate([base - 12, base, *abierto(0, tipo, base + 12), base + 24]): toca(ins, tf + j * .014, .34, q if ins != 'charango' else q + 12, 1.9, -.4 + j * .12, .5)
    toca({'andino': 'bombo', 'festejo': 'cajon', 'vals': 'cajon', 'cumbia': 'conga2', 'epico': 'taiko', 'suspenso': 'taiko'}.get(estilo, 'kick'), tf, .7, eco=.4)

    # Firma: las mismas tres notas cierran todos los videos, en el tono de cada pieza
    for j, q in enumerate((7, 12, 19)): toca('marimba', tf + .3 + j * .16, .3, base + 24 + q, .8, .1, .45, firma=True)

    # Sala: eco natural estereo
    t = np.arange(int(1.5 * SR)) / SR; n = seco.shape[1] + len(t); out = np.zeros((2, N))
    for ch in range(2):
        ir = _fil(rng.normal(0, 1, len(t)), 5200, 220) * np.exp(-t * (3.2 if estilo in ('emotivo', 'epico', 'suspenso') else 5.5)); ir /= np.sqrt((ir ** 2).sum())
        x = seco[ch] + .75 * np.fft.irfft(np.fft.rfft(sala[ch], n) * np.fft.rfft(ir, n), n)[:seco.shape[1]]; out[ch] = _fil(x[:N], None, 38)
    # Balance automatico: que se oiga en un celular, sin graves que tapen ni agudos que molesten
    meta = {70: .17, 250: .33, 1000: .33, 3400: .14, 9000: .03}; X = np.fft.rfft(out); f = np.maximum(np.fft.rfftfreq(N, 1 / SR), 1); P = (abs(X) ** 2).sum(0); P /= P.sum(); c = list(meta); L = [0, 130, 500, 2000, 6000, SR]
    db = [float(np.clip(5 * np.log10(meta[c[i]] / max(P[(f >= L[i]) & (f < L[i + 1])].sum(), 1e-5)) * 1.5, -9, 9)) for i in range(5)]
    out = np.fft.irfft(X * 10 ** (np.interp(np.log(f), np.log(c), db) / 20), N)
    # Volumen por escena con transiciones suaves
    g = np.interp(np.arange(N) / SR, *zip(*[p for e, k in zip(E, ene) for p in ((e['ini'] + .15, .72 + .28 * k), (max(e['ini'] + .2, e['fin'] - .15), .72 + .28 * k))])); out *= g
    out *= np.clip((dur - np.arange(N) / SR) / .5, 0, 1); rms = np.sqrt((out ** 2).mean()); return np.tanh(out / max(rms, 1e-6) * .13 * 1.2) / 1.2


def guardar(x, ruta):
    import wave
    with wave.open(str(ruta), 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x.T, -1, 1) * 32767).astype(np.int16).tobytes())
