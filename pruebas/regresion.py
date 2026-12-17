"""Pruebas sin IA: rapidas, gratis y siempre iguales. Correrlas despues de tocar el motor, la direccion o las guias.
  python pruebas/regresion.py
Cada prueba dice BIEN o FALLA y por que. Terminan en menos de dos minutos (la mas lenta abre el navegador)."""
import json, pathlib, shutil, sqlite3, sys, tempfile, traceback

RAIZ = pathlib.Path(__file__).resolve().parent.parent; APP = RAIZ / 'animaciones'; sys.path.insert(0, str(APP))
PRUEBAS = []
def prueba(fn): PRUEBAS.append(fn); return fn


@prueba
def capacidades_al_dia():
    import capacidades; d = capacidades.leer(True)
    for k in ('gestos', 'lugares', 'objetos', 'mueve_camara', 'luz', 'pasos', 'recursos', 'graficos'): assert d.get(k), f'falta {k} en el inventario'
    assert {'teatro', 'toma', 'grafico', 'comparacion'} <= set(d['recursos'])


@prueba
def direccion_rechaza_lo_que_no_existe():
    import direccion
    fu = [dict(id='F1', tipo='estudio', titulo='t', fecha='', texto='En 1879 hubo 3 barcos')]
    bien = {'titulo': 't', 'descripcion': 'd', 'actores': {}, 'actos': [{'recurso': 'teatro', 'lugar': 'mar', 'hora': 'dia', 'objetos': [{'id': 'b', 'tipo': 'barca', 'x': 50}], 'elenco': [], 'escenas': [{'voz': 'En 1879 salieron 3 barcos al mar desde el puerto', 'fuentes': ['F1'], 'acciones': [{'quien': 'b', 'hace': 'mueve', 'a': 60}]}]}]}
    f = direccion.arreglar(json.loads(json.dumps(bien))); assert direccion.revisar(f, fu, None, True) == [], direccion.revisar(f, fu, None, True)
    mal = json.loads(json.dumps(bien)); a = mal['actos'][0]; a['objetos'][0]['tipo'] = 'dragon'; a['escenas'][0]['acciones'].append({'quien': 'b', 'hace': 'baila'}); a['escenas'][0]['voz'] = 'En 1880 salieron 3 barcos al mar desde el puerto'
    m = ' | '.join(direccion.revisar(direccion.arreglar(mal), fu, None, True))
    for x in ('dragon', 'baila', '1880'): assert x in m, f'no detectó {x}: {m}'
    g = {'titulo': 't', 'descripcion': 'd', 'actos': [{'recurso': 'grafico', 'grafico': {'tipo': 'columnas', 'datos': {'items': [{'nombre': 'A', 'v': 'mucho'}]}}, 'escenas': [{'voz': 'Esto es un gráfico de prueba', 'fuentes': ['F1'], 'acciones': []}]}]}
    assert any('incompletos' in x for x in direccion.revisar(direccion.arreglar(g), fu, None, True)), 'no detectó datos malos en el gráfico'


@prueba
def conocimiento_busca_lo_parecido():
    import conocimiento
    C = [c['id'] for c in conocimiento.casos({'idea': 'por qué el pulpo tiene tres corazones'})]; assert 'pulpos-tres-corazones' in C, C
    r = conocimiento.receta('guion', {'idea': 'interés compuesto'}); assert 'PRINCIPIOS' in r and len(r) < 9000, len(r)
    for s in ('Elegir', 'Camara', 'Control'): assert conocimiento.seccion('animacion', s)


@prueba
def premisa_falsa_se_corrige():
    import guionista
    a = dict(pregunta='¿Por qué la Gran Muralla se ve desde la Luna?', activos=['curiosidad'], explicacion=dict(respuesta='No se ve.', hechos=[], premisa=dict(supone='que se ve desde la Luna', veredicto='falsa', correccion='a simple vista no se distingue ni desde la órbita baja')))
    t = guionista.contexto('la muralla china se ve desde la luna', a, [dict(id='F1', tipo='estudio', medio='', titulo='', fecha='', texto='')])
    assert 'NO ES CIERTO' in t and 'sin burla' in t


@prueba
def sonido_sigue_a_la_imagen():
    import sonido
    f = {'actos': [{'lugar': 'mar'}, {'recurso': 'toma', 'entra': 'corte'}, {'lugar': 'bajo_agua', 'entra': 'subir', 'objetos': [{'id': 'c', 'tipo': 'emoji'}]}],
         'escenas': [{'acto': 0, 'ini': 0, 'fin': 3, 'acciones': []}, {'acto': 1, 'ini': 3, 'fin': 6, 'acciones': []}, {'acto': 2, 'ini': 6, 'fin': 9, 'acciones': [{'quien': 'c', 'hace': 'late', 't': 7}]}]}
    assert sonido.eventos(f) == [(6.05, 'soplo'), (7, 'latido')], sonido.eventos(f)


