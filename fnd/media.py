"""Multimodal media analysis for images, video and audio.

The default path is deterministic: file hashes, perceptual hash, metadata and
C2PA Content Credentials. Optional detectors can be connected with
``FND_MEDIA_DETECTOR_ENDPOINT`` (any HTTP service) or, for images, a Hugging
Face image-classification model in ``FND_MEDIA_IMAGE_MODEL``.

The result reports where and how much media may be edited through optional
``regions``, ``timestamps`` and ``segments`` fields. Detectors that cannot
localize manipulation leave those fields empty instead of guessing.
"""

from __future__ import annotations

import base64
import logging
import mimetypes
import threading
from pathlib import Path

from . import provenance

logger = logging.getLogger(__name__)

_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff", ".tif", ".avif"}
_VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".mpeg", ".mpg"}
_AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".opus", ".wma"}

_IMAGE_MODELS: dict[str, object] = {}
_IMAGE_LOCK = threading.Lock()


class MediaTooLarge(ValueError):
    """Raised when an uploaded media file exceeds the configured limit."""


def classify_media_type(filename: str, data: bytes, content_type: str = "") -> str:
    """Return ``image``, ``video``, ``audio`` or ``unknown`` from bytes and name."""
    declared = (content_type or "").lower()
    if declared.startswith("image/"):
        return "image"
    if declared.startswith("video/"):
        return "video"
    if declared.startswith("audio/"):
        return "audio"

    prefix = data[:16]
    if prefix.startswith(b"\xff\xd8\xff") or prefix.startswith(b"\x89PNG"):
        return "image"
    if prefix[:6] in {b"GIF87a", b"GIF89a"}:
        return "image"
    if prefix[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image"
    if b"ftyp" in prefix[4:12]:
        return "video"
    if prefix[:4] == b"\x1a\x45\xdf\xa3":
        return "video"
    if prefix[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "audio"
    if prefix[:3] == b"ID3" or prefix[:2] in {b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"}:
        return "audio"
    if prefix[:4] == b"OggS":
        return "audio"
    if prefix[:4] == b"fLaC":
        return "audio"

    suffix = Path(filename or "").suffix.lower()
    if suffix in _IMAGE_EXTENSIONS:
        return "image"
    if suffix in _VIDEO_EXTENSIONS:
        return "video"
    if suffix in _AUDIO_EXTENSIONS:
        return "audio"
    guessed = mimetypes.guess_type(filename or "")[0] or ""
    if guessed.startswith("image/"):
        return "image"
    if guessed.startswith("video/"):
        return "video"
    if guessed.startswith("audio/"):
        return "audio"
    return "unknown"


def _load_image_pipeline(model_name: str):
    with _IMAGE_LOCK:
        pipeline = _IMAGE_MODELS.get(model_name)
        if pipeline is not None:
            return pipeline
        try:
            from transformers import pipeline as factory  # noqa: PLC0415
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"transformers is not installed: {exc}") from exc
        pipeline = factory("image-classification", model=model_name)
        _IMAGE_MODELS[model_name] = pipeline
        return pipeline


def _local_image_detector(data: bytes, model_name: str) -> dict:
    """Run a Hugging Face image classifier and map labels to AI probability."""
    try:
        from PIL import Image  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001
        return {"error": f"Pillow is not installed: {exc}"}
    import io  # noqa: PLC0415

    try:
        pipeline = _load_image_pipeline(model_name)
        image = Image.open(io.BytesIO(data)).convert("RGB")
        output = pipeline(image, top_k=5)
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}

    if not isinstance(output, list):
        output = [output]
    ai_score = None
    best = None
    for item in output:
        if not isinstance(item, dict):
            continue
        label = str(item.get("label", "")).lower()
        score = float(item.get("score", 0.0))
        if best is None or score > best.get("score", 0.0):
            best = {"label": label, "score": score}
        if any(token in label for token in ("ai", "fake", "artificial", "synthetic", "generated")):
            ai_score = max(ai_score or 0.0, score)
    if ai_score is None and best is not None:
        # Binary-like models often return two classes. Invert a "real" class.
        if any(token in best["label"] for token in ("real", "human", "authentic", "photo")):
            ai_score = 1.0 - best["score"]
        else:
            ai_score = best["score"]
    if ai_score is None:
        return {"error": "model returned no usable label"}
    probability = round(max(0.0, min(1.0, ai_score)) * 100.0, 1)
    label = "AI-generated" if probability >= 70 else ("Human-created" if probability <= 35 else "Uncertain")
    return {
        "method": f"Local image classifier ({model_name})",
        "ai_probability": probability,
        "label": label,
        "raw": output[:5],
    }


def _remote_detector(
    filename: str,
    data: bytes,
    media_type: str,
    settings,
) -> dict:
    import requests  # noqa: PLC0415

    headers = {}
    if settings.media_detector_api_key:
        headers["Authorization"] = f"Bearer {settings.media_detector_api_key}"
    try:
        response = requests.post(
            settings.media_detector_endpoint,
            files={"file": (filename or "upload.bin", data, "application/octet-stream")},
            data={"media_type": media_type},
            headers=headers,
            timeout=settings.decision_timeout,
        )
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}
    if not isinstance(payload, dict):
        return {"error": "detector returned a non-object response"}
    return payload


