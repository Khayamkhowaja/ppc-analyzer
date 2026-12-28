"""Serve the built frontend in the container alongside the API."""
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from app.main import app


@app.middleware("http")
async def browser_headers(request, call_next):
    response = await call_next(request)
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
    return response


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1]/"public",html=True))

