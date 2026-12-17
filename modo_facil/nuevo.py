"""Puente entre el bot y el motor de animaciones. Cada video corre en su propio proceso: si falla, el bot sigue vivo."""
from pathlib import Path
import os
import re
import subprocess
import sys
import threading

MOTOR = Path(__file__).resolve().parent.parent / "animaciones"
LIMITE_SEGUNDOS = 45 * 60
PASOS = {
    "Entendiendo": "Leyendo lo que me pediste",
    "Investigando": "Buscando información en fuentes confiables",
    "Escribiendo": "Escribiendo el guion",
    "Grabando": "Grabando la voz y la música",
    "Dibujando": "Dibujando los personajes y las escenas",
    "Generando": "Armando el video, ya falta poco",
}


def ejecutar(registro, trabajo, idea, cambiar_de=None):
    """Crea (o cambia) un video y deja el resultado en el registro que lee el bot. No lanza errores."""
    import pantalla
    orden = [sys.executable, "-u", str(MOTOR / "crear.py"), "--nombre", trabajo]
    if cambiar_de:
        orden += ["--cambiar", cambiar_de]
    orden += ["--", idea]
    salida, aviso = [], None
    try:
        proceso = subprocess.Popen(orden, cwd=MOTOR, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                   errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        # taskkill /T cierra tambien el navegador y FFmpeg que abrio este proceso
        reloj = threading.Timer(LIMITE_SEGUNDOS, lambda: subprocess.run(["taskkill", "/PID", str(proceso.pid), "/T", "/F"], capture_output=True))
        reloj.start()
        try:
            for linea in proceso.stdout:
                salida.append(linea.rstrip())
                paso = re.match(r"\[ *\d+ s\] (\w+)", linea)
                if paso and paso.group(1) in PASOS:
                    with registro["lock"]:
                        registro["paso"] = PASOS[paso.group(1)]
                if linea.startswith("AVISO: "):
                    aviso = linea[7:].strip()
            codigo = proceso.wait()
        finally:
            reloj.cancel()
            try:   # queda un registro para poder revisar que paso con cada video
                (MOTOR / "trabajos" / trabajo / "registro.txt").write_text("\n".join(salida), encoding="utf-8")
            except OSError:
                pass
        if codigo == 0:
            carpeta = MOTOR / "trabajos" / trabajo
            destino, texto = pantalla._reserve_unique_output_paths(pantalla.READY_VIDEOS_DIR, _titulo(carpeta, idea))
            publicar = (carpeta / "publicar.txt").read_text(encoding="utf-8")
            destino.write_bytes((carpeta / "video.mp4").read_bytes())
            texto.write_text(publicar, encoding="utf-8")
            revisar = carpeta / "revisar.txt"
            avisos = revisar.read_text(encoding="utf-8") if revisar.exists() else ""
            if avisos:
                texto.with_name(texto.stem + " - REVISAR.txt").write_text(avisos, encoding="utf-8")
            with registro["lock"]:
                registro.update(success=True, result={"video_path": str(destino), "filename": destino.name, "publish_text": publicar, "avisos": avisos})
            return
        detalle = "\n".join(salida[-6:])
        with registro["lock"]:
            registro.update(aviso=aviso, technical_error=detalle, error_category=None if aviso else pantalla._classify_error(detalle))
    except Exception as exc:  # el bot siempre debe poder responderle a la persona
        with registro["lock"]:
            registro.update(technical_error=f"{type(exc).__name__}: {exc}", error_category="other")
    finally:
        with registro["lock"]:
            registro["finished"], registro["is_running"] = True, False


def _titulo(carpeta, idea):
    import json
    import time
    import pantalla
    try:
        titulo = json.loads((carpeta / "guion.json").read_text(encoding="utf-8"))["titulo"]
    except (OSError, ValueError, KeyError):
        titulo = idea
    return f"{time.strftime('%Y-%m-%d %H%M')} - {pantalla._sanitize_topic_filename(titulo)}"
