"""CONOCIMIENTO: entrega a cada etapa solo lo que necesita.
Siempre van los principios. Las guias van por secciones. Los casos y las lecciones se buscan segun el video.
Un solo punto de busqueda (buscar): hoy usa etiquetas y palabras; si algun dia hay cientos de fichas, se cambia solo aqui."""
import re
import biblioteca

GUIAS = biblioteca.CEREBRO / 'guias'
guia = biblioteca.guia
VACIAS = set('para como cual que por los las del una uno unos unas con sin sus mas menos este esta esto son fue ser hay muy pero porque cuando donde quien cada entre sobre hace tiene pasa'.split())


def _plano(t): from cerebro import plano; return plano(t)
def _pal(t): return {w[:6] for w in re.findall(r'[a-z0-9ñ]{3,}', _plano(t)) if w not in VACIAS}   # las primeras letras: "pulpo" y "pulpos" son lo mismo


def principios(): return 'PRINCIPIOS\n' + guia('principios')


def seccion(nombre, *titulos):
    """Solo las partes pedidas de una guia. Cada parte empieza con un renglon '## Titulo' dentro de INICIO y FIN."""
    P = dict(x.split('\n', 1) for x in re.split(r'^## ', guia(nombre), flags=re.M)[1:]); falta = [t for t in titulos if t not in P]
    if falta: raise KeyError(f'{nombre}.md no tiene la sección: {", ".join(falta)}')
    return '\n\n'.join(f'{t.upper()}\n{P[t].strip()}' for t in titulos or P)


def fichas(archivo):
    """Lee las fichas '### nombre' con su renglon de datos 'clave: valor | clave: valor'."""
    t = (GUIAS / f'{archivo}.md').read_text('utf-8'); sal = []
    for b in re.split(r'^### ', t, flags=re.M)[1:]:
        b = re.split(r'^## ', b, flags=re.M)[0]; R = b.strip().split('\n')
        if len(R) < 3 or ':' not in R[1]: continue
        d = {k.strip(): v.strip() for k, _, v in (x.partition(':') for x in R[1].split('|'))}; sal.append({'id': R[0].strip(), **d, 'texto': '\n'.join(R[2:]).strip()})
    return sal


def buscar(F, consulta, campos, n=3, minimo=1.):
    """Las fichas mas parecidas a la consulta. Una etiqueta que coincide vale mas que una palabra del texto."""
    q = _pal(consulta); L = []
    for f in F:
        nota = sum(peso * len(q & _pal(f.get(c, ''))) for c, peso in campos.items())
        if nota >= minimo: L.append((nota, f))
    return [f for _, f in sorted(L, key=lambda x: -x[0])[:n]]


def _consulta(a): x = a.get('concepto') or {}; return ' '.join(str(y) for y in (a.get('idea'), a.get('pregunta'), a.get('tema'), x.get('hilo')) if y), str(x.get('enfoque') or '')


def casos(a):
    """El caso bueno mas cercano y, si se parece, uno malo o una comparacion. Primero manda el enfoque, despues el tema."""
    tema, enf = _consulta(a); F = fichas('ejemplos'); sal = []
    for niveles in (('bueno',), ('malo', 'comparacion')):
        L = [f for f in F if f.get('nivel') in niveles]; e = _pal(enf)
        L.sort(key=lambda f: -(3 * bool(e & _pal(f.get('enfoque', ''))) + 2 * len(_pal(tema) & _pal(f.get('temas', ''))) + .5 * len(_pal(tema) & _pal(f['texto'][:200])))); sal += L[:1]
    return sal


def lecciones(etapa, a=None, extra=''):
    """Lecciones activas de esta etapa cuya condicion se cumple en este video."""
    tema, enf = _consulta(a or {}); q = _pal(f'{tema} {enf} {extra}'); sal = []
    for f in fichas('lecciones'):
        if f.get('estado') != 'activa' or etapa not in [e.strip() for e in f.get('etapa', '').split(',')]: continue
        if f.get('cuando', 'siempre') == 'siempre' or q & _pal(f['cuando']): sal.append(f)
    return sal


def receta(etapa, a=None, extra=''):
    """El conocimiento de una etapa, ya armado."""
    L = lecciones(etapa, a, extra); t = [principios()]
    if etapa == 'guion':
        t.append(guia('guion')); C = casos(a or {})
        if C: t.append('CASOS PARECIDOS. Aprende cómo están hechos; no copies sus frases, su forma ni sus datos.\n' + '\n\n'.join(f"[{f['nivel'].upper()}] {f['texto']}" for f in C))
    if L: t.append('LO APRENDIDO EN VIDEOS ANTERIORES\n' + '\n'.join('- ' + f['texto'] for f in L))
    return '\n\n'.join(t)
