"""CALIDAD: revisa el archivo final, el mismo que se entrega. Si no cumple, el video no sale."""
import json, pathlib, re, subprocess, sys, wave
import numpy as np
import sonido
from sonido import META, SR


def _dur(mp4, s): return float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', s, '-show_entries', 'stream=duration', '-of', 'csv=p=0', str(mp4)], capture_output=True, text=True).stdout.split()[0])
def _leer(mp4): r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp4), '-map', '0:a:0', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'], capture_output=True, check=True); return np.frombuffer(r.stdout, '<f4').reshape(-1, 2).T


def _env(x, h=480): n = len(x) // h; return np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1))


def desfase(x, voz):
    """Compara la voz del archivo final con la narracion original: cuantos segundos se corrio."""
    f = lambda y: np.fft.irfft(np.fft.rfft(y) * ((lambda q: (q > 250) & (q < 3500))(np.fft.rfftfreq(len(y), 1 / SR))), len(y)); a, b = _env(f(x)), _env(f(voz)); n = min(len(a), len(b)); a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
    L = range(-60, 61); c = [float((a[max(0, k):n + min(0, k)] * b[max(0, -k):n - max(0, k)]).sum()) for k in L]; i = int(np.argmax(c)); return L[i] * .01, c[i] / max(np.sqrt((a ** 2).sum() * (b ** 2).sum()), 1e-9)


def revisar(mp4, carpeta=None, f=None, dur=None):
    """Devuelve (errores, medidas). carpeta y f permiten revisar tambien la voz, la mezcla y los efectos."""
    mal, m = [], sonido.medir(mp4); x = _leer(mp4); mono = x.mean(0); v, a = _dur(mp4, 'v:0'), _dur(mp4, 'a:0'); m.update(video=v, audio=a)
    if abs(m['lufs'] - META['lufs']) > META['tolerancia']: mal.append(f"volumen {m['lufs']} LUFS; debe ser {META['lufs']}")
    if m['pico'] > META['pico']: mal.append(f"pico de {m['pico']} dBTP; máximo {META['pico']}")
    m['saturado'] = int((abs(x) >= .999).sum())
    if m['saturado']: mal.append(f"{m['saturado']} muestras saturadas")
    if abs(v - a) > META['desfase_final']: mal.append(f'el video dura {v:.2f} s y el audio {a:.2f} s')
    if dur and abs(v - dur) > .1: mal.append(f'dura {v:.2f} s y debía durar {dur:.2f} s')
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(mp4), '-map', '0:a:0', '-af', f"silencedetect=noise=-50dB:d={META['silencio']}", '-f', 'null', '-'], capture_output=True, text=True, errors='ignore').stderr
    m['silencios'] = [round(float(s), 2) for s in re.findall(r'silence_start: (-?[\d.]+)', r) if float(s) < v - META['silencio'] - .3]
    if m['silencios']: mal.append(f"silencio inesperado en el segundo {', '.join(map(str, m['silencios']))}")
    k = int(.02 * SR); m['corte'] = round(float(abs(mono[-k:]).max()), 4)
    if m['corte'] > .03 or abs(mono[:48]).max() > .05: mal.append('el sonido empieza o termina de golpe')
    if carpeta and (carpeta / 'narracion.wav').exists():
        with wave.open(str(carpeta / 'narracion.wav')) as w: voz = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
        d, par = desfase(mono, voz); m.update(desfase=round(d, 3), parecido=round(par, 2))
        if abs(d) > META['desfase_voz']: mal.append(f'la voz está corrida {d:+.2f} s')
        if par < .6: mal.append('la voz no se distingue en la mezcla')
    if carpeta and (carpeta / 'sonido.json').exists():
        s = json.loads((carpeta / 'sonido.json').read_text('utf-8')); m.update(voz_sobre_musica=s['voz_sobre_musica'], voz_sobre_efectos=s['voz_sobre_efectos'], pista=s['pista'])
        if s['voz_sobre_musica'] < META['voz_sobre_musica']: mal.append(f"la música tapa la voz: solo {s['voz_sobre_musica']} dB de diferencia")
        if f:
            if s['efectos'] != [list(y) for y in sonido.eventos(f)]: mal.append('los efectos no coinciden con la animación')
            if f['escenas'][-1]['palabras'][-1][1] > v - .4: mal.append('la última palabra queda cortada')
    if carpeta: (carpeta / 'calidad.json').write_text(json.dumps(dict(aprobado=not mal, errores=mal, medidas=m), ensure_ascii=False, indent=1), encoding='utf-8')
    return mal, m


if __name__ == '__main__':   # python calidad.py video.mp4 [mas videos]
    for p in sys.argv[1:]: e, m = revisar(pathlib.Path(p)); print('BIEN ' if not e else 'FALLA', f"{m['lufs']:6.1f} LUFS  pico {m['pico']:5.1f}  ", pathlib.Path(p).name[:60], '|', '; '.join(e))
