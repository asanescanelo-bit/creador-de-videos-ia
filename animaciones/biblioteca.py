"""BIBLIOTECA: la memoria de la aplicacion. Guarda las paginas que ya leyo y las encuentra por significado (vectores) y por palabras.
Tambien recuerda los cambios que la persona pidio, para aprender sus gustos. Todo queda en cerebro/biblioteca.db, en esta PC."""
import hashlib, json, pathlib, re, sqlite3, time

CEREBRO = pathlib.Path(__file__).resolve().parent.parent / 'cerebro'


def guia(n):
    """Lee una guia de cerebro/guias. Solo cuenta lo que esta entre INICIO y FIN; el resto es para las personas."""
    t = (CEREBRO / 'guias' / f'{n}.md').read_text('utf-8'); return t.split('<!-- INICIO -->')[1].split('<!-- FIN -->')[0].strip()


def _db():
    CEREBRO.mkdir(exist_ok=True); c = sqlite3.connect(CEREBRO / 'biblioteca.db', timeout=30)
    c.executescript('''CREATE TABLE IF NOT EXISTS paginas(url TEXT PRIMARY KEY, tipo TEXT, medio TEXT, titulo TEXT, fecha TEXT, leida REAL, tema TEXT, texto TEXT);
    CREATE VIRTUAL TABLE IF NOT EXISTS parrafos USING fts5(url UNINDEXED, texto, tokenize="unicode61 remove_diacritics 2");
    CREATE TABLE IF NOT EXISTS vectores(clave TEXT PRIMARY KEY, url TEXT, v BLOB);
    CREATE TABLE IF NOT EXISTS pedidos(cuando REAL, idea TEXT, pedido TEXT);'''); return c


def _clave(t): return hashlib.sha1(t.encode()).hexdigest()


def guardar(paginas, tema):
    """Solo paginas leidas de verdad. Si ya estaba, se actualiza."""
    c = _db(); n = 0
    for x in paginas:
        t = x.get('texto')
        if x.get('debil') or x.get('entero') or x['tipo'] == 'titular' or not t or sum(map(len, t)) < 250: continue
        c.execute('DELETE FROM parrafos WHERE url=?', (x['url'],)); n += 1
        c.execute('INSERT OR REPLACE INTO paginas VALUES(?,?,?,?,?,?,?,?)', (x['url'], x['tipo'], x['medio'], x['titulo'], x['fecha'], time.time(), tema, json.dumps(t[:600], ensure_ascii=False)))
        c.executemany('INSERT INTO parrafos VALUES(?,?)', [(x['url'], p[:1500]) for p in t[:600]])
    c.commit(); c.close(); return n


def buscar(preguntas, palabras, dias=None, n=8):
    """Paginas ya leidas que ayudan a estas preguntas. dias: si el tema es de actualidad, solo lo leido hace poco."""
    import numpy as np
    c = _db(); votos = {}
    for P in palabras:
        q = ' OR '.join(f'"{w}"' for w in sorted(P) if re.fullmatch(r'\w+', w))
        if not q: continue
        vistas = {}
        for url, t in c.execute('SELECT url, texto FROM parrafos WHERE parrafos MATCH ? ORDER BY rank LIMIT 40', (q,)):
            from cerebro import plano
            k = sum(w in plano(t) for w in P); vistas[url] = max(vistas.get(url, 0), k)
        for url, k in vistas.items():
            if k >= max(2, min(4, len(P) // 3)): votos[url] = votos.get(url, 0) + k
    try:   # por significado: compara las preguntas con todo lo que ya se entendio antes
        F = c.execute('SELECT url, v FROM vectores WHERE url IS NOT NULL').fetchall()
        if F:
            V = np.frombuffer(b''.join(v for _, v in F), dtype='f4').reshape(len(F), -1); S = vectores(preguntas) @ V.T
            for s in S:
                for i in np.argsort(-s)[:12]:
                    if s[i] > .61: votos[F[i][0]] = votos.get(F[i][0], 0) + 10 * float(s[i])
    except Exception as e: print(f'  (biblioteca solo por palabras: {type(e).__name__})')
    sal = []
    for url in sorted(votos, key=lambda u: -votos[u]):
        f = c.execute('SELECT tipo, medio, titulo, fecha, leida, texto FROM paginas WHERE url=?', (url,)).fetchone()
        if f and (dias is None or time.time() - f[4] < dias * 86400): sal.append(dict(tipo=f[0], medio=f[1], titulo=f[2], fecha=f[3], url=url, texto=json.loads(f[5])))
        if len(sal) >= n: break
    c.close(); return sal


def vectores(textos, urls=None):
    """Embeddings: cada texto se vuelve una lista de numeros segun su significado. Lo ya calculado se guarda y no gasta cuota otra vez."""
    import numpy as np
    from google import genai
    from cerebro import _config
    c = _db(); K = [_clave(t) for t in textos]; V = {}
    for k in K:
        r = c.execute('SELECT v FROM vectores WHERE clave=?', (k,)).fetchone()
        if r: V[k] = np.frombuffer(r[0], dtype='f4')
    f = [i for i, k in enumerate(K) if k not in V]
    if f:
        with genai.Client(api_key=_config().app['gemini_api_key']) as g: E = g.models.embed_content(model='gemini-embedding-001', contents=[textos[i] for i in f], config={'output_dimensionality': 768}).embeddings
        for i, e in zip(f, E):
            v = np.array(e.values, dtype='f4'); V[K[i]] = v = v / np.linalg.norm(v); c.execute('INSERT OR REPLACE INTO vectores VALUES(?,?,?)', (K[i], urls[i] if urls else None, v.tobytes()))
        c.commit()
    c.close(); return np.stack([V[k] for k in K])


def anotar_pedido(idea, pedido):
    c = _db(); c.execute('INSERT INTO pedidos VALUES(?,?,?)', (time.time(), idea, pedido)); c.commit(); c.close()


def gustos(n=12):
    c = _db(); l = [x[0] for x in c.execute('SELECT pedido FROM pedidos ORDER BY cuando DESC LIMIT ?', (n,))]; c.close(); return l


if __name__ == '__main__':
    c = _db(); print('Páginas leídas:', c.execute('SELECT count(*) FROM paginas').fetchone()[0], '| párrafos:', c.execute('SELECT count(*) FROM parrafos').fetchone()[0], '| entendidos por significado:', c.execute('SELECT count(*) FROM vectores').fetchone()[0], '| cambios pedidos:', c.execute('SELECT count(*) FROM pedidos').fetchone()[0])
    for t, n in c.execute('SELECT tema, count(*) FROM paginas GROUP BY tema ORDER BY max(leida) DESC LIMIT 15'): print(f'  {n:3} {t}')
