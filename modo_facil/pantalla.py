from datetime import datetime
import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
import uuid

import requests
import streamlit as st

APP_FILE = Path(__file__).resolve()
BASE_DIR = APP_FILE.parent.parent
MPT_DIR = BASE_DIR / "MoneyPrinterTurbo"
READY_VIDEOS_DIR = BASE_DIR / "Videos listos"

if str(MPT_DIR) not in sys.path:
    sys.path.insert(0, str(MPT_DIR))

from app.config import config  # noqa: E402
from app.models import const  # noqa: E402
from app.models.schema import VideoParams  # noqa: E402
from app.services import llm, state, task  # noqa: E402

import fondos  # noqa: E402

sys.path.insert(1, str(Path(__file__).resolve().parent.parent / "animaciones"))
import calidad  # noqa: E402
import sonido  # noqa: E402

fondos.activar()

LOGGER = logging.getLogger("modo_facil")
if not LOGGER.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

GEMINI_API_URL = "https://aistudio.google.com/app/apikey"
PIXABAY_API_URL = "https://pixabay.com/api/docs/"
PIXABAY_TEST_URL = "https://pixabay.com/api/videos/"
KEY_TEST_TIMEOUT_SECONDS = 20
MAX_TOPIC_LENGTH = 500
MAX_FILENAME_TOPIC_LENGTH = 60
MAX_SCRIPT_RETRIES = 2
PREVIOUS_VIDEOS_LIMIT = 10

EXAMPLE_TOPICS: Tuple[str, ...] = (
    "3 datos curiosos del desierto",
    "3 secretos de Machu Picchu que pocos conocen",
    "Por qué es bueno caminar 30 minutos al día",
    "3 curiosidades sorprendentes sobre el café",
)

DURATION_OPTIONS: Dict[str, Dict[str, Any]] = {
    "Corto (30 segundos)": {"min_words": 70, "max_words": 80, "label": "30 segundos"},
    "Medio (1 minuto)": {"min_words": 145, "max_words": 160, "label": "1 minuto"},
}

VOICE_OPTIONS: Dict[str, str] = {
    "Camila (mujer)": "es-PE-CamilaNeural-Female",
    "Alex (hombre)": "es-PE-AlexNeural-Male",
}

WINDOWS_INVALID_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WINDOWS_RESERVED_NAMES = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        "COM1",
        "COM2",
        "COM3",
        "COM4",
        "COM5",
        "COM6",
        "COM7",
        "COM8",
        "COM9",
        "LPT1",
        "LPT2",
        "LPT3",
        "LPT4",
        "LPT5",
        "LPT6",
        "LPT7",
        "LPT8",
        "LPT9",
    }
)
_MISSING = object()


def _extract_keys(raw_value: Any) -> List[str]:
    """Normalize configured API keys into a list of non-empty strings."""
    if isinstance(raw_value, str):
        candidates = raw_value.split(",")
    elif isinstance(raw_value, (list, tuple)):
        candidates = list(raw_value)
    else:
        return []
    return [item.strip() for item in candidates if isinstance(item, str) and item.strip()]


def _saved_gemini_key() -> str:
    return str(config.app.get("gemini_api_key") or "").strip()


def _video_source() -> str:
    """Return the configured stock-video source, or "" when no key is saved.

    Pixabay es la principal: Pexels dejó de entregar claves nuevas (dic. 2026),
    pero si algún día hay una clave de Pexels y ninguna de Pixabay, se usa.
    """
    for source in ("pixabay", "pexels"):
        if _extract_keys(config.app.get(f"{source}_api_keys")):
            return source
    return ""


def _has_required_keys() -> bool:
    """Return True when Gemini and one stock-video source are configured."""
    return bool(_saved_gemini_key()) and bool(_video_source())


def _sanitize_error_text(text: str) -> str:
    """Strip configured credentials and common API key patterns from error text."""
    cleaned = str(text or "").strip()
    if not cleaned:
        return "Sin detalle adicional."
    secrets: List[str] = []
    gemini_key = str(config.app.get("gemini_api_key") or "").strip()
    if gemini_key:
        secrets.append(gemini_key)
    for source in ("pixabay", "pexels"):
        secrets.extend(_extract_keys(config.app.get(f"{source}_api_keys")))
    for secret in secrets:
        if len(secret) >= 6:
            cleaned = cleaned.replace(secret, "[clave oculta]")
    cleaned = re.sub(r"AIza[0-9A-Za-z\-_]{10,}", "[clave oculta]", cleaned)
    return cleaned


