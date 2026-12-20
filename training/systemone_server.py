#!/usr/bin/env python3
"""Reference System 1 HTTP server for any local Hugging Face model.

The app's System 1 gatekeeper can call any server that accepts the JSON
contract below and returns ``choice``, ``score`` and ``noul``:

    POST /v1/systemone
    {"model": "...", "question": "Is this satire?", "choices": ["yes", "no"],
     "context": "The article text"}

This small stdlib server wraps a Hugging Face zero-shot-classification model.
It is a free, open-source replacement for hosted System 1 APIs (Jev, Kev,
Laya) when you only need a local endpoint for testing.

Examples:

    pip install -r requirements-ml.txt
    python training/systemone_server.py --model cross-encoder/nli-deberta-v3-xsmall
    # or a multilingual model for non-English text:
    python training/systemone_server.py \\
        --model MoritzLaurer/mDeBERTa-v3-base-mnli-xnli --port 8010

Then point the app at it:

    export FND_DECISION_PROVIDER=custom
    export FND_DECISION_ENDPOINT=http://127.0.0.1:8010/v1/systemone
    export FND_DECISION_MODEL=local-zero-shot

It is meant for a trusted local or LAN deployment. Put it behind a reverse
proxy with auth if you expose it to the internet.
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_MODEL = "cross-encoder/nli-deberta-v3-xsmall"
_LOADED: dict[str, object] = {}


def load_classifier(model_name: str):
    if model_name not in _LOADED:
        from transformers import pipeline  # noqa: PLC0415 - optional ML dependency

        _LOADED[model_name] = pipeline(
            "zero-shot-classification", model=model_name
        )
    return _LOADED[model_name]


def decide(payload: dict, classifier) -> dict:
    """Turn a System 1 request into a choice/score/noul response."""
    context = str(
        payload.get("context") or payload.get("input") or payload.get("text") or ""
    )
    choices = payload.get("choices") or payload.get("options") or []
    choices = [str(item) for item in choices if str(item).strip()]
    question = str(payload.get("question") or "Which option fits this text?")
    if not choices:
        return {"choice": "", "score": 0.0, "noul": None, "error": "no choices"}
    if len(choices) == 1:
        return {"choice": choices[0], "score": 1.0, "noul": None}
    labels = [f"This text is about {choice.replace('_', ' ')}" for choice in choices]
    result = classifier(context[:4000], labels, multi_label=False)
    scores = result.get("scores") if isinstance(result, dict) else []
    ranked = result.get("labels") if isinstance(result, dict) else []
    mapping = {}
    for label, score in zip(ranked or [], scores or [], strict=False):
        index = labels.index(label) if label in labels else -1
        if 0 <= index < len(choices):
            mapping[choices[index]] = round(float(score), 4)
    top = ranked[0] if ranked else labels[0]
    top_index = labels.index(top) if top in labels else 0
    choice = choices[top_index]
    top_score = float(scores[0]) if scores else 0.0
    noul = None
    lowered = [item.lower() for item in choices]
    for positive in ("yes", "true", "supports"):
        if positive in lowered:
            noul = mapping.get(choices[lowered.index(positive)])
            break
    return {
        "choice": choice,
        "score": round(top_score, 4),
        "scores": mapping,
        "noul": noul,
        "model": str(payload.get("model") or ""),
        "question": question,
    }


def make_handler(model_name: str):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, body: dict) -> None:
            raw = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):  # noqa: N802 - stdlib method name
            if self.path.rstrip("/") in {"", "/health", "/v1/models"}:
                self._send(
                    200,
                    {
                        "status": "ok",
                        "model": model_name,
                        "endpoint": "/v1/systemone",
                    },
                )
                return
            self._send(404, {"error": "not found"})

        def do_POST(self):  # noqa: N802 - stdlib method name
            if not self.path.rstrip("/").endswith("/systemone"):
                self._send(404, {"error": "use POST /v1/systemone"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0") or "0")
                payload = json.loads(self.rfile.read(length) or b"{}")
                result = decide(payload, load_classifier(model_name))
            except Exception as exc:  # noqa: BLE001 - return errors as JSON
                self._send(500, {"error": str(exc)})
                return
            self._send(200, result)

        def log_message(self, *_args):
            return

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8010)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), make_handler(args.model))
    print(f"System 1 server on http://{args.host}:{args.port}/v1/systemone")
    print(f"Model: {args.model} (loaded lazily on the first request)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopped")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
