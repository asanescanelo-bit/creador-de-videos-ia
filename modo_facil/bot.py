from collections import OrderedDict
import argparse
import ctypes
from dataclasses import dataclass
import getpass
import json
import logging
import os
from pathlib import Path
import queue
import secrets
import sys
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional, Set, Tuple
import uuid

import requests

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import nuevo  # noqa: E402
import pantalla  # noqa: E402

LOGGER = logging.getLogger("modo_facil.bot")

CONFIG_PATH = SCRIPT_DIR / "telegram.json"
DEFAULT_TELEGRAM_API_BASE = "https://api.telegram.org"

TELEGRAM_MAX_MESSAGE_LENGTH = 4096
TELEGRAM_MAX_VIDEO_BYTES = 50 * 1024 * 1024
GET_UPDATES_TIMEOUT_SECONDS = 50
GET_UPDATES_REQUEST_TIMEOUT = 65
DEFAULT_API_TIMEOUT = 20
VIDEO_UPLOAD_TIMEOUT = (20, 600)
VIDEO_UPLOAD_MAX_ATTEMPTS = 3

MAX_PENDING_QUEUE = 3
MAX_PENDING_IDEAS = 200
MAX_PAIRING_ATTEMPTS = 5
TOKEN_PROMPT_MAX_ATTEMPTS = 3
POLL_BACKOFF_MIN_SECONDS = 2
POLL_BACKOFF_MAX_SECONDS = 60
PROGRESS_POLL_INTERVAL_SECONDS = 5.0

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001



class TelegramError(Exception):
    """Base error raised by Telegram Bot API helpers without leaking token URLs."""


class TelegramNetworkError(TelegramError):
    """Transient network or server error communicating with Telegram."""


class TelegramUnauthorizedError(TelegramError):
    """Raised when Telegram rejects the bot token with HTTP 401."""


class TelegramConflictError(TelegramError):
    """Raised when another instance is polling the same bot token (HTTP 409)."""


class TelegramRateLimitError(TelegramError):
    """Raised when Telegram responds with HTTP 429 and retry_after."""

    def __init__(self, retry_after: int, message: str) -> None:
        super().__init__(message)
        self.retry_after = max(1, retry_after)


class TelegramApiError(TelegramError):
    """Non-retryable Telegram Bot API error response."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass
class VideoJob:
    """Queued video generation request for a single Telegram chat."""

    task_id: str
    chat_id: int
    topic: str
    trabajo: str  # carpeta del video: al reintentar se retoma donde quedó
    origen: Optional[str] = None  # video del que parte un cambio
    cambio: Optional[str] = None
    status_message_id: Optional[int] = None


class BotState:
    """Explicit runtime state shared safely between polling and worker threads."""

    def __init__(self, config_data: Dict[str, Any], pairing_code: Optional[str]) -> None:
        self.config = config_data
        self.config_lock = threading.Lock()
        self.pairing_code = pairing_code
        self.failed_pairing_attempts = 0
        self.notified_unauthorized: Set[int] = set()
        self.pending_actions: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        self.job_queue: "queue.Queue[VideoJob]" = queue.Queue(maxsize=MAX_PENDING_QUEUE)
        self.queue_lock = threading.Lock()
        self.worker_busy = False
        self.stop_event = threading.Event()
        self.esperando_cambio: Dict[int, Dict[str, Any]] = {}


def _configure_console_and_logging() -> None:
    """Configure UTF-8 console output, logging format, and quiet urllib3 logs."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s",
            stream=sys.stdout,
        )
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)


def _set_windows_keep_awake(keep_awake: bool) -> None:
    """Prevent or restore Windows sleep mode while the bot is running."""
    if os.name != "nt" or not hasattr(ctypes, "windll"):
        return
    flags = (ES_CONTINUOUS | ES_SYSTEM_REQUIRED) if keep_awake else ES_CONTINUOUS
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
    except OSError as exc:
        LOGGER.warning("No se pudo ajustar el estado de suspensión: %s", type(exc).__name__)


def _normalize_config(raw_data: Any) -> Dict[str, Any]:
    """Validate and normalize loaded telegram.json content."""
    if not isinstance(raw_data, dict):
        return {"token": "", "autorizados": []}

    token = str(raw_data.get("token") or "").strip()
    autorizados: List[int] = []
    seen_ids: Set[int] = set()
    for item in raw_data.get("autorizados") or []:
        if isinstance(item, bool):
            continue
        try:
            chat_id = int(item)
        except (TypeError, ValueError):
            continue
        if chat_id not in seen_ids:
            seen_ids.add(chat_id)
            autorizados.append(chat_id)

    return {"token": token, "autorizados": autorizados}


def load_config(config_path: Path = CONFIG_PATH) -> Dict[str, Any]:
    """Load telegram.json from disk, returning clean defaults if missing."""
    if not config_path.is_file():
        return {"token": "", "autorizados": []}
    try:
        raw_text = config_path.read_text(encoding="utf-8")
        return _normalize_config(json.loads(raw_text))
    except (OSError, ValueError) as exc:
        LOGGER.warning(
            "No se pudo leer telegram.json (%s). Se usarán valores vacíos.",
            type(exc).__name__,
        )
        return {"token": "", "autorizados": []}