@prueba
def memoria_registra_y_propone():
    import memoria
    d = pathlib.Path(tempfile.mkdtemp()); viejo = memoria.DB, memoria.LECCIONES
    try:
        memoria.DB = d / 'm.db'; memoria.LECCIONES = d / 'lecciones.md'; shutil.copy(viejo[1], memoria.LECCIONES)
        import conocimiento; g = conocimiento.GUIAS; conocimiento.GUIAS = d
        for i in range(3):
            r = memoria.abrir(d / f'v{i}'); (d / f'v{i}').mkdir(); r.problema('imagen', 'visual', 'objeto cortado por el borde', 'x', 'centrarlo', 'bien'); memoria.recordar(f'v{i}', {'idea': 'x', 'actos': [{'recurso': 'toma'}]}, 'listo')
        assert 'repetido-objeto-cortado-por-el-borde' in memoria.LECCIONES.read_text('utf-8'), 'no propuso la lección'
        assert memoria.ultimos(1)[0]['recursos'] == ['toma']
        conocimiento.GUIAS = g
    finally: memoria.DB, memoria.LECCIONES = viejo; memoria.ACTUAL = None; shutil.rmtree(d, ignore_errors=True)


@prueba
def motor_dibuja_todos_los_recursos():
    import render
    d = APP / 'trabajos' / '_regresion'; shutil.rmtree(d, ignore_errors=True); shutil.copytree(RAIZ / 'pruebas' / 'motor', d); M = []
    try:
        av = render.fotos(d, [.5, 5, 9.5, 14, 19], d / 'f', M); assert not av, av
        assert [m['recurso'] for m in M] == ['toma', 'grafico', 'comparacion', 'teatro', 'teatro'], [m['recurso'] for m in M]
        ana = next(k for k in M[3]['cosas'] if k['id'] == 'ana'); assert 0 < ana['x0'] < ana['x1'] < 1080 and ana['y1'] < 1700, ana
    finally: shutil.rmtree(d, ignore_errors=True)


@prueba
def videos_anteriores_se_siguen_dibujando():
    import render
    L = sorted((APP / 'trabajos').glob('2026*/ficha.js'))[-3:]
    if not L: return 'no hay videos anteriores en esta PC'
    for p in L: av = render.fotos(p.parent, [1, 6], p.parent / '_reg'); shutil.rmtree(p.parent / '_reg', ignore_errors=True); assert not av, f'{p.parent.name}: {av}'



# ---------- Lo que enseñó el video del ceviche (auditoría del 14-12-2026) ----------
@prueba
def fuentes_no_cambian_de_numero():
    """Antes, al buscar más fuentes se renumeraba todo: el expediente citaba [F13] y F13 ya era otra página."""
    import investigar
    viejas = [dict(id='F1', url='a'), dict(id='F2', url='b'), dict(id='F4', url='d')]   # F3 se descartó: queda el hueco
    n = investigar.sumar(viejas, [dict(id='F1', url='e'), dict(id='F9', url='b')])
    assert [(x['id'], x['url']) for x in n] == [('F1', 'a'), ('F2', 'b'), ('F4', 'd'), ('F5', 'e')], n


@prueba
def afirmacion_amplia_necesita_prueba():
    import guionista as g
    sin = [dict(voz='Muchos creen que viajó solo, de boca en boca.', pruebas=[])]
    assert g.generalizaciones(sin), 'dejó pasar "muchos creen" sin fuente'
    con = [dict(voz='En los noventa casi nadie veía la cocina como profesión.', pruebas=[dict(f='F7', cita='nadie pensaba en la cocina como una profesión')])]
    assert not g.generalizaciones(con), 'rechazó una frase que su cita respalda'
    for v in ('Uno pensaría que viajó solo, de boca en boca.', '¿Viajó solo, de boca en boca, como creen muchos?', 'Según Gestión, nadie la veía como profesión.'):
        assert not g.generalizaciones([dict(voz=v, pruebas=[])]), f'rechazó una forma honesta: {v}'
    for v in ('Hay un examen que compara escolares de muchos países.', 'Por eso siempre ganas sobre lo que pusiste.', 'Nadie puso plata nueva: lo que ganaste también gana.'):
        assert not g.generalizaciones([dict(voz=v, pruebas=[])]), f'marcó una frase que no habla de lo que la gente cree: {v}'
    assert g.generalizaciones([dict(voz='Mucha gente cree que Finlandia tiene la mejor educación.', pruebas=[])]), 'mismo error, otro tema'


