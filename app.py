"""Entry point.

Run it directly::

    python app.py

or with a production server::

    gunicorn -w 1 -b 127.0.0.1:5000 app:app

Use one worker: the model is loaded into memory once per process.
"""

from __future__ import annotations

from fnd.app import create_app
from fnd.config import Settings

settings = Settings.from_env()
app = create_app(settings)

if __name__ == "__main__":
    app.run(host=settings.host, port=settings.port, debug=settings.debug)
