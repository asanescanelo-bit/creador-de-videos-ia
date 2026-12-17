"""VOZ Y SONIDO: graba el guion, comprueba que se dijo de verdad, mide cada palabra y agrega musica y efectos propios."""
import difflib, hashlib, json, os, pathlib, re, subprocess, sys, time, unicodedata, wave
import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
MPT = AQUI.parent / 'MoneyPrinterTurbo'
SR = 48000
ESTILO = 'Narra con calma y calidez, como quien le cuenta una historia a un amigo, con dicción muy clara, acento peruano suave y pausas naturales: '


def _clave():
    sys.path.insert(0, str(MPT)); antes = os.getcwd(); os.chdir(MPT)
    try: from app.config import config
    finally: os.chdir(antes)
    return config.app['gemini_api_key']


def grabar(texto, wav):
    from google import genai
    from google.genai import types
    k = _clave()
    for n, modelo in enumerate(['gemini-3.8-flash-tts', 'gemini-3.8-flash-tts', 'gemini-3.8-flash-lite-tts']):   # la misma voz en los dos modelos
        try:
            with genai.Client(api_key=k) as c:
                r = c.models.generate_content(model=modelo, contents=ESTILO + texto, config=types.GenerateContentConfig(
                    response_modalities=['AUDIO'], speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name='Sadachbia')))))
            d = r.candidates[0].content.parts[0].inline_data.data
            break
        except Exception as e:
            if n < 2: time.sleep(8); continue
            raise RuntimeError(f'La voz falló: {type(e).__name__} {str(e).replace(k, "***")[:300]}') from None
    raw = wav.with_suffix('.raw'); raw.write_bytes(d)
    src = ['-i', str(raw)] if d[:4] == b'RIFF' else ['-f', 's16le', '-ar', '24000', '-ac', '1', '-i', str(raw)]
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *src, '-ar', str(SR), '-ac', '1', str(wav)], check=True); raw.unlink()


def _n(w):
    w = ''.join(c for c in unicodedata.normalize('NFD', w.lower()) if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]', '', w)


def medir(wav, texto):
    """Devuelve [ini, fin, palabra] con las palabras del GUION y que parte del guion se escucho."""
    from faster_whisper import WhisperModel
    m = WhisperModel('base', device='cpu', compute_type='int8', cpu_threads=4, download_root=str(AQUI / 'modelos'))
    s, _ = m.transcribe(str(wav), language='es', word_timestamps=True, condition_on_previous_text=False, vad_filter=True)
    oido = [(float(w.start), float(w.end), _n(w.word)) for x in s for w in x.words if _n(w.word)]
    guion = texto.split(); g = [_n(w) for w in guion]; o = [w for _, _, w in oido]
    T = [None] * len(guion); ok = 0
    for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, g, o, autojunk=False).get_opcodes():
        if tag == 'equal':
            for i in range(a2 - a1): T[a1 + i] = oido[b1 + i][:2]; ok += 1
        elif tag == 'replace':   # "dos mil" por "2000": se reparte el tiempo, pero solo cuenta si se parece
            ini, fin, n = oido[b1][0], oido[b2 - 1][1], a2 - a1
            if fin - ini < 1.2 * n + 1.5:
                for i in range(n): T[a1 + i] = (ini + (fin - ini) * i / n, ini + (fin - ini) * (i + 1) / n)
                ok += n * .6
    con = [i for i, t in enumerate(T) if t]
    if not con: return [], 0
    for i in range(len(T)):
        if T[i]: continue
        a = max((j for j in con if j < i), default=None); b = min((j for j in con if j > i), default=None)
        if a is None: T[i] = (max(0, T[b][0] - .25 * (b - i)), T[b][0] - .25 * (b - i - 1))
        elif b is None: T[i] = (T[a][1] + .25 * (i - a - 1), T[a][1] + .25 * (i - a))
        else: p = (T[b][0] - T[a][1]) / (b - a); T[i] = (T[a][1] + p * (i - a - 1), T[a][1] + p * (i - a))
    return [[T[i][0], T[i][1], guion[i]] for i in range(len(guion))], ok / len(guion)


def hacer(f, carpeta):
    """Graba (o reutiliza) la voz y devuelve la duracion. Escribe narracion.wav (la voz ya cortada) y los tiempos dentro de la ficha."""
    texto = ' '.join(' '.join(e['voz'].split()) for e in f['escenas']); wav = carpeta / 'voz.wav'
    for intento in range(2):
        if not wav.exists(): grabar(texto, wav)
        # La medida de cada palabra se guarda: si la voz es la misma, no se vuelve a escuchar
        mem, clave = carpeta / 'palabras.json', hashlib.sha256(wav.read_bytes() + texto.encode()).hexdigest(); z = json.loads(mem.read_text('utf-8')) if mem.exists() else {}
        if z.get('clave') == clave: W, ok = z['W'], z['ok']
        else: W, ok = medir(wav, texto); mem.write_text(json.dumps(dict(clave=clave, W=W, ok=ok)), encoding='utf-8')
        print(f'  voz: se reconoce el {ok:.0%} del guion')
        if ok >= .75: break
        wav.replace(wav.with_name(f'voz_descartada_{intento}.wav'))
    else: raise RuntimeError('La voz grabada no coincide con el guion')
    with wave.open(str(wav)) as w: v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    # Corte automatico: si la voz leyo las instrucciones antes del guion, eso queda fuera
    corte = max(0, W[0][0] - .12); fin = min(len(v) / SR, W[-1][1] + .35); print(f'  voz: se recortan {corte:.1f} s del inicio')
    trozos, a, mov, i = [], corte, -corte + .12, 0
    trozos.append(np.zeros(int(.12 * SR)))
    for n, e in enumerate(f['escenas']):
        k = len(e['voz'].split()); P = W[i:i + k]; i += k
        e['palabras'] = [[round(x + mov, 2), round(y + mov, 2), p] for x, y, p in P]
        if i < len(W):   # respiro entre escenas, en el punto mas silencioso entre las dos palabras
            x0, x1 = P[-1][1] - .08, max(W[i][0] + .04, P[-1][1] + .06); z = v[int(x0 * SR):int(x1 * SR)]
            h = int(.03 * SR); q = [abs(z[j:j + h]).mean() for j in range(0, max(1, len(z) - h), h // 3)]
            p = x0 + (int(np.argmin(q)) * (h // 3) + h / 2) / SR if q else P[-1][1]
            trozos += [v[int(a * SR):int(p * SR)], np.zeros(int(.22 * SR))]; a = p; mov += .22
    trozos.append(v[int(a * SR):int(fin * SR)]); voz = np.concatenate(trozos); E = f['escenas']
    for n, e in enumerate(E): e['ini'] = 0 if n == 0 else round(e['palabras'][0][0] - .16, 2)
    for n, e in enumerate(E): e['fin'] = E[n + 1]['ini'] if n + 1 < len(E) else round(len(voz) / SR + 1.6, 2)
    dur = E[-1]['fin']
    with wave.open(str(carpeta / 'narracion.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(voz, -1, 1) * 32767).astype(np.int16).tobytes())
    return dur