@prueba
def aprobacion_por_gravedad_y_no_por_nota():
    import guionista as g
    ed = lambda **k: dict(dict(nota=9.5, malos=[], graves=[], sobran=[], detalle=[], promesa=dict(cumple=True), cuidados=[], quejas=[]), **k)
    oy = lambda **k: dict(dict(resumen='', dudas=[], aburre=None, interes=8.), **k)
    d = g.decidir(dict(control=['"Muchos creen...": dice "muchos" y ninguna cita habla de tanta gente'], editor=ed(), oyente=oy(), visto=True))
    assert d['estado'] == 'bloquea', 'una nota de 9.5 tapó una afirmación sin prueba'
    d = g.decidir(dict(control=[], editor=ed(nota=5.), oyente=oy(interes=5.), visto=True))
    assert d['estado'] == 'listo', 'una nota baja, sin ninguna falla concreta, no debe frenar'
    d = g.decidir(dict(control=[], editor=ed(promesa=dict(cumple=False, inicio='cómo llegó tan lejos'), cuidados=[dict(n=1, respetado=False, que='No fue obra solo de Acurio', frase='La receta...')]), oyente=oy(), visto=True))
    assert d['estado'] == 'corregir' and len(d['corregibles']) == 2, d
    d = g.decidir(dict(control=[], editor=ed(detalle=[dict(n=4, estado='mal', frase='x', por_que='une cosas sin relación', arreglo='')]), oyente=oy(dudas=['no sé qué es Doha']), visto=True))
    assert d['estado'] == 'bloquea' and d['gustos'], 'el punto 4 es grave y una sola duda es de gusto'
    d2 = g.decidir(dict(control=[], editor=ed(detalle=[dict(n=4, estado='regular', frase='Su idea era...', por_que='pone en boca de uno la frase de otro', arreglo='')]), oyente=oy(), visto=True))
    assert d2['estado'] == 'corregir', 'una duda sobre la verdad quedó como gusto'
    assert g.tipo_guion(d['criticos'][0]) == 'editor_4' and g.tipo_guion('Cuidado no respetado: "x"') == 'cuidado_ignorado'


@prueba
def el_guion_se_corrige_con_lo_que_se_le_dice_y_tiene_limite():
    """Sin IA: el narrador y los jueces son de mentira. Comprueba el ciclo, no la escritura."""
    import guionista as g, memoria
    viejo = g.pedir, g.oyente, g.examinar, g.medidas, g.concebir
    fu = [dict(id='F1', tipo='estudio', medio='m', titulo='Pan', fecha='', texto='El pan llegó en barco desde Europa a muchas ciudades del sur.')]
    a = dict(pregunta='¿Cómo llegó el pan?', explicacion=dict(hechos=[], cuidado=[]), concepto=dict(enfoque='HISTORIA'))
    bien = dict(voz='El pan llegó en barco desde Europa.', pruebas=[dict(f='F1', cita='El pan llegó en barco desde Europa')])
    pedidos = []
    def narrador(malo):
        def p(rol, ped, carpeta, *x, **k):
            pedidos.append(ped); arreglada = 'Fallas críticas' in ped and not malo
            return dict(titulo='t', descripcion='d', frases=[bien, dict(voz=('Uno pensaría' if arreglada else 'Muchos creen') + ' que el pan vino solo.', pruebas=[])])
        return p
    try:
        g.oyente = lambda *x: dict(resumen='ok', dudas=[], aburre=None, interes=7.)
        g.examinar = lambda *x: dict(nota=7.5, malos=[], graves=[], sobran=[], detalle=[], promesa=dict(cumple=True), cuidados=[], quejas=[])
        g.medidas = lambda c: dict(pal='5 a 60', rango=(5, 60), seg=30); g.concebir = lambda *x, **k: x[1]
        g.pedir = narrador(False); n = g.relatar('pan', dict(a), fu, pathlib.Path(tempfile.mkdtemp())); ex = n['examen']
        assert ex['estado'] == 'listo' and ex['elegida'] == 2 and len(ex['versiones']) == 2, ex
        assert 'Muchos creen' in pedidos[1] and 'ninguna cita habla de tanta gente' in pedidos[1], 'la corrección no recibió la falla'
        assert ex['versiones'][0]['criticos'] and not ex['versiones'][1]['criticos']
        pedidos.clear(); g.pedir = narrador(True)
        try: g.relatar('pan', dict(a), fu, pathlib.Path(tempfile.mkdtemp())); raise AssertionError('salió un guion con una afirmación sin prueba')
        except LookupError: pass
        assert len(pedidos) == 4, f'escribió {len(pedidos)} veces; el límite es 4'
    finally: g.pedir, g.oyente, g.examinar, g.medidas, g.concebir = viejo; memoria.ACTUAL = None


