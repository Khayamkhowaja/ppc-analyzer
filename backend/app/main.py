from fastapi import FastAPI, Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .database import settings, make_engine

app = FastAPI(title=settings["APP_NAME"])
engine = make_engine(settings) if settings.get("PGPASSWORD") else None


@app.get("/api/health")
def health():
    return {"name": app.title, "status": "ok"}


@app.get("/api/ready")
def ready(response: Response):
    status = "unconfigured"
    if engine is not None:
        try:
            with engine.connect() as conn:
                revision = conn.scalar(text("SELECT version_num FROM alembic_version"))
                status = "ready" if revision == "0004" else "migration required"
        except SQLAlchemyError:
            status = "unavailable"
    if status != "ready":
        response.status_code = 503
    return {"database": status}


from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from .auth import router

app.state.engine = engine
app.include_router(router)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    messages = {
        "/api/login":"Enter a valid email and password.",
        "/api/uploads":"Choose a CSV or XLSX report.",
        "/api/admin/settings":"Check the workspace name, logo, colors and rule limits.",
    }
    detail = messages.get(request.url.path,"Check the supplied values and try again.")
    if request.url.path.startswith("/api/accounts"):
        detail = "Use a valid email, role and password of 12 to 128 characters."
    return JSONResponse({"detail":detail}, status_code=422)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if request.headers.get("origin") != settings["APP_ORIGIN"] or request.headers.get("x-ppc") != "1":
            return JSONResponse({"detail": "Invalid request origin."}, status_code=403)
        if request.url.path.rstrip("/") != "/api/uploads":
            size = request.headers.get("content-length","0")
            limit = 400000 if request.url.path.rstrip("/") == "/api/admin/settings" else 16384
            if "transfer-encoding" in request.headers or not size.isdigit() or int(size)>limit:
                return JSONResponse({"detail":"Request too large."},status_code=413)
    result = await call_next(request)
    result.headers["X-Content-Type-Options"]="nosniff"
    result.headers["X-Frame-Options"]="DENY"
    result.headers["Cache-Control"] = "no-store"
    return result

from .reports import router as uploads_router
app.include_router(uploads_router)


@app.middleware("http")
async def limit_upload(request: Request, call_next):
    if request.method == "POST" and request.url.path.rstrip("/") == "/api/uploads":
        size = request.headers.get("content-length","")
        if not size.isdecimal() or int(size)>int(settings["MAX_UPLOAD_MB"])*1024**2+65536:
            return JSONResponse({"detail":"Upload too large or missing length."}, status_code=413)
    return await call_next(request)

from .analytics import router as analytics_router
app.include_router(analytics_router)

from .terms import router as terms_router
app.include_router(terms_router)
from .admin import router as admin_router
app.include_router(admin_router)

from .recommendations import router as recommendations_router
app.include_router(recommendations_router)
