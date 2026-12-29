import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .config import get_settings
from .routers import admin, auth, cases, chat, complaints, documents, judgments, laws, lawyers, rights

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("app")
settings = get_settings()

@asynccontextmanager
async def lifespan(_app: FastAPI):
    scheduler = None
    if settings.env != "test" and os.environ.get("DISABLE_SCHEDULER") != "1":
        from apscheduler.schedulers.background import BackgroundScheduler

        from .reminders import run_job

        scheduler = BackgroundScheduler(timezone="Asia/Karachi")
        scheduler.add_job(run_job, "interval", hours=1, id="hearing-reminders", max_instances=1, coalesce=True)
        scheduler.start()
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


app = FastAPI(
    lifespan=lifespan,
    title="Qanoon Saathi API",
    docs_url=None if settings.env == "production" else "/api/docs",
    redoc_url=None,
    openapi_url=None if settings.env == "production" else "/api/openapi.json",
)

MAX_BODY = (settings.max_upload_mb + 2) * 1024 * 1024


class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_BODY:
            return JSONResponse({"detail": "Request is too large."}, status_code=413)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else response.headers.get("Cache-Control", "")
        return response


app.add_middleware(SecurityMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse({"detail": "Something went wrong on our side. Please try again."}, status_code=500)


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(laws.router)
app.include_router(documents.router)
app.include_router(lawyers.router)
app.include_router(cases.router)
app.include_router(complaints.router)
app.include_router(judgments.router)
app.include_router(rights.router)
app.include_router(admin.router)
app.include_router(chat.router)