def _test_pixabay_connection(pixabay_key: str) -> Tuple[bool, str]:
    """Verify a Pixabay API key. The key travels in the URL, so never log errors."""
    try:
        response = requests.get(
            PIXABAY_TEST_URL,
            params={"key": pixabay_key, "q": "desert", "per_page": 3},
            timeout=KEY_TEST_TIMEOUT_SECONDS,
        )
    except requests.Timeout:
        return False, "No respondió a tiempo. Revisa tu conexión a internet."
    except requests.ConnectionError:
        return False, "No hay conexión a internet o no se pudo llegar a Pixabay."
    except requests.RequestException as exc:
        return False, f"Error de conexión con Pixabay ({type(exc).__name__})."

    if response.status_code == 200:
        return True, ""
    if response.status_code in (400, 401, 403):
        return False, "La clave de Pixabay no es válida. Revísala y vuelve a copiarla."
    if response.status_code == 429:
        return False, "Pixabay alcanzó su límite temporal de consultas. Intenta en unos minutos."
    return False, f"Pixabay respondió con código {response.status_code}."


def _explain_gemini_test_failure(raw_message: str) -> str:
    """Translate a Gemini connection test failure into simple Spanish."""
    lower = (raw_message or "").lower()
    if any(
        marker in lower
        for marker in (
            "timed out",
            "timeout",
            "connection",
            "getaddrinfo",
            "name resolution",
            "network",
            "unreachable",
        )
    ):
        return "No se pudo conectar con Gemini. Revisa tu conexión a internet."
    if any(
        marker in lower
        for marker in ("429", "quota", "resource_exhausted", "rate limit")
    ):
        return "El límite gratuito diario de Gemini se agotó por hoy. Intenta mañana."
    if any(
        marker in lower
        for marker in ("api_key_invalid", "invalid api key", "api key not valid", "401", "403")
    ):
        return "La clave de Gemini no es válida. Revísala y vuelve a copiarla."
    return "Gemini no respondió correctamente. Verifica la clave e intenta de nuevo."


def _test_gemini_key(gemini_key: str) -> Tuple[bool, str]:
    """Test a Gemini key, keeping the previous one if it does not work."""
    previous = {k: config.app.get(k, _MISSING) for k in ("llm_provider", "gemini_api_key")}
    config.app["llm_provider"] = "gemini"
    config.app["gemini_api_key"] = gemini_key
    ok, raw_error, _ = llm.test_connection()
    if ok:
        return True, ""
    for name, value in previous.items():
        if value is _MISSING:
            config.app.pop(name, None)
        else:
            config.app[name] = value
    return False, _explain_gemini_test_failure(raw_error)


def _validate_and_save_keys(gemini_key: str, pixabay_key: str) -> Tuple[bool, str]:
    """Test each key on its own and save the ones that work.

    Una casilla vacía conserva la clave ya guardada, si existe.
    """
    clean_gemini = gemini_key.strip()
    clean_pixabay = pixabay_key.strip()
    notes: List[str] = []
    failed = False

    if clean_gemini:
        ok, error = _test_gemini_key(clean_gemini)
        failed = failed or not ok
        notes.append("**Gemini:** funciona y quedó guardada." if ok else f"**Gemini:** {error}")
        if ok:
            config.save_config()
    elif not _saved_gemini_key():
        failed = True
        notes.append("**Gemini:** falta la clave.")

    if clean_pixabay:
        ok, error = _test_pixabay_connection(clean_pixabay)
        failed = failed or not ok
        notes.append("**Pixabay:** funciona y quedó guardada." if ok else f"**Pixabay:** {error}")
        if ok:
            config.app["pixabay_api_keys"] = [clean_pixabay]
            # La aplicación completa también usará esta fuente.
            config.app["video_source"] = "pixabay"
            config.ui["video_aspect_pixabay"] = "9:16"
            config.save_config()
    elif not _video_source():
        failed = True
        notes.append("**Pixabay:** falta la clave.")

    return not failed, "\n\n".join(notes)


@st.cache_resource
def get_job_registry() -> Dict[str, Any]:
    """Return the process-wide generation registry protected by a threading Lock."""
    return {
        "lock": threading.Lock(),
        "is_running": False,
        "task_id": None,
        "topic": "",
        "duration_key": "",
        "voice_name": "",
        "stage_hint": "",
        "started_at": 0.0,
        "finished": False,
        "success": False,
        "error_category": None,
        "technical_error": "",
        "result": None,
    }