def _findings(media_type: str, c2pa: dict, metadata: dict, detector: dict | None) -> list[str]:
    findings: list[str] = []
    if c2pa.get("found"):
        generator = c2pa.get("claim_generator")
        findings.append(
            "C2PA Content Credentials manifest found"
            + (f" (created with {generator})" if generator else "")
        )
        if c2pa.get("digital_source_type"):
            findings.append(f"C2PA digital source type: {c2pa['digital_source_type']}")
        if c2pa.get("training_mining"):
            findings.append("C2PA training and mining assertion present")
        if c2pa.get("validation_status"):
            findings.append(f"C2PA validation status: {c2pa['validation_status']}")
        actions = c2pa.get("actions") or []
        if actions:
            names = []
            for action in actions[:8]:
                name = action.get("action")
                if name and name not in names:
                    names.append(name)
            if names:
                findings.append("C2PA edit history: " + ", ".join(names))
    else:
        reason = c2pa.get("reason") or "not checked"
        findings.append(f"No C2PA manifest: {reason}")
    if c2pa.get("available") is False:
        findings.append("Install c2pa-python to verify Content Credentials signatures.")
    image_meta = metadata.get("image") or {}
    exif = image_meta.get("exif") or {}
    if any(key in exif for key in ("Software", "Make", "Model", "DateTime")):
        findings.append("EXIF camera or software metadata is present.")
    elif media_type == "image":
        findings.append("No EXIF camera or software metadata was found.")
    if detector:
        if detector.get("error"):
            findings.append(f"Detector error: {detector['error']}")
        elif detector.get("ai_probability") is not None:
            findings.append(
                f"Detector AI likelihood: {detector['ai_probability']}% "
                f"({detector.get('label', 'Uncertain')})"
            )
    return findings


def analyze_media(
    filename: str,
    data: bytes,
    *,
    content_type: str = "",
    settings=None,
) -> dict:
    """Analyse one image, video or audio file and return a JSON-ready report."""
    if data is None:
        data = b""
    limit = getattr(settings, "max_media_bytes", 50_000_000) if settings else 50_000_000
    if len(data) > limit:
        raise MediaTooLarge(f"Media file is larger than the {limit} byte limit.")
    if not data:
        raise ValueError("Media file is empty.")

    media_type = classify_media_type(filename, data, content_type)
    offline = bool(getattr(settings, "offline", False)) if settings else False
    c2pa_enabled = bool(getattr(settings, "enable_c2pa", True)) if settings else True

    metadata = provenance.extract_metadata(data, filename, content_type)
    c2pa = (
        provenance.inspect_c2pa(data)
        if c2pa_enabled
        else {"available": True, "checked": False, "found": False, "reason": "disabled"}
    )
    phash = provenance.perceptual_hash(data) if media_type == "image" else None

    detector: dict | None = None
    if settings is not None and not offline:
        endpoint = getattr(settings, "media_detector_endpoint", "")
        image_model = getattr(settings, "media_image_model", "")
        if endpoint:
            detector = _remote_detector(filename, data, media_type, settings)
        elif media_type == "image" and image_model:
            detector = _local_image_detector(data, image_model)

    ai_probability = None
    label = "Unknown"
    method = "Deterministic provenance only"
    manipulation = {"regions": [], "timestamps": [], "segments": []}
    if detector:
        method = detector.get("method") or "External detector"
        raw_probability = detector.get("ai_probability")
        if isinstance(raw_probability, (int, float)):
            if raw_probability <= 1.0:
                raw_probability *= 100.0
            ai_probability = round(max(0.0, min(100.0, float(raw_probability))), 1)
        label = detector.get("label") or (
            "AI-generated"
            if ai_probability is not None and ai_probability >= 70
            else ("Human-created" if ai_probability is not None and ai_probability <= 35 else "Uncertain")
        )
        for key in ("regions", "timestamps", "segments"):
            value = detector.get(key)
            if isinstance(value, list):
                manipulation[key] = value

    findings = _findings(media_type, c2pa, metadata, detector)
    notes = [
        "Hashes and metadata are deterministic. A missing C2PA manifest is common and is not proof of manipulation.",
        "Visual, video and audio detectors are optional. Configure a detector for a machine-learning score.",
    ]
    if media_type == "video":
        notes.append("Video results can include timestamp intervals when the detector returns them.")
    if media_type == "audio":
        notes.append("Audio results can include timestamp intervals when the detector returns them.")

    return {
        "media_type": media_type,
        "filename": filename or "",
        "content_type": content_type or "",
        "size_bytes": len(data),
        "sha256": provenance.sha256_bytes(data),
        "phash": phash,
        "metadata": metadata,
        "c2pa": c2pa,
        "ai_probability": ai_probability,
        "label": label,
        "method": method,
        "manipulation": manipulation,
        "findings": findings,
        "notes": notes,
    }


def analyze_media_base64(
    filename: str,
    encoded: str,
    *,
    content_type: str = "",
    settings=None,
) -> dict:
    """Decode a base64 JSON payload and run :func:`analyze_media`."""
    try:
        data = base64.b64decode(encoded or "", validate=True)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Invalid base64 data: {exc}") from exc
    return analyze_media(filename, data, content_type=content_type, settings=settings)
