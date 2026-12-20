from __future__ import annotations

"""PythonAnywhere WSGI giris noktasi (a2wsgi kuruluysa lazy yukleme yapar)."""

import traceback

_wsgi_app = None


def application(environ, start_response):
    global _wsgi_app
    if _wsgi_app is None:
        try:
            from a2wsgi import ASGIMiddleware
            from app.main import app as fastapi_app

            _wsgi_app = ASGIMiddleware(fastapi_app)
        except Exception:
            tb = traceback.format_exc().encode("utf-8")
            start_response(
                "500 Internal Server Error",
                [
                    ("Content-Type", "text/plain; charset=utf-8"),
                    ("Content-Length", str(len(tb))),
                ],
            )
            return [tb]
    return _wsgi_app(environ, start_response)