def save_config(config_data: Dict[str, Any], config_path: Path = CONFIG_PATH) -> None:
    """Atomically write telegram.json using a temporary file and os.replace."""
    normalized = _normalize_config(config_data)
    config_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(config_path.parent),
            prefix=".telegram_",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            json.dump(normalized, tmp_file, ensure_ascii=False, indent=2)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(str(tmp_path), str(config_path))
    except OSError as exc:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise TelegramError(f"No se pudo guardar telegram.json ({type(exc).__name__}).") from None


def _get_api_base() -> str:
    """Return the configured Telegram Bot API base URL without trailing slash."""
    raw = os.environ.get("TELEGRAM_API_BASE", DEFAULT_TELEGRAM_API_BASE).strip()
    return (raw or DEFAULT_TELEGRAM_API_BASE).rstrip("/")


def _redact_secret(text: str, secret: str) -> str:
    """Remove the bot token from any diagnostic string."""
    cleaned = str(text or "")
    if secret and len(secret) >= 6:
        cleaned = cleaned.replace(secret, "[token oculto]")
    return cleaned


def api(
    method: str,
    token: str,
    *,
    json_body: Optional[Dict[str, Any]] = None,
    data: Optional[Dict[str, Any]] = None,
    files: Optional[Dict[str, Any]] = None,
    timeout: Any = DEFAULT_API_TIMEOUT,
    session: Optional[requests.Session] = None,
) -> Any:
    """Call a Telegram Bot API method without ever propagating request URLs or tokens."""
    url = f"{_get_api_base()}/bot{token}/{method}"
    client = session if session is not None else requests
    try:
        response = client.post(
            url,
            json=json_body,
            data=data,
            files=files,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise TelegramNetworkError(
            f"Error de red en {method}: {type(exc).__name__}"
        ) from None

    try:
        payload = response.json()
    except ValueError:
        payload = {}

    if response.status_code == 401:
        raise TelegramUnauthorizedError(f"Token rechazado (401) en {method}.")
    if response.status_code == 409:
        raise TelegramConflictError(
            f"Conflicto (409) en {method}: hay otra copia del bot ejecutándose."
        )
    if response.status_code == 429:
        params = payload.get("parameters") if isinstance(payload, dict) else {}
        retry_after = 5
        if isinstance(params, dict) and params.get("retry_after") is not None:
            try:
                retry_after = int(params["retry_after"])
            except (TypeError, ValueError):
                retry_after = 5
        raise TelegramRateLimitError(
            retry_after=retry_after,
            message=f"Límite temporal de Telegram (429) en {method}.",
        )
    if response.status_code >= 500:
        raise TelegramNetworkError(
            f"Error temporal del servidor de Telegram ({response.status_code}) en {method}."
        )

    ok_flag = isinstance(payload, dict) and bool(payload.get("ok"))
    if not response.ok or not ok_flag:
        raw_desc = payload.get("description") if isinstance(payload, dict) else ""
        safe_desc = _redact_secret(str(raw_desc or "sin detalle"), token)
        raise TelegramApiError(
            status_code=response.status_code,
            message=f"Error en {method} ({response.status_code}): {safe_desc}",
        )

    return payload.get("result")


def _split_message_text(
    text: str,
    limit: int = TELEGRAM_MAX_MESSAGE_LENGTH,
) -> List[str]:
    """Split a message into chunks of at most limit characters."""
    content = str(text or "")
    if not content:
        return []
    if len(content) <= limit:
        return [content]

    chunks: List[str] = []
    remaining = content
    while len(remaining) > limit:
        cut = remaining.rfind("\n", 0, limit + 1)
        if cut < limit // 2:
            cut = remaining.rfind(" ", 0, limit + 1)
        if cut <= 0:
            cut = limit
        part = remaining[:cut].rstrip()
        if part:
            chunks.append(part)
        remaining = remaining[cut:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


def send_text(
    token: str,
    chat_id: int,
    text: str,
    *,
    reply_markup: Optional[Dict[str, Any]] = None,
    session: Optional[requests.Session] = None,
) -> Optional[int]:
    """Send a plain-text Telegram message, splitting automatically if > 4096 chars."""
    chunks = _split_message_text(text)
    last_message_id: Optional[int] = None
    for index, chunk in enumerate(chunks):
        body: Dict[str, Any] = {"chat_id": chat_id, "text": chunk}
        if reply_markup is not None and index == len(chunks) - 1:
            body["reply_markup"] = reply_markup
        result = api("sendMessage", token, json_body=body, session=session)
        if isinstance(result, dict) and result.get("message_id") is not None:
            last_message_id = int(result["message_id"])
    return last_message_id


def safe_edit_text(
    token: str,
    chat_id: int,
    message_id: int,
    text: str,
    *,
    reply_markup: Optional[Dict[str, Any]] = None,
    session: Optional[requests.Session] = None,
) -> None:
    """Edit a Telegram message without interrupting the caller on API errors."""
    truncated = text[:TELEGRAM_MAX_MESSAGE_LENGTH]
    body: Dict[str, Any] = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": truncated,
    }
    if reply_markup is not None:
        body["reply_markup"] = reply_markup
    try:
        api("editMessageText", token, json_body=body, session=session)
    except TelegramError as exc:
        LOGGER.warning("No se pudo editar mensaje en chat %s: %s", chat_id, exc)


def safe_clear_keyboard(
    token: str,
    chat_id: int,
    message_id: int,
    *,
    session: Optional[requests.Session] = None,
) -> None:
    """Remove an inline keyboard without interrupting the caller on API errors."""
    body: Dict[str, Any] = {
        "chat_id": chat_id,
        "message_id": message_id,
        "reply_markup": {"inline_keyboard": []},
    }
    try:
        api("editMessageReplyMarkup", token, json_body=body, session=session)
    except TelegramError as exc:
        LOGGER.debug("No se pudo quitar teclado en chat %s: %s", chat_id, exc)


def safe_answer_callback(
    token: str,
    callback_query_id: str,
    *,
    text: str = "",
    session: Optional[requests.Session] = None,
) -> None:
    """Always answer a Telegram callback query safely."""
    body: Dict[str, Any] = {"callback_query_id": callback_query_id}
    if text:
        body["text"] = text[:200]
    try:
        api("answerCallbackQuery", token, json_body=body, session=session)
    except TelegramError as exc:
        LOGGER.warning("No se pudo responder callback_query: %s", exc)


def send_video_with_retry(
    token: str,
    chat_id: int,
    video_path: Path,
    caption: str,
    *,
    session: Optional[requests.Session] = None,
) -> None:
    """Upload a vertical MP4 via multipart sendVideo with up to 3 attempts on network errors."""
    data = {
        "chat_id": str(chat_id),
        "caption": caption,
        "supports_streaming": "true",
        "width": "1080",
        "height": "1920",
    }
    for attempt in range(1, VIDEO_UPLOAD_MAX_ATTEMPTS + 1):
        try:
            with video_path.open("rb") as video_file:
                api(
                    "sendVideo",
                    token,
                    data=data,
                    files={"video": (video_path.name, video_file, "video/mp4")},
                    timeout=VIDEO_UPLOAD_TIMEOUT,
                    session=session,
                )
            return
        except TelegramRateLimitError as exc:
            if attempt >= VIDEO_UPLOAD_MAX_ATTEMPTS:
                raise
            LOGGER.warning("Límite temporal al subir video; esperando %d s.", exc.retry_after)
            time.sleep(exc.retry_after)
        except TelegramNetworkError as exc:
            if attempt >= VIDEO_UPLOAD_MAX_ATTEMPTS:
                raise
            wait_seconds = attempt * 3
            LOGGER.warning(
                "Fallo de red al subir video (intento %d/%d): %s. Reintentando en %d s.",
                attempt,
                VIDEO_UPLOAD_MAX_ATTEMPTS,
                exc,
                wait_seconds,
            )
            time.sleep(wait_seconds)


def is_authorized(state: BotState, chat_id: int) -> bool:
    """Return True if chat_id is in the authorized list."""
    with state.config_lock:
        return chat_id in state.config.get("autorizados", [])


def _authorize_chat(state: BotState, chat_id: int) -> None:
    """Add chat_id to autorizados, invalidate the pairing code, and save config."""
    with state.config_lock:
        autorizados = state.config.setdefault("autorizados", [])
        if chat_id not in autorizados:
            autorizados.append(chat_id)
        save_config(state.config)
    state.pairing_code = None
    state.notified_unauthorized.discard(chat_id)


def _send_help(token: str, chat_id: int, session: requests.Session) -> None:
    """Send a warm Peruvian-Spanish welcome and usage guide."""
    message = (
        "¡Hola! Qué gusto saludarte.\n\n"
        "Aquí puedes crear videos verticales para TikTok muy fácil.\n"
        "Solo escríbeme tu idea en un mensaje corto y yo hago el video por ti.\n\n"
        "Por ejemplo, prueba enviando:\n"
        "Por qué la comida peruana es la mejor del mundo\n\n"
        "Si escribes tu opinión, el video la defiende con datos."
    )
    send_text(token, chat_id, message, session=session)


def handle_unauthorized_message(
    state: BotState,
    token: str,
    chat_id: int,
    text: Optional[str],
    session: requests.Session,
) -> None:
    """Handle pairing code verification or reject unauthorized private chats."""
    if state.pairing_code is not None:
        candidate = (text or "").strip()
        is_match = secrets.compare_digest(
            candidate.encode("utf-8"),
            state.pairing_code.encode("utf-8"),
        )
        if is_match:
            _authorize_chat(state, chat_id)
            LOGGER.info("Chat privado %s autorizado correctamente.", chat_id)
            _send_help(token, chat_id, session)
            return

        # Telegram envía "/start" al abrir el chat: no es un intento de código.
        if len(candidate) != 6 or not candidate.isdigit():
            send_text(
                token,
                chat_id,
                "¡Hola! Este bot es privado. Para empezar, envíame el código de 6 números que te dio quien administra el bot.",
                session=session,
            )
            return

        state.failed_pairing_attempts += 1
        remaining = MAX_PAIRING_ATTEMPTS - state.failed_pairing_attempts
        LOGGER.warning(
            "Intento fallido de código desde chat %s (%d/%d).",
            chat_id,
            state.failed_pairing_attempts,
            MAX_PAIRING_ATTEMPTS,
        )
        if remaining <= 0:
            state.pairing_code = None
            state.notified_unauthorized.add(chat_id)
            LOGGER.warning(
                "Se alcanzó el máximo de %d intentos fallidos; código anulado hasta reiniciar.",
                MAX_PAIRING_ATTEMPTS,
            )
            send_text(token, chat_id, "Este bot es privado.", session=session)
            return

        send_text(
            token,
            chat_id,
            "Ese código no coincide. Revisa los 6 números e inténtalo otra vez.",
            session=session,
        )
        return

    if chat_id not in state.notified_unauthorized:
        state.notified_unauthorized.add(chat_id)
        send_text(token, chat_id, "Este bot es privado.", session=session)


def store_pending_action(state: BotState, payload: Dict[str, Any]) -> str:
    """Store a single-use inline button payload with a bounded capacity of 200 items."""
    while len(state.pending_actions) >= MAX_PENDING_IDEAS:
        state.pending_actions.popitem(last=False)
    action_id = secrets.token_hex(4)
    state.pending_actions[action_id] = payload
    return action_id


def pop_pending_action(state: BotState, action_id: str) -> Optional[Dict[str, Any]]:
    """Consume a stored inline button payload so it can only be used once."""
    return state.pending_actions.pop(action_id, None)


def _create_job_registry() -> Dict[str, Any]:
    """Shared state between the video process and the progress messages."""
    return {
        "lock": threading.Lock(),
        "is_running": True,
        "paso": "Empezando",
        "finished": False,
        "success": False,
        "aviso": None,
        "error_category": None,
        "technical_error": "",
        "result": None,
    }


def enqueue_video_job(
    state: BotState,
    token: str,
    chat_id: int,
    topic: str,
    session: requests.Session,
    trabajo: Optional[str] = None,
    origen: Optional[str] = None,
    cambio: Optional[str] = None,
) -> None:
    """Enqueue a video job (max 3 pending) and inform the user of their queue turn."""
    job = VideoJob(
        task_id=str(uuid.uuid4()),
        chat_id=chat_id,
        topic=topic,
        trabajo=trabajo or f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}",
        origen=origen,
        cambio=cambio,
    )
    pedido = f"Tu cambio: {cambio}" if cambio else f"Tu idea: {topic}"

    with state.queue_lock:
        if state.job_queue.full():
            send_text(
                token,
                chat_id,
                "Ya hay 3 videos en espera en este momento. Espera un poquito a que termine uno e inténtalo de nuevo.",
                session=session,
            )
            return

        ahead_count = (1 if state.worker_busy else 0) + state.job_queue.qsize()
        if ahead_count == 0:
            status_text = (
                f"{pedido}\n\n"
                + ("Empezando el cambio. Demora entre 1 y 20 minutos, según lo que pidas." if cambio else "Empezando. Suele tardar unos 20 minutos: investigo a fondo antes de escribir.")
                + " Puedes cerrar Telegram, te aviso cuando esté."
            )
        else:
            turn_number = ahead_count + 1
            status_text = (
                f"{pedido}\n\n"
                f"Tu video quedó anotado en la cola (turno {turn_number}). "
                "Cuando empiece a armarlo te aviso aquí mismo."
            )

        job.status_message_id = send_text(token, chat_id, status_text, session=session)
        state.job_queue.put_nowait(job)


