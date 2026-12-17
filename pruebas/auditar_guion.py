"""Vuelve a escribir y examinar el guion de un trabajo ya investigado, con las MISMAS fuentes y la MISMA explicacion.
Sirve para comparar el sistema antes y despues de un cambio sin volver a investigar.
  python pruebas/auditar_guion.py guion-ceviche
Deja pruebas/resultados/guion-<trabajo>.json con: el examen nuevo del guion viejo, el guion nuevo, sus versiones y su costo."""
import json, pathlib, shutil, sys
RAIZ = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(RAIZ / 'animaciones'))
import guionista, memoria

nombre = sys.argv[1]; orig = RAIZ / 'animaciones' / 'trabajos' / nombre
c = RAIZ / 'animaciones' / 'trabajos' / f'_auditar_{nombre}'; shutil.rmtree(c, ignore_errors=True); c.mkdir(parents=True)
a = json.loads((orig / 'relato.json').read_text('utf-8')); fu = json.loads((orig / 'fuentes.json').read_text('utf-8')); viejo = a.pop('relato')
idea = a.get('idea') or a.get('pregunta'); r = memoria.abrir(c)

print('== el guion que se entregó, con el examen nuevo')
for x in viejo['frases']: print('  -', x['voz'])
antes = guionista.evaluar(viejo, a, fu, c)
print('\n== el guion escrito de nuevo')
try: nuevo = guionista.relatar(idea, json.loads(json.dumps(a)), fu, c); error = None
except LookupError as x: nuevo, error = None, str(x)
for x in (nuevo or {}).get('frases') or []: print('  -', x['voz'])
sal = dict(trabajo=nombre, antes=dict(voz=[x['voz'] for x in viejo['frases']], estado=antes['estado'], criticos=antes['criticos'], corregibles=antes['corregibles'], gustos=antes['gustos'], editor=antes['editor'] and antes['editor']['nota'], oyente=antes['oyente']['interes'], promesa=(antes['editor'] or {}).get('promesa')),
           nuevo=dict(voz=[x['voz'] for x in nuevo['frases']], examen=nuevo['examen']) if nuevo else dict(error=error), consumo=r.consumo())
(RAIZ / 'pruebas' / 'resultados').mkdir(exist_ok=True); (RAIZ / 'pruebas' / 'resultados' / f'guion-{nombre}.json').write_text(json.dumps(sal, ensure_ascii=False, indent=1), encoding='utf-8')
print(json.dumps(sal['consumo'], ensure_ascii=False))
