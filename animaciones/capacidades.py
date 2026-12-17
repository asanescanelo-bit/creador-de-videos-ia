"""CAPACIDADES: lo que el motor sabe hacer de verdad, leido de su codigo (no de las guias).
cuento.py arma sus listas con esto: si un gesto, un objeto o un movimiento de camara no esta en el motor, el director no puede pedirlo.
  python capacidades.py    vuelve a leer el motor y muestra el inventario"""
import hashlib, json, pathlib, shutil, subprocess

AQUI = pathlib.Path(__file__).resolve().parent
MOTOR = ('motor.js', 'plantillas.js', 'personajes.js', 'lugares.js', 'objetos.js', 'pintar.js', 'graficos.js', 'direccion.js', 'cuento.js')
ARCHIVO = AQUI.parent / 'cerebro' / 'capacidades.json'
LEER = '''const fs = require('fs'), vm = require('vm'); const c = vm.createContext({ console, Path2D: class {}, document: { createElement: () => ({ getContext: () => ({}) }) }, window: {}, AVISOS: [], Image: class {}, P: {} });
const F = process.argv.slice(1); const T = F.map(f => fs.readFileSync(f, 'utf8')).join('\\n;\\n') + `;
globalThis.R = { gestos: Object.keys(POSES), lugares: Object.keys(LUGAR), horas: Object.keys(HORAS), climas: Object.keys(CLIMA), telas: Object.keys(TELAS), objetos: Object.fromEntries(Object.entries(OBJ).map(([k, o]) => [k, Math.round(o.w / 10.8)])), mueve_camara: Object.keys(CAMARA), luz: Object.keys(LUZ), frente: Object.keys(FRENTE), pasos: Object.keys(PASO), recursos: Object.keys(RECURSO), graficos: Object.keys(GRAFICO), mover: [...MOVER], dur_obj: Object.keys(DUR_OBJ) };`;
vm.runInContext(T, c); console.log(JSON.stringify(c.R));'''


def _huella(): return hashlib.sha256(b''.join((AQUI / f).read_bytes().replace(b'\r\n', b'\n') for f in MOTOR)).hexdigest()


def leer(fuerza=False):
    d = json.loads(ARCHIVO.read_text('utf-8')) if ARCHIVO.exists() else {}; h = _huella()
    if d.get('huella') == h and not fuerza: return d
    if not shutil.which('node'):
        if d: print('  (capacidades: sin node no se puede releer el motor, uso el último inventario)'); return d
        raise RuntimeError('Falta cerebro/capacidades.json')
    r = subprocess.run(['node', '-e', LEER, '--', *(str(AQUI / f) for f in MOTOR)], capture_output=True, text=True, encoding='utf-8')
    if r.returncode: raise RuntimeError('El motor tiene un error: ' + r.stderr[:600])
    d = {'huella': h, **json.loads(r.stdout)}; ARCHIVO.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8'); return d


if __name__ == '__main__':
    for k, v in leer(True).items():
        if k != 'huella': print(f"{k} ({len(v)}): {', '.join(v)}")