def _poll_pipeline_progress(
    token: str,
    job: VideoJob,
    registry: Dict[str, Any],
    pipeline_thread: threading.Thread,
    stop_event: threading.Event,
    session: requests.Session,
) -> None:
    """Poll step every ~5 seconds and edit the status message only when stage changes."""
    last_stage: Optional[str] = None
    while pipeline_thread.is_alive() and not stop_event.is_set():
        with registry["lock"]:
            step_label = str(registry.get("paso") or "Empezando")

        if step_label != last_stage and job.status_message_id is not None:
            last_stage = step_label
            safe_edit_text(
                token,
                job.chat_id,
                job.status_message_id,
                f"Creando tu video sobre:\n{job.topic}\n\nPaso actual: {step_label}...",
                session=session,
            )
        pipeline_thread.join(timeout=PROGRESS_POLL_INTERVAL_SECONDS)


def _deliver_job_success(
    state: BotState,
    token: str,
    job: VideoJob,
    result: Dict[str, Any],
    session: requests.Session,
) -> None:
    """Deliver the finished video (or PC location if >50 MB), publish text, and tips."""
    video_path = Path(str(result["video_path"]))
    filename = str(result.get("filename") or video_path.name)
    publish_text = str(result.get("publish_text") or "").strip()

    if job.status_message_id is not None:
        safe_edit_text(
            token,
            job.chat_id,
            job.status_message_id,
            f"Tu video sobre:\n{job.topic}\n\n¡Ya quedó listo! Te lo estoy enviando...",
            session=session,
        )

    sent_over_telegram = False
    try:
        file_size = video_path.stat().st_size
    except OSError as exc:
        LOGGER.error("No se pudo leer tamaño del video %s: %s", filename, type(exc).__name__)
        file_size = TELEGRAM_MAX_VIDEO_BYTES + 1

    if file_size > TELEGRAM_MAX_VIDEO_BYTES:
        send_text(
            token,
            job.chat_id,
            (
                "Tu video ya está listo, pero pesa más de 50 MB y Telegram no deja enviarlo por aquí.\n\n"
                f"Quedó guardado en la computadora del bot con el nombre:\n{filename}"
            ),
            session=session,
        )
    else:
        try:
            send_video_with_retry(
                token,
                job.chat_id,
                video_path,
                "Tu video está listo",
                session=session,
            )
            sent_over_telegram = True
        except TelegramError as exc:
            LOGGER.error("No se pudo enviar el video por Telegram: %s", exc)
            send_text(
                token,
                job.chat_id,
                (
                    "Tu video ya está creado, pero hubo un problema de conexión al enviarlo por aquí.\n\n"
                    f"Quedó guardado en la computadora del bot con el nombre:\n{filename}"
                ),
                session=session,
            )

    if publish_text:
        send_text(token, job.chat_id, publish_text, session=session)
    avisos = str(result.get("avisos") or "").strip()
    if avisos:   # lo que el programa no pudo arreglar: mejor saberlo antes de subirlo
        send_text(token, job.chat_id, avisos[:3500], session=session)

    if sent_over_telegram:
        tips_text = (
            "Antes de subirlo a TikTok:\n"
            "- Revisa bien los datos antes de publicar.\n"
            "- Para guardarlo en tu galería, abre el video de arriba, toca los tres puntos y elige Guardar.\n"
            "- El mensaje anterior es el texto para pegar en TikTok: mantenlo presionado y toca Copiar."
        )
    else:
        tips_text = (
            "Antes de subirlo a TikTok:\n"
            "- Revisa bien los datos antes de publicar.\n"
            "- Pídele a quien administra el bot el archivo de arriba para pasarlo a tu celular.\n"
            "- El mensaje anterior es el texto para pegar en TikTok: mantenlo presionado y toca Copiar."
        )
    cambio_id = store_pending_action(
        state,
        {"kind": "cambio", "chat_id": job.chat_id, "topic": job.topic, "trabajo": job.trabajo},
    )
    keyboard = {"inline_keyboard": [[{"text": "Cambiar algo", "callback_data": f"c:{cambio_id}"}]]}
    send_text(token, job.chat_id, tips_text, reply_markup=keyboard, session=session)


