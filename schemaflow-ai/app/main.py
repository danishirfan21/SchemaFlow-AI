import time
import uuid
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.db.database import init_db
from app.routes.process import router as process_router
from app.utils.logger import configure_logging, get_logger, request_id_ctx_var

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)

app = FastAPI(title=settings.app_name)
app.include_router(process_router)

_rate_window: dict[str, deque] = defaultdict(deque)


@app.on_event("startup")
def startup() -> None:
    if settings.enable_db_init:
        init_db()
    logger.info("Application startup complete")


@app.middleware("http")
async def context_middleware(request: Request, call_next: Callable[[Request], Response]) -> Response:
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    token = request_id_ctx_var.set(request_id)
    request.state.request_id = request_id

    ip = request.client.host if request.client else "unknown"
    now = time.time()
    queue = _rate_window[ip]
    while queue and queue[0] < now - 60:
        queue.popleft()
    if len(queue) >= settings.max_requests_per_minute:
        request_id_ctx_var.reset(token)
        return JSONResponse(
            status_code=429,
            content={
                "request_id": request_id,
                "error_code": "RATE_LIMIT",
                "message": "Rate limit exceeded",
            },
        )
    queue.append(now)

    start = time.time()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error")
        response = JSONResponse(
            status_code=500,
            content={
                "request_id": request_id,
                "error_code": "INTERNAL_ERROR",
                "message": "Unexpected error",
            },
        )
    finally:
        elapsed_ms = int((time.time() - start) * 1000)
        logger.info(
            "request_complete",
            extra={
                "extra": {
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": elapsed_ms,
                }
            },
        )
        request_id_ctx_var.reset(token)

    return response


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": settings.app_name}