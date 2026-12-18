"""Flask application factory."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from . import __version__
from .config import Settings
from .detector import Detector
from .scraper import scrape_url
from .text_utils import normalize_whitespace

logger = logging.getLogger(__name__)


def _configure_logging(debug: bool) -> None:
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    )


def create_app(
    settings: Settings | None = None,
    *,
    detector: Detector | None = None,
    base_dir: str | os.PathLike | None = None,
) -> Flask:
    """Create the Flask app.

    ``detector`` can be replaced in tests, so the routes are tested without
    torch, transformers or an internet connection.
    """
    settings = settings or Settings.from_env()
    _configure_logging(settings.debug)

    root = Path(base_dir).resolve() if base_dir else Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder=str(root / "templates"),
        static_folder=str(root / "static"),
    )
    app.config.update(
        MAX_CONTENT_LENGTH=settings.max_upload_bytes,
        JSON_SORT_KEYS=False,
        SETTINGS=settings,
    )

    engine = detector or Detector.from_settings(settings, base_dir=root)
    app.extensions["detector"] = engine
    app.extensions["settings"] = settings

    def _engines() -> dict[str, str]:
        return engine.engine_status()

    @app.get("/")
    def home():
        return render_template("index.html", engines=_engines(), version=__version__)

    @app.get("/health")
    def health():
        engines = _engines()
        # The AI-text check is auxiliary. It cannot give a Real/Fake verdict.
        ready = any(
            value == "ready"
            for name, value in engines.items()
            if name != "ai"
        )
        return (
            jsonify(
                {
                    "status": "ok" if ready else "degraded",
                    "version": __version__,
                    "offline_mode": settings.offline,
                    "engines": engines,
                }
            ),
            200 if ready else 503,
        )

    @app.post("/predict")
    def predict():
        return _handle(engine, settings, json_response=False)

    @app.post("/api/predict")
    def api_predict():
        return _handle(engine, settings, json_response=True)

    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "not found"}), 404
        return render_template("error.html", code=404, message="This page does not exist."), 404

    @app.errorhandler(413)
    def too_large(_error):
        message = "The submitted text is too long. Paste a shorter article."
        if request.path.startswith("/api/"):
            return jsonify({"error": message}), 413
        return render_template("error.html", code=413, message=message), 413

    @app.errorhandler(500)
    def server_error(error):  # pragma: no cover - defensive
        logger.exception("Unhandled error: %s", error)
        if request.path.startswith("/api/"):
            return jsonify({"error": "internal server error"}), 500
        return (
            render_template(
                "error.html", code=500, message="The analysis engine failed. Try again."
            ),
            500,
        )

    return app


def _handle(detector: Detector, settings: Settings, *, json_response: bool):
    """Shared logic for the HTML form and the JSON API."""
    if json_response:
        payload = request.get_json(silent=True) or {}
        url_input = normalize_whitespace(str(payload.get("url", "")))
        text_input = normalize_whitespace(str(payload.get("text", "")))
    else:
        url_input = normalize_whitespace(request.form.get("news_url", ""))
        text_input = normalize_whitespace(request.form.get("news_text", ""))

    content = ""
    if url_input:
        article = scrape_url(
            url_input,
            timeout=settings.url_timeout,
            allow_private=settings.allow_private_urls,
        )
        if article is None:
            message = (
                "Could not read that URL. Check that the link is public and reachable."
            )
            if json_response:
                return jsonify({"error": message}), 422
            return (
                render_template(
                    "prediction.html",
                    result="Error",
                    confidence=0,
                    reason=message,
                    method="URL check",
                    evidence=[],
                    trail=[],
                    truncated=False,
                    ai=None,
                ),
                422,
            )
        content = article.full_text
    else:
        content = text_input

    if len(content) < 40:
        message = "Add at least a few sentences of news text to analyse."
        if json_response:
            return jsonify({"error": message}), 422
        return (
            render_template(
                "prediction.html",
                result="Error",
                confidence=0,
                reason=message,
                method="Input check",
                evidence=[],
                trail=[],
                truncated=False,
                ai=None,
            ),
            422,
        )

    verdict = detector.analyze(content)

    if json_response:
        return jsonify(verdict.to_dict()), 200 if not verdict.is_error else 422

    return render_template(
        "prediction.html",
        result=verdict.label,
        confidence=verdict.confidence,
        reason=verdict.reason,
        method=verdict.method,
        evidence=list(verdict.evidence),
        trail=list(verdict.trail),
        truncated=verdict.truncated,
        ai=verdict.ai_generated,
    )