def _deliver_job_failure(
    state: BotState,
    token: str,
    job: VideoJob,
    category: Optional[str],
    technical_error: str,
    session: requests.Session,
    aviso: Optional[str] = None,
) -> None:
    """Log technical error to console only and send friendly retry message to user."""
    LOGGER.error(
        "Falló video (chat=%s, categoría=%s): %s",
        job.chat_id,
        category or "other",
        technical_error or "Sin detalle técnico.",
    )

    if aviso:  # explicación que la persona sí puede resolver, por ejemplo pocas fuentes confiables
        friendly_text = f"No pude hacerlo así:\n{aviso}\n\nEscríbeme la idea con otras palabras o con más detalle."
    elif category == "invalid_key":
        friendly_text = (
            "Hubo un problema técnico para crear tu video en este momento.\n\n"
            "Avísale a quien administra el bot para que lo revise en la computadora."
        )
    else:
        heading, explanation = pantalla._friendly_error_message(category)
        friendly_text = f"{heading}\n\n{explanation}"

    retry_id = store_pending_action(
        state,
        {
            "kind": "retry",
            "chat_id": job.chat_id,
            "topic": job.topic,
            "trabajo": job.trabajo,
            "origen": job.origen,
            "cambio": job.cambio,
        },
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "Intentar de nuevo", "callback_data": f"r:{retry_id}"}]
        ]
    }
    if job.status_message_id is not None:
        safe_edit_text(
            token,
            job.chat_id,
            job.status_message_id,
            f"Tu idea: {job.topic}\n\nNo se pudo terminar esta vez.",
            session=session,
        )
    send_text(token, job.chat_id, friendly_text, reply_markup=None if aviso else keyboard, session=session)