@prueba
def la_revision_vale_solo_para_lo_que_se_reviso():
    """Antes se cambió el motor y el video se volvió a dibujar con la evaluación vieja."""
    import evaluacion
    d = pathlib.Path(tempfile.mkdtemp()); (d / 'propio_toma_x.js').write_text('// a', encoding='utf-8')
    f = dict(actos=[dict(recurso='toma')], escenas=[dict(id='E1')], actores={}, propios=['propio_toma_x'])
    try:
        h = evaluacion.huella(f, d); assert h == evaluacion.huella(f, d)
        (d / 'propio_toma_x.js').write_text('// b', encoding='utf-8'); assert evaluacion.huella(f, d) != h, 'no notó que cambió el dibujo'
        f['escenas'][0]['camara'] = dict(zoom=2); assert evaluacion.huella(f, d) != h
    finally: shutil.rmtree(d, ignore_errors=True)


@prueba
def letrero_que_tapa_la_voz_escrita_se_mide():
    import evaluacion
    f = dict(actos=[dict(recurso='teatro')], escenas=[dict(id='E1', acto=0, camara=dict(a='c1'), acciones=[])])
    caja = lambda y0, y1: [dict(id='E1', foto=None, med=dict(cosas=[dict(id='c1', es='obj', tipo='cartel', x0=400, x1=700, y0=y0, y1=y1, lim0=0, lim1=1080)]))]
    assert any('[texto_compite]' in m for m in evaluacion.medir(f, caja(250, 420)).get('E1', [])), 'no vio el letrero sobre el texto'
    assert not any('[texto_compite]' in m for m in evaluacion.medir(f, caja(900, 1200)).get('E1', [])), 'marcó un letrero que no estorba'


@prueba
def la_memoria_reconoce_el_mismo_problema_con_otras_palabras():
    """Antes cada falla se guardaba con su frase libre: nunca se repetía y nunca se aprendía nada."""
    import memoria, conocimiento
    d = pathlib.Path(tempfile.mkdtemp()); viejo = memoria.DB, memoria.LECCIONES, conocimiento.GUIAS
    try:
        memoria.DB = d / 'm.db'; memoria.LECCIONES = d / 'lecciones.md'; shutil.copy(viejo[1], memoria.LECCIONES)
        for n in ('lecciones', 'principios', 'animacion', 'guion', 'ejemplos', 'evaluacion'):
            q = viejo[2] / f'{n}.md'
            if q.exists() and n != 'lecciones': shutil.copy(q, d / q.name)
        conocimiento.GUIAS = d
        frases = ['El puesto de Lima queda cortado por la izquierda', 'Los dos personajes están cortados por los bordes', 'EE. UU. y México están cortados por el borde']
        for i, q in enumerate(frases):
            r = memoria.abrir(d / f'v{i}'); (d / f'v{i}').mkdir(); r.problema('imagen', 'visual', 'cortado', q, 'alejar la cámara hasta que entre entero' if i == 1 else 'sin resolver al entregar', 'bien' if i == 1 else 'mal')
            memoria.recordar(f'v{i}', {'idea': 'x', 'actos': [{'recurso': 'toma'}]}, 'listo')
        t = memoria.LECCIONES.read_text('utf-8'); assert '### repetido-cortado' in t, 'no reconoció el problema repetido'
        assert 'alejar la cámara' in t.split('### repetido-cortado')[1][:600], 'la lección no dice qué funcionó'
        assert 'repetido-cortado' not in conocimiento.receta('imagen', {}), 'usó una lección sin aprobar'
        memoria.estado('repetido-cortado', 'activa'); assert 'alejar la cámara' in conocimiento.receta('imagen', {}), 'aprobada, pero no llega a la etapa'
    finally: memoria.DB, memoria.LECCIONES, conocimiento.GUIAS = viejo; memoria.ACTUAL = None; shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    mal = 0
    for fn in PRUEBAS:
        try: r = fn(); print('BIEN ', fn.__name__, f'({r})' if r else '')
        except Exception as x: mal += 1; print('FALLA', fn.__name__, '->', str(x)[:300] or traceback.format_exc(limit=2))
    print(f'\n{len(PRUEBAS) - mal} de {len(PRUEBAS)} bien'); sys.exit(1 if mal else 0)