def _build_script_prompt(
    min_words: int,
    max_words: int,
    previous_script: Optional[str] = None,
    actual_words: Optional[int] = None,
) -> str:
    """Build the Spanish narration prompt with strict Peruvian tone and word-count rules."""
    base_rules = (
        "Escribe un guion para narrar en voz alta en español neutro peruano, claro, "
        "cercano y fácil de entender.\n"
        "Reglas obligatorias:\n"
        "1. Empieza en la primera frase con un gancho que despierte curiosidad de inmediato.\n"
        "2. Usa solo datos verídicos y comprobables; NO inventes cifras, porcentajes ni fechas.\n"
        "3. Escribe todos los números con palabras (por ejemplo: 'tres', 'treinta', 'mil').\n"
        "4. NO pongas títulos, subtítulos, listas numeradas, viñetas, asteriscos ni emojis.\n"
        "5. Entrega únicamente el texto seguido para ser leído por la voz.\n"
        "6. Termina con un cierre amable invitando a seguir la cuenta para ver más videos.\n"
        f"7. Extensión estricta: entre {min_words} y {max_words} palabras en total."
    )
    if previous_script is None or actual_words is None:
        return base_rules

    direction = "demasiado largo" if actual_words > max_words else "demasiado corto"
    return (
        f"{base_rules}\n\n"
        f"El borrador anterior tiene {actual_words} palabras y quedó {direction}. "
        f"Reescríbelo manteniendo la idea y todas las reglas, pero ajústalo estrictamente "
        f"para que tenga entre {min_words} y {max_words} palabras.\n"
        f"Borrador anterior:\n{previous_script}"
    )


def _is_word_count_acceptable(word_count: int, min_words: int, max_words: int) -> bool:
    """Check whether word count stays within +15% above max and -25% below min."""
    min_allowed = min_words * 0.75
    max_allowed = max_words * 1.15
    return min_allowed <= word_count <= max_allowed


def _generate_validated_script(
    topic: str,
    min_words: int,
    max_words: int,
) -> Tuple[Optional[str], str]:
    """Generate a script and retry up to 2 times if word count is outside tolerance."""
    previous_script: Optional[str] = None
    actual_words: Optional[int] = None
    last_valid_script: Optional[str] = None

    for attempt in range(MAX_SCRIPT_RETRIES + 1):
        prompt = _build_script_prompt(
            min_words=min_words,
            max_words=max_words,
            previous_script=previous_script,
            actual_words=actual_words,
        )
        script = llm.generate_script(
            video_subject=topic,
            language="español",
            paragraph_number=1,
            video_script_prompt=prompt,
        )
        if not script or script.startswith("Error:"):
            if script and script.startswith("Error:"):
                return None, script
            ok_test, diagnostic_msg, _ = llm.test_connection()
            detail = (
                "No se obtuvo respuesta del modelo al generar el guion."
                if ok_test
                else diagnostic_msg
            )
            return None, detail

        cleaned_script = script.strip()
        word_count = len(cleaned_script.split())
        last_valid_script = cleaned_script
        LOGGER.info(
            "Guion generado (intento %d): %d palabras (objetivo %d-%d).",
            attempt + 1,
            word_count,
            min_words,
            max_words,
        )
        if _is_word_count_acceptable(word_count, min_words, max_words):
            return cleaned_script, ""

        previous_script = cleaned_script
        actual_words = word_count

    return last_valid_script, ""


def _sanitize_topic_filename(topic: str) -> str:
    """Sanitize a video topic for safe Windows filenames up to 60 characters."""
    cleaned = WINDOWS_INVALID_CHARS_RE.sub(" ", topic)
    cleaned = " ".join(cleaned.split()).strip(" .")
    if len(cleaned) > MAX_FILENAME_TOPIC_LENGTH:
        cleaned = cleaned[:MAX_FILENAME_TOPIC_LENGTH].rstrip(" .")
    if not cleaned:
        return "video"
    if cleaned.upper() in WINDOWS_RESERVED_NAMES:
        cleaned = f"{cleaned}_video"
    return cleaned


def _reserve_unique_output_paths(
    directory: Path,
    base_stem: str,
) -> Tuple[Path, Path]:
    """Return non-existing .mp4 and .txt paths inside directory without overwriting."""
    directory.mkdir(parents=True, exist_ok=True)
    candidate_stem = base_stem
    counter = 2
    while True:
        mp4_path = directory / f"{candidate_stem}.mp4"
        txt_path = directory / f"{candidate_stem}.txt"
        if not mp4_path.exists() and not txt_path.exists():
            return mp4_path, txt_path
        candidate_stem = f"{base_stem} ({counter})"
        counter += 1


def _format_publish_text(metadata: Dict[str, Any]) -> str:
    """Format social title, caption, and hashtags into copy-ready text."""
    title = str(metadata.get("title") or "").strip()
    caption = str(metadata.get("caption") or "").strip()
    raw_hashtags = metadata.get("hashtags") or []
    hashtags = " ".join(str(tag).strip() for tag in raw_hashtags if str(tag).strip())
    sections = [part for part in (title, caption, hashtags) if part]
    return "\n\n".join(sections)


