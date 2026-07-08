import json
import logging
import time
import uuid
from collections import deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI()

START_TIME = time.time()

# Prometheus counter
HTTP_REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests"
)

# Store recent logs
LOG_BUFFER = deque(maxlen=1000)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps(record.msg)


logger = logging.getLogger("observable")
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger.addHandler(handler)


@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    HTTP_REQUESTS.inc()

    request_id = str(uuid.uuid4())

    response = await call_next(request)

    entry = {
        "level": "INFO",
        "ts": time.time(),
        "path": request.url.path,
        "request_id": request_id,
    }

    LOG_BUFFER.append(entry)
    logger.info(entry)

    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/work")
def work(n: int = 1):
    total = 0
    for i in range(n):
        total += i

    return {
        "email": "24f2004508@ds.study.iitm.ac.in",
        "done": n,
    }


@app.get("/healthz")
def health():
    return {
        "status": "ok",
        "uptime_s": time.time() - START_TIME,
    }


@app.get("/logs/tail")
def logs_tail(limit: int = 10):
    limit = max(1, min(limit, len(LOG_BUFFER)))
    return list(LOG_BUFFER)[-limit:]


@app.get("/metrics")
def metrics():
    return PlainTextResponse(
        generate_latest().decode(),
        media_type=CONTENT_TYPE_LATEST,
    )