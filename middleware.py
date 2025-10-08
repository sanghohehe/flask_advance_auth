from flask import g, request
from time import time

def before_request_logging():
    g._start_time = time()
    g.request_id = request.headers.get("X-Request-ID", str(int(time()*1000)))

def after_request_logging(response):
    try:
        duration = time() - getattr(g, "_start_time", time())
    except Exception:
        duration = None
    response.headers["X-Request-ID"] = getattr(g, "request_id", "-")
    if duration is not None:
        response.headers["X-Response-Time"] = f"{duration:.3f}s"
    return response