def _export_ready_files(
    source_video_path: str,
    topic: str,
    script: str,
) -> Dict[str, Any]:
    """Copy the rendered MP4 to 'Videos listos' and write its UTF-8 TikTok text."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H%M")
    safe_topic = _sanitize_topic_filename(topic)
    base_stem = f"{timestamp} - {safe_topic}"
    dest_mp4, dest_txt = _reserve_unique_output_paths(READY_VIDEOS_DIR, base_stem)

    # Mismo volumen y mismo control que los videos del bot; si no cumple, no se entrega
    trabajo = dest_mp4.with_suffix(".revision.mp4")
    try:
        shutil.copy2(source_video_path, trabajo)
        sonido.normalizar_archivo(trabajo)
        errores, _ = calidad.revisar(trabajo)
        if errores:
            raise RuntimeError("El video no pasó el control de calidad: " + "; ".join(errores))
        os.replace(trabajo, dest_mp4)
    finally:
        trabajo.unlink(missing_ok=True)

    metadata = llm.generate_social_metadata(
        video_subject=topic,
        video_script=script,
        language="español",
        platform="tiktok",
    )
    publish_text = _format_publish_text(metadata)
    dest_txt.write_text(publish_text, encoding="utf-8")

    return {
        "video_path": str(dest_mp4),
        "txt_path": str(dest_txt),
        "filename": dest_mp4.name,
        "publish_text": publish_text,
        "metadata": metadata,
        "script": script,
    }


def _classify_error(raw_error: str, failed_stage: str = "") -> str:
    """Classify a technical error into a simple user-facing error category."""
    text = f"{failed_stage} {raw_error}".lower()
    if any(
        marker in text
        for marker in (
            "timed out",
            "timeout",
            "connection",
            "name resolution",
            "getaddrinfo",
            "network is unreachable",
            "max retries exceeded",
            "remotedisconnected",
            "proxy",
            "ssl",
        )
    ):
        return "no_internet"
    if any(
        marker in text
        for marker in (
            "429",
            "quota",
            "resource_exhausted",
            "rate limit",
            "too many requests",
            "当日额度",
        )
    ):
        return "gemini_quota"
    if any(
        marker in text
        for marker in (
            "401",
            "403",
            "api_key_invalid",
            "invalid api key",
            "api key not valid",
            "unauthorized",
            "authentication",
            "permission_denied",
            "api_key is not set",
            "api_keys is not set",
        )
    ):
        return "invalid_key"
    if failed_stage == "materials" or any(
        marker in text
        for marker in (
            "failed to prepare video materials",
            "no videos",
            "materials",
        )
    ):
        return "no_videos"
    return "other"


def _build_video_params(topic: str, script: str, voice_name: str) -> VideoParams:
    """Create the fixed VideoParams configuration for vertical TikTok videos."""
    return VideoParams(
        video_subject=topic,
        video_script=script,
        video_language="es-ES",
        video_aspect="9:16",
        video_source=_video_source() or "pixabay",
        video_fit_mode="cover",
        video_clip_duration=4,
        match_materials_to_script=True,
        voice_name=voice_name,
        voice_rate=1.0,
        subtitle_enabled=True,
        subtitle_position="custom",
        custom_position=64.0,
        font_name="BeVietnamPro-Bold.ttf",
        font_size=76,
        stroke_color="#000000",
        stroke_width=4.0,
        bgm_type="",
        video_count=1,
        n_threads=4,
        paragraph_number=1,
    )


def _finish_job_failure(
    registry: Dict[str, Any],
    raw_error: str,
    failed_stage: str = "",
) -> None:
    """Record a failed generation attempt in the shared registry."""
    category = _classify_error(raw_error, failed_stage=failed_stage)
    safe_detail = _sanitize_error_text(raw_error)
    if failed_stage:
        safe_detail = f"Etapa: {failed_stage} | {safe_detail}"
    with registry["lock"]:
        registry["is_running"] = False
        registry["finished"] = True
        registry["success"] = False
        registry["error_category"] = category
        registry["technical_error"] = safe_detail
        registry["result"] = None


def _run_video_pipeline(
    registry: Dict[str, Any],
    task_id: str,
    topic: str,
    duration_key: str,
    voice_name: str,
) -> None:
    """Execute script generation, video rendering, and file export in a worker thread."""
    try:
        if str(config.app.get("llm_provider") or "").lower() != "gemini":
            config.app["llm_provider"] = "gemini"

        duration_cfg = DURATION_OPTIONS[duration_key]
        script, script_error = _generate_validated_script(
            topic=topic,
            min_words=int(duration_cfg["min_words"]),
            max_words=int(duration_cfg["max_words"]),
        )
        if not script:
            _finish_job_failure(registry, script_error or "No se pudo crear el guion.", "script")
            return

        with registry["lock"]:
            registry["stage_hint"] = "pipeline"

        params = _build_video_params(topic=topic, script=script, voice_name=voice_name)
        task_result = task.start(task_id, params, stop_at="video")
        task_snapshot = state.state.get_task(task_id) or {}

        videos = []
        if isinstance(task_result, dict):
            videos = task_result.get("videos") or []

        failed_state = task_snapshot.get("state") == const.TASK_STATE_FAILED
        error_msg = ""
        if isinstance(task_result, dict) and task_result.get("error"):
            error_msg = str(task_result["error"])
        elif task_snapshot.get("error"):
            error_msg = str(task_snapshot["error"])

        if failed_state or error_msg or not videos:
            failed_stage = str(task_snapshot.get("failed_stage") or "video")
            _finish_job_failure(
                registry,
                error_msg or "No se pudo completar la creación del video.",
                failed_stage=failed_stage,
            )
            return

        source_video = str(videos[0])
        if not Path(source_video).is_file():
            _finish_job_failure(
                registry,
                "El archivo de video generado no se encontró en disco.",
                failed_stage="video",
            )
            return

        exported = _export_ready_files(
            source_video_path=source_video,
            topic=topic,
            script=script,
        )
        with registry["lock"]:
            registry["is_running"] = False
            registry["finished"] = True
            registry["success"] = True
            registry["error_category"] = None
            registry["technical_error"] = ""
            registry["result"] = exported
        LOGGER.info("Video creado correctamente: %s", exported["filename"])
    except Exception as exc:
        LOGGER.exception("Error inesperado al generar video: %s", type(exc).__name__)
        _finish_job_failure(registry, f"{type(exc).__name__}: {exc}", failed_stage="pipeline")


def _start_background_job(topic: str, duration_key: str, voice_label: str) -> bool:
    """Start a daemon worker thread if no generation job is currently running."""
    registry = get_job_registry()
    task_id = str(uuid.uuid4())
    voice_name = VOICE_OPTIONS[voice_label]

    with registry["lock"]:
        if registry["is_running"]:
            return False
        registry["is_running"] = True
        registry["task_id"] = task_id
        registry["topic"] = topic
        registry["duration_key"] = duration_key
        registry["voice_name"] = voice_name
        registry["stage_hint"] = "script"
        registry["started_at"] = time.time()
        registry["finished"] = False
        registry["success"] = False
        registry["error_category"] = None
        registry["technical_error"] = ""
        registry["result"] = None

    worker = threading.Thread(
        target=_run_video_pipeline,
        args=(registry, task_id, topic, duration_key, voice_name),
        daemon=True,
        name="modo-facil-video",
    )
    worker.start()
    return True


def _open_in_explorer(file_path: str) -> None:
    """Open Windows Explorer highlighting the generated video file without shell."""
    normalized = os.path.normpath(str(file_path))
    try:
        subprocess.Popen(["explorer", "/select,", normalized])
    except OSError as exc:
        LOGGER.warning("No se pudo abrir el explorador: %s", type(exc).__name__)
        st.session_state["explorer_error"] = (
            f"No se pudo abrir la carpeta automáticamente. Tu video está en: {normalized}"
        )


def _on_select_example(example_text: str) -> None:
    """Callback to populate the topic input before widget instantiation."""
    st.session_state["topic_input"] = example_text


def _on_create_another() -> None:
    """Callback to clear the current job result and reset the topic box."""
    registry = get_job_registry()
    with registry["lock"]:
        if registry["is_running"]:
            return
        registry["finished"] = False
        registry["success"] = False
        registry["error_category"] = None
        registry["technical_error"] = ""
        registry["result"] = None
        registry["task_id"] = None
    st.session_state["topic_input"] = ""
    st.session_state.pop("explorer_error", None)


def _on_retry_same_topic() -> None:
    """Callback to return to the form while preserving the user's idea."""
    registry = get_job_registry()
    with registry["lock"]:
        if registry["is_running"]:
            return
        saved_topic = registry["topic"]
        registry["finished"] = False
        registry["success"] = False
        registry["error_category"] = None
        registry["technical_error"] = ""
        registry["result"] = None
        registry["task_id"] = None
    if saved_topic:
        st.session_state["topic_input"] = saved_topic
    st.session_state.pop("explorer_error", None)