def _execute_single_job(
    state: BotState,
    token: str,
    job: VideoJob,
    session: requests.Session,
) -> None:
    """Run one VideoJob with an isolated registry and send result or error."""
    registry = _create_job_registry()
    pipeline_thread = threading.Thread(
        target=nuevo.ejecutar,
        args=(registry, job.trabajo, job.cambio or job.topic, job.origen),
        daemon=True,
        name=f"bot-video-{job.task_id[:8]}",
    )
    pipeline_thread.start()
    _poll_pipeline_progress(
        token=token,
        job=job,
        registry=registry,
        pipeline_thread=pipeline_thread,
        stop_event=state.stop_event,
        session=session,
    )
    if state.stop_event.is_set() and pipeline_thread.is_alive():
        return
    pipeline_thread.join()

    with registry["lock"]:
        success = bool(registry.get("success"))
        result = dict(registry["result"]) if isinstance(registry.get("result"), dict) else None
        error_category = registry.get("error_category")
        technical_error = str(registry.get("technical_error") or "")
        aviso = registry.get("aviso")

    if success and result is not None:
        _deliver_job_success(state, token, job, result, session)
    else:
        _deliver_job_failure(state, token, job, error_category, technical_error, session, aviso)


def worker_loop(state: BotState, token: str) -> None:
    """Single background worker consuming queued VideoJob items sequentially."""
    with requests.Session() as session:
        while not state.stop_event.is_set():
            try:
                job = state.job_queue.get(timeout=1.0)
            except queue.Empty:
                continue

            with state.queue_lock:
                state.worker_busy = True
            try:
                _execute_single_job(state, token, job, session)
            except Exception as exc:
                LOGGER.exception(
                    "Error inesperado en el hilo trabajador: %s",
                    type(exc).__name__,
                )
            finally:
                with state.queue_lock:
                    state.worker_busy = False
                state.job_queue.task_done()


