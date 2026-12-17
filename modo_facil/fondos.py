"""Amplía la búsqueda en Pixabay con videos horizontales recortados a 9:16.

MoneyPrinterTurbo solo acepta videos grabados en vertical, y en Pixabay son
pocos. Aquí se completan con horizontales: el montaje los recorta al centro
(video_fit_mode="cover"). No modifica ningún archivo del proyecto original.
"""

import requests
from loguru import logger

from app.config import config
from app.models.schema import MaterialInfo, VideoAspect
from app.providers.material.common import _redact_request_error, _safe_public_url, get_api_key
from app.services import material

MIN_VERTICALES = 8
ALTO_IDEAL = 1440  # Menos alto obliga a ampliar mucho la imagen al recortar.
ALTO_MINIMO = 1080


def _elegir_archivo(archivos):
    """Devuelve el archivo horizontal más ligero con nitidez suficiente."""
    opciones = []
    for nombre, v in archivos.items():
        try:
            ancho, alto, url = int(v["width"]), int(v["height"]), v["url"]
        except (KeyError, TypeError, ValueError):
            continue
        if isinstance(url, str) and url and ancho > alto >= ALTO_MINIMO:
            opciones.append((alto, ancho, url, nombre))
    if not opciones:
        return None
    opciones.sort()
    return next((o for o in opciones if o[0] >= ALTO_IDEAL), opciones[-1])


def buscar_horizontales(search_term, minimum_duration, video_aspect=VideoAspect.landscape):
    """Busca videos horizontales en Pixabay. Ante cualquier fallo devuelve []."""
    clave = get_api_key("pixabay_api_keys")
    try:
        r = requests.get(
            "https://pixabay.com/api/videos/",
            params={"q": search_term, "video_type": "film", "safesearch": "true", "per_page": 50, "key": clave},
            proxies=config.proxy,
            timeout=(30, 60),
        )
        if r.status_code != 200:
            logger.error(f"pixabay (horizontales): status={r.status_code}")
            return []
        encontrados = r.json().get("hits") or []
        items = []
        for v in encontrados:
            if not isinstance(v.get("duration"), (int, float)) or v["duration"] < minimum_duration:
                continue
            elegido = _elegir_archivo(v.get("videos") or {})
            if elegido is None:
                continue
            alto, ancho, url, nombre = elegido
            item = MaterialInfo()
            item.provider = "pixabay"
            item.url = url
            item.duration = v["duration"]
            item.source_info = {
                "provider": "pixabay",
                "search_term": search_term,
                "asset_id": str(v.get("id")),
                "source_page": _safe_public_url(v.get("pageURL")),
                "rendition": {"id": nombre, "width": ancho, "height": alto},
            }
            items.append(item)
        return items
    except Exception as exc:
        logger.error(f"pixabay (horizontales): {type(exc).__name__}: {_redact_request_error(exc, clave)}")
        return []


def activar():
    """Instala la búsqueda ampliada. Es seguro llamarla varias veces."""
    original = material._search_videos_with_cache
    if getattr(original, "_con_horizontales", False):
        return

    def buscar(provider, search_videos, search_term, minimum_duration, video_aspect):
        items = original(
            provider=provider,
            search_videos=search_videos,
            search_term=search_term,
            minimum_duration=minimum_duration,
            video_aspect=video_aspect,
        )
        if provider != "pixabay" or video_aspect != VideoAspect.portrait or len(items) >= MIN_VERTICALES:
            return items
        extra = original(
            provider=provider,
            search_videos=buscar_horizontales,
            search_term=search_term,
            minimum_duration=minimum_duration,
            video_aspect=VideoAspect.landscape,
        )
        logger.info(f"pixabay: {len(items)} verticales y {len(extra)} horizontales para {search_term!r}")
        return [*items, *extra]

    buscar._con_horizontales = True
    material._search_videos_with_cache = buscar