def _on_open_key_setup() -> None:
    """Callback to switch to the key setup screen when an API key fails."""
    registry = get_job_registry()
    with registry["lock"]:
        if registry["is_running"]:
            return
        saved_topic = registry["topic"]
        registry["finished"] = False
        registry["success"] = False
        registry["error_category"] = None
        registry["technical_error"] = ""
        registry["result"] = None
        registry["task_id"] = None
    if saved_topic:
        st.session_state["topic_input"] = saved_topic
    st.session_state["force_key_setup"] = True


def _inject_accessible_styles() -> None:
    """Inject large-font, high-contrast CSS tailored for effortless readability."""
    st.markdown(
        """
        <style>
        html, body, [class*="css"] {
            font-size: 21px !important;
        }
        .stMarkdown p, .stMarkdown li, .stText, label, .stCaption {
            font-size: 21px !important;
            line-height: 1.5 !important;
        }
        h1 {
            font-size: 36px !important;
            font-weight: 800 !important;
            line-height: 1.2 !important;
        }
        h2, h3 {
            font-size: 26px !important;
            font-weight: 700 !important;
        }
        .stTextArea textarea, .stTextInput input {
            font-size: 21px !important;
            line-height: 1.45 !important;
            border: 2px solid #475569 !important;
            border-radius: 10px !important;
            padding: 12px !important;
        }
        .stRadio label, .stRadio div[role="radiogroup"] label p {
            font-size: 21px !important;
            font-weight: 600 !important;
        }
        .stButton > button {
            min-height: 3.3rem !important;
            font-size: 21px !important;
            font-weight: 700 !important;
            border-radius: 12px !important;
            padding: 0.65rem 1.2rem !important;
            border: 2px solid #334155 !important;
        }
        .stButton > button[kind="primary"] {
            min-height: 4rem !important;
            font-size: 24px !important;
            background-color: #0B57D0 !important;
            color: #FFFFFF !important;
            border: 2px solid #0842A0 !important;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #0842A0 !important;
            color: #FFFFFF !important;
        }
        div[data-testid="stExpander"] summary p {
            font-size: 21px !important;
            font-weight: 700 !important;
        }
        div[data-testid="stAlert"] p {
            font-size: 21px !important;
            line-height: 1.45 !important;
        }
        .status-card {
            border: 2px solid #0B57D0;
            border-radius: 14px;
            padding: 22px;
            margin: 14px 0;
            background-color: rgba(11, 87, 208, 0.08);
        }
        .status-step {
            font-size: 28px;
            font-weight: 800;
            margin-bottom: 8px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_setup_screen() -> None:
    """Render the one-time API key setup screen."""
    st.title("Configuración inicial (solo una vez)")
    st.write(
        "Antes de crear tu primer video, necesitas pegar dos claves gratuitas. "
        "Solo se hace una vez y quedan guardadas en esta computadora."
    )

    st.markdown(
        f"""
        **1. Clave de Gemini (para escribir el guion):**
        1. Entra a [{GEMINI_API_URL}]({GEMINI_API_URL})
        2. Inicia sesión con tu cuenta de Google.
        3. Toca **Crear clave de API**, cópiala y pégala abajo.

        **2. Clave de Pixabay (para buscar los videos de fondo):**
        1. Entra a [{PIXABAY_API_URL}]({PIXABAY_API_URL})
        2. Inicia sesión o crea una cuenta gratuita, y vuelve a esa misma página.
        3. Baja hasta **Parameters**. Tu clave aparece en la fila **key**: cópiala y pégala abajo.
        """
    )

    gemini_input = st.text_input(
        "Clave de Gemini",
        type="password",
        key="setup_gemini_key",
        placeholder="Ya está guardada" if _saved_gemini_key() else "Pega aquí tu clave de Gemini",
    )
    pixabay_input = st.text_input(
        "Clave de Pixabay",
        type="password",
        key="setup_pixabay_key",
        placeholder="Ya está guardada" if _video_source() else "Pega aquí tu clave de Pixabay",
    )

    if st.button("Guardar y comprobar", type="primary", use_container_width=True):
        with st.spinner("Comprobando las claves..."):
            ok, message = _validate_and_save_keys(gemini_input, pixabay_input)
        if ok:
            st.session_state["force_key_setup"] = False
            st.success("¡Listo! Las dos claves funcionan bien.")
            st.rerun()
        else:
            st.error(message)


def _resolve_friendly_stage(
    stage_hint: str,
    task_snapshot: Optional[Dict[str, Any]],
) -> Tuple[str, int]:
    """Map MoneyPrinterTurbo internal progress/stage to a friendly Spanish step."""
    if stage_hint == "script" or not task_snapshot:
        return "Escribiendo el guion", 10

    progress = int(float(task_snapshot.get("progress") or 5))
    activity = task_snapshot.get("generation_activity")
    phase = ""
    if isinstance(activity, dict):
        phase = str(activity.get("pipeline_phase") or "")

    if phase in ("preparing", "script") or progress < 15:
        return "Escribiendo el guion", max(10, progress)
    if phase in ("audio", "subtitle") or (20 <= progress < 40):
        return "Grabando la voz", max(25, progress)
    if phase in ("terms", "materials") or (15 <= progress < 20) or (40 <= progress < 50):
        return "Buscando videos", max(40, progress)
    return "Armando tu video", max(55, min(98, progress))


@st.fragment(run_every=2)
def _render_progress_fragment() -> None:
    """Poll the running task every 2 seconds and refresh the app when finished."""
    registry = get_job_registry()
    with registry["lock"]:
        is_running = bool(registry["is_running"])
        task_id = registry["task_id"]
        topic = registry["topic"]
        stage_hint = registry["stage_hint"]

    if not is_running:
        st.rerun(scope="app")
        return

    task_snapshot = state.state.get_task(task_id) if task_id else None
    step_label, progress_value = _resolve_friendly_stage(stage_hint, task_snapshot)

    st.title("Creando tu video")
    if topic:
        st.write(f"**Tu idea:** {topic}")

    st.markdown(
        f"""
        <div class="status-card">
            <div class="status-step">{step_label}...</div>
            <div>Avance aproximado: {progress_value}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.progress(max(5, min(99, progress_value)))
    st.warning("Puede tardar varios minutos. No cierres la ventana negra.")


def _render_result_screen(result: Dict[str, Any]) -> None:
    """Display the finished vertical video, publish text, script, and TikTok steps."""
    st.title("¡Tu video está listo!")
    st.success("Ya puedes verlo aquí, abrir la carpeta o copiar el texto para TikTok.")

    video_path = result["video_path"]
    _, col_video, _ = st.columns([1, 1.2, 1])
    with col_video:
        st.video(video_path)

    st.button(
        "Abrir la carpeta del video",
        type="primary",
        use_container_width=True,
        on_click=_open_in_explorer,
        args=(video_path,),
    )
    if st.session_state.get("explorer_error"):
        st.info(st.session_state["explorer_error"])

    st.subheader("Texto para publicar en TikTok")
    st.write("Toca el botón de copiar que aparece en la esquina superior derecha del recuadro:")
    st.code(result["publish_text"], language=None)

    with st.expander("Ver el guion completo"):
        st.info("Recuerda revisar los datos del guion antes de subir tu video.")
        st.write(result["script"])

    st.subheader("Cómo subirlo a TikTok")
    st.markdown(
        """
        1. Abre la aplicación de **TikTok** en tu celular o en la computadora.
        2. Toca el botón **+** (Subir) y elige este video de la carpeta **Videos listos**.
        3. Si quieres, agrega música de fondo directamente desde TikTok antes de publicar.
        4. Pega el texto que copiaste arriba en la descripción y toca **Publicar**.
        """
    )

    st.button(
        "Crear otro video",
        use_container_width=True,
        on_click=_on_create_another,
    )


def _friendly_error_message(category: Optional[str]) -> Tuple[str, str]:
    """Return a plain-Spanish heading and explanation for the error category."""
    messages: Dict[str, Tuple[str, str]] = {
        "no_internet": (
            "Parece que no hay internet",
            "No pudimos conectarnos para crear tu video. Revisa que el Wi-Fi o el cable "
            "de internet estén funcionando y vuelve a intentarlo.",
        ),
        "gemini_quota": (
            "Se alcanzó el límite gratuito por hoy",
            "El servicio gratuito que escribe los guiones ya llegó a su límite de hoy. "
            "Puedes volver a intentarlo mañana sin problema.",
        ),
        "invalid_key": (
            "Hay un problema con una de las claves",
            "Una de las claves guardadas (Gemini o Pixabay) dejó de funcionar o no es válida. "
            "Puedes volver a ingresarlas.",
        ),
        "no_videos": (
            "No encontramos videos para esa idea",
            "No aparecieron videos adecuados para ese tema. Prueba escribir tu idea con otras "
            "palabras más simples o elige uno de los ejemplos.",
        ),
    }
    return messages.get(
        category or "other",
        (
            "No se pudo terminar tu video esta vez",
            "Ocurrió un inconveniente inesperado mientras armábamos el video. Tu idea sigue "
            "guardada para que puedas intentarlo de nuevo.",
        ),
    )


def _render_error_screen(category: Optional[str], technical_error: str) -> None:
    """Display a simple error screen with retry button and hidden technical detail."""
    heading, explanation = _friendly_error_message(category)
    st.title("Hubo un problema")
    st.error(f"**{heading}**\n\n{explanation}")

    st.button(
        "Intentar de nuevo",
        type="primary",
        use_container_width=True,
        on_click=_on_retry_same_topic,
    )

    if category == "invalid_key":
        st.button(
            "Cambiar las claves",
            use_container_width=True,
            on_click=_on_open_key_setup,
        )

    with st.expander("Detalle técnico"):
        st.code(technical_error or "Sin detalle técnico registrado.", language=None)


def _render_main_form() -> None:
    """Render the single-screen video creation form."""
    st.title("Crea tu video para TikTok")
    st.write("Escribe tu idea, elige la duración y la voz, y toca el botón azul.")

    if "topic_input" not in st.session_state:
        st.session_state["topic_input"] = ""

    st.write("**¿Sin ideas? Toca un ejemplo:**")
    col_a, col_b = st.columns(2)
    for index, example in enumerate(EXAMPLE_TOPICS):
        target_col = col_a if index % 2 == 0 else col_b
        with target_col:
            st.button(
                example,
                key=f"example_btn_{index}",
                use_container_width=True,
                on_click=_on_select_example,
                args=(example,),
            )

    topic = st.text_area(
        "¿De qué quieres tu video?",
        key="topic_input",
        max_chars=MAX_TOPIC_LENGTH,
        height=130,
        placeholder="Ejemplo: 3 datos curiosos del desierto",
    )

    duration_key = st.radio(
        "¿Qué tan largo lo quieres?",
        options=list(DURATION_OPTIONS.keys()),
        horizontal=True,
        key="duration_choice",
    )

    voice_label = st.radio(
        "¿Qué voz prefieres?",
        options=list(VOICE_OPTIONS.keys()),
        index=1,  # Alex por defecto
        horizontal=True,
        key="voice_choice",
    )

    if st.button("Crear mi video", type="primary", use_container_width=True):
        clean_topic = topic.strip()
        if not clean_topic:
            st.warning("Primero escribe una idea para tu video o toca uno de los ejemplos.")
            return
        started = _start_background_job(
            topic=clean_topic,
            duration_key=duration_key,
            voice_label=voice_label,
        )
        if not started:
            st.info("Ya se está creando un video en este momento.")
        st.rerun()


def _list_recent_videos(limit: int = PREVIOUS_VIDEOS_LIMIT) -> List[Path]:
    """Return up to the 10 most recent MP4 files from 'Videos listos'."""
    if not READY_VIDEOS_DIR.is_dir():
        return []
    mp4_files = [path for path in READY_VIDEOS_DIR.iterdir() if path.is_file() and path.suffix.lower() == ".mp4"]
    mp4_files.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    return mp4_files[:limit]


def _render_previous_videos() -> None:
    """Render the collapsible list of up to 10 previously created videos."""
    with st.expander("Mis videos anteriores"):
        recent = _list_recent_videos(PREVIOUS_VIDEOS_LIMIT)
        if not recent:
            st.write("Todavía no hay videos guardados en tu carpeta.")
            return

        for idx, video_path in enumerate(recent):
            col_name, col_btn = st.columns([3, 1.4])
            with col_name:
                st.write(f"🎬 **{video_path.stem}**")
            with col_btn:
                st.button(
                    "Abrir carpeta",
                    key=f"prev_open_{idx}",
                    use_container_width=True,
                    on_click=_open_in_explorer,
                    args=(str(video_path),),
                )


def main() -> None:
    """Application entrypoint managing setup, generation, result, and history views."""
    st.set_page_config(
        page_title="Creador de Videos",
        page_icon="🎬",
        layout="centered",
    )
    _inject_accessible_styles()

    force_setup = bool(st.session_state.get("force_key_setup", False))
    if force_setup or not _has_required_keys():
        _render_setup_screen()
        return

    registry = get_job_registry()
    with registry["lock"]:
        is_running = bool(registry["is_running"])
        finished = bool(registry["finished"])
        success = bool(registry["success"])
        result = dict(registry["result"]) if isinstance(registry["result"], dict) else None
        error_category = registry["error_category"]
        technical_error = str(registry["technical_error"] or "")

    if is_running:
        _render_progress_fragment()
    elif finished and success and result is not None:
        _render_result_screen(result)
    elif finished and not success:
        _render_error_screen(error_category, technical_error)
    else:
        _render_main_form()

    st.divider()
    _render_previous_videos()


if __name__ == "__main__":
    main()