def _new_pairing_code(state: BotState) -> str:
    """Create a fresh single-use pairing code and reset the failed-attempt counter."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    state.failed_pairing_attempts = 0
    state.notified_unauthorized.clear()
    state.pairing_code = code
    return code


def _is_owner(state: BotState, chat_id: int) -> bool:
    """The first authorized chat belongs to the owner, the only one who can invite."""
    with state.config_lock:
        autorizados = state.config.get("autorizados", [])
        return bool(autorizados) and autorizados[0] == chat_id


def _handle_idea_text(
    state: BotState,
    token: str,
    chat_id: int,
    text: str,
    session: requests.Session,
) -> None:
    """Validate idea length and present a single confirmation button."""
    topic = text.strip()
    if not topic:
        send_text(
            token,
            chat_id,
            "Escríbeme una idea corta para tu video, por ejemplo: la historia de Miguel Grau.",
            session=session,
        )
        return

    if len(topic) > pantalla.MAX_TOPIC_LENGTH:
        send_text(
            token,
            chat_id,
            (
                f"Tu idea es un poco larga ({len(topic)} caracteres). "
                f"Por favor acórtala a máximo {pantalla.MAX_TOPIC_LENGTH} caracteres y envíamela otra vez."
            ),
            session=session,
        )
        return

    idea_id = store_pending_action(
        state,
        {"kind": "idea", "chat_id": chat_id, "topic": topic},
    )
    keyboard = {
        "inline_keyboard": [
            [{"text": "Crear mi video", "callback_data": f"d:{idea_id}"}],
        ]
    }
    send_text(
        token,
        chat_id,
        f"Tu idea: {topic}\n\nSi está bien, toca el botón. Si quieres cambiarla, escríbeme otra.",
        reply_markup=keyboard,
        session=session,
    )


def _handle_authorized_message(
    state: BotState,
    token: str,
    chat_id: int,
    message: Dict[str, Any],
    session: requests.Session,
) -> None:
    """Route an authorized private chat message by command or plain text idea."""
    if "text" not in message:
        send_text(token, chat_id, "Por ahora solo entiendo mensajes escritos.", session=session)
        return

    raw_text = str(message.get("text") or "").strip()
    lower_cmd = raw_text.split()[0].lower() if raw_text else ""
    base_cmd = lower_cmd.split("@")[0]

    if base_cmd in ("/start", "/ayuda"):
        state.esperando_cambio.pop(chat_id, None)
        _send_help(token, chat_id, session)
        return
    if base_cmd == "/invitar" and _is_owner(state, chat_id):
        code = _new_pairing_code(state)
        send_text(
            token,
            chat_id,
            f"Código para autorizar otro celular: {code}\n\n"
            "Sirve una sola vez. La otra persona debe abrir este bot y enviarlo.",
            session=session,
        )
        return
    if base_cmd.startswith("/"):
        _send_help(token, chat_id, session)
        return

    espera = state.esperando_cambio.pop(chat_id, None)
    if espera:
        enqueue_video_job(
            state, token, chat_id, espera["topic"], session, origen=espera["trabajo"], cambio=raw_text[:400]
        )
        return

    _handle_idea_text(state, token, chat_id, raw_text, session)


def _handle_callback_query(
    state: BotState,
    token: str,
    callback_query: Dict[str, Any],
    session: requests.Session,
) -> None:
    """Handle inline button presses safely with authorization and single-use checks."""
    callback_id = str(callback_query.get("id") or "")
    msg = callback_query.get("message")
    if not isinstance(msg, dict):
        if callback_id:
            safe_answer_callback(token, callback_id, session=session)
        return

    chat = msg.get("chat")
    if not isinstance(chat, dict) or chat.get("type") != "private":
        if callback_id:
            safe_answer_callback(token, callback_id, session=session)
        return

    raw_chat_id = chat.get("id")
    raw_message_id = msg.get("message_id")
    if raw_chat_id is None or raw_message_id is None:
        if callback_id:
            safe_answer_callback(token, callback_id, session=session)
        return

    chat_id = int(raw_chat_id)
    message_id = int(raw_message_id)

    if not is_authorized(state, chat_id):
        if callback_id:
            safe_answer_callback(token, callback_id, text="Este bot es privado.", session=session)
        return

    if callback_id:
        safe_answer_callback(token, callback_id, session=session)

    data = str(callback_query.get("data") or "")
    if data.startswith("d:"):
        idea_id = data.split(":", 1)[1]
        safe_clear_keyboard(token, chat_id, message_id, session=session)
        payload = pop_pending_action(state, idea_id)
        if not payload or payload.get("kind") != "idea" or payload.get("chat_id") != chat_id:
            send_text(
                token,
                chat_id,
                "Esa opción ya caducó o ya se usó. Envíame tu idea otra vez, por favor.",
                session=session,
            )
            return

        topic = str(payload["topic"])
        state.esperando_cambio.pop(chat_id, None)
        enqueue_video_job(state, token, chat_id, topic, session)
        return

    if data.startswith("r:"):
        retry_id = data.split(":", 1)[1]
        safe_clear_keyboard(token, chat_id, message_id, session=session)
        payload = pop_pending_action(state, retry_id)
        if not payload or payload.get("kind") != "retry" or payload.get("chat_id") != chat_id:
            send_text(
                token,
                chat_id,
                "Ese botón ya caducó o ya se usó. Envíame tu idea otra vez, por favor.",
                session=session,
            )
            return
        enqueue_video_job(
            state,
            token,
            chat_id,
            str(payload["topic"]),
            session,
            trabajo=payload["trabajo"],
            origen=payload["origen"],
            cambio=payload["cambio"],
        )
        return

    if data.startswith("c:"):
        payload = state.pending_actions.get(data.split(":", 1)[1])  # se puede usar varias veces
        if not payload or payload.get("kind") != "cambio" or payload.get("chat_id") != chat_id:
            send_text(token, chat_id, "Ese botón ya caducó. Envíame tu idea otra vez, por favor.", session=session)
            return
        state.esperando_cambio[chat_id] = payload
        send_text(
            token,
            chat_id,
            "¿Qué cambio quieres? Escríbelo con tus palabras.\n\n"
            "Por ejemplo:\n- otra música\n- otros colores\n- más corto\n- no digas lo de los premios",
            session=session,
        )


def process_update(
    state: BotState,
    token: str,
    update: Dict[str, Any],
    session: requests.Session,
) -> None:
    """Process one Telegram update, ignoring non-private chats."""
    if "callback_query" in update and isinstance(update["callback_query"], dict):
        _handle_callback_query(state, token, update["callback_query"], session)
        return

    message = update.get("message")
    if not isinstance(message, dict):
        return
    chat = message.get("chat")
    if not isinstance(chat, dict) or chat.get("type") != "private":
        return

    raw_chat_id = chat.get("id")
    if raw_chat_id is None:
        return
    chat_id = int(raw_chat_id)

    if is_authorized(state, chat_id):
        _handle_authorized_message(state, token, chat_id, message, session)
    else:
        handle_unauthorized_message(
            state,
            token,
            chat_id,
            message.get("text") if "text" in message else None,
            session,
        )


def _prompt_and_validate_token(session: requests.Session) -> Tuple[str, str]:
    """Prompt up to 3 times for a Telegram bot token via getpass and validate with getMe."""
    for attempt in range(1, TOKEN_PROMPT_MAX_ATTEMPTS + 1):
        entered = getpass.getpass(
            f"Pega el token del bot de Telegram (intento {attempt}/{TOKEN_PROMPT_MAX_ATTEMPTS}): "
        ).strip()
        if not entered:
            LOGGER.warning("No ingresaste ningún token.")
            continue
        try:
            me = api("getMe", entered, session=session)
            username = str(me.get("username") or "") if isinstance(me, dict) else ""
            return entered, username
        except TelegramUnauthorizedError:
            LOGGER.warning("Telegram rechazó ese token (401). Revísalo e inténtalo de nuevo.")
        except TelegramError as exc:
            LOGGER.warning("No se pudo validar el token: %s", exc)
    raise TelegramUnauthorizedError("No se obtuvo un token válido tras 3 intentos.")


def _ensure_valid_token(
    config_data: Dict[str, Any],
    session: requests.Session,
) -> Tuple[str, str]:
    """Validate stored token with getMe or prompt for a new one on missing/401."""
    saved_token = str(config_data.get("token") or "").strip()
    if saved_token:
        try:
            me = api("getMe", saved_token, session=session)
            username = str(me.get("username") or "") if isinstance(me, dict) else ""
            return saved_token, username
        except TelegramUnauthorizedError:
            LOGGER.warning("El token guardado en telegram.json fue rechazado (401). Pide uno nuevo.")
        except TelegramError as exc:
            LOGGER.error("No se pudo conectar con Telegram para validar el bot: %s", exc)
            raise

    new_token, username = _prompt_and_validate_token(session)
    config_data["token"] = new_token
    save_config(config_data)
    LOGGER.info("Token validado y guardado en telegram.json.")
    return new_token, username


def _poll_updates_loop(
    state: BotState,
    token: str,
    session: requests.Session,
) -> None:
    """Run Telegram long polling with offset-first advancement and backoff."""
    offset = 0
    backoff = POLL_BACKOFF_MIN_SECONDS

    while not state.stop_event.is_set():
        try:
            updates = api(
                "getUpdates",
                token,
                json_body={
                    "offset": offset,
                    "timeout": GET_UPDATES_TIMEOUT_SECONDS,
                    "allowed_updates": ["message", "callback_query"],
                },
                timeout=GET_UPDATES_REQUEST_TIMEOUT,
                session=session,
            )
            backoff = POLL_BACKOFF_MIN_SECONDS
        except TelegramConflictError:
            LOGGER.error(
                "Ya hay otra copia del bot abierta usando este mismo token (error 409). "
                "Cierra la otra ventana e inténtalo de nuevo."
            )
            raise
        except TelegramRateLimitError as exc:
            LOGGER.warning("Límite temporal en getUpdates. Esperando %d s.", exc.retry_after)
            state.stop_event.wait(exc.retry_after)
            continue
        except TelegramError as exc:
            LOGGER.warning("Fallo en getUpdates (%s). Reintentando en %d s.", exc, backoff)
            state.stop_event.wait(backoff)
            backoff = min(POLL_BACKOFF_MAX_SECONDS, backoff * 2)
            continue

        if not isinstance(updates, list):
            continue

        for update in updates:
            if not isinstance(update, dict):
                continue
            update_id = update.get("update_id")
            if isinstance(update_id, int):
                offset = max(offset, update_id + 1)
            try:
                process_update(state, token, update, session)
            except Exception as exc:
                LOGGER.exception(
                    "Error inesperado al procesar actualización %s: %s",
                    update_id,
                    type(exc).__name__,
                )


def _parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse CLI arguments for bot startup."""
    parser = argparse.ArgumentParser(description="Bot privado de Telegram para crear videos.")
    parser.add_argument(
        "--agregar",
        action="store_true",
        help="Generar un código de emparejamiento de 6 dígitos para autorizar otro chat.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    """Entrypoint: validate keys, load config, pair if needed, and poll Telegram."""
    _configure_console_and_logging()
    args = _parse_args(argv)

    if not pantalla._has_required_keys():
        LOGGER.error(
            'Faltan las claves de Gemini o Pixabay. Primero abre "Crear Video.bat" y guarda las claves.'
        )
        return 1

    config_data = load_config()
    _set_windows_keep_awake(True)
    state: Optional[BotState] = None

    try:
        with requests.Session() as session:
            token, username = _ensure_valid_token(config_data, session)
            display_user = f"@{username}" if username else "(sin @usuario)"
            LOGGER.info("Bot conectado: %s", display_user)

            needs_pairing = args.agregar or not config_data.get("autorizados")
            pairing_code = f"{secrets.randbelow(1_000_000):06d}" if needs_pairing else None
            state = BotState(config_data=config_data, pairing_code=pairing_code)

            if pairing_code is not None:
                LOGGER.info(
                    "Código de emparejamiento (un solo uso): %s — Envíalo por chat privado a %s.",
                    pairing_code,
                    display_user,
                )

            worker = threading.Thread(
                target=worker_loop,
                args=(state, token),
                daemon=True,
                name="telegram-video-worker",
            )
            worker.start()

            LOGGER.info("Bot listo y escuchando mensajes. Presiona Ctrl+C para salir.")
            _poll_updates_loop(state, token, session)
    except KeyboardInterrupt:
        LOGGER.info("Saliendo limpio por Ctrl+C...")
        return 0
    except TelegramConflictError:
        return 1
    except TelegramError as exc:
        LOGGER.error("No se pudo iniciar el bot: %s", exc)
        return 1
    finally:
        if state is not None:
            state.stop_event.set()
        _set_windows_keep_awake(False)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
