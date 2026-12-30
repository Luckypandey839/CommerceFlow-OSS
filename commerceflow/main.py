"""HTTP boundaries for the product verification module."""
from contextlib import asynccontextmanager
from pathlib import Path
import os
import re
import secrets
import sqlite3
from urllib.parse import urlsplit

from fastapi import FastAPI, Header, HTTPException, Query, Depends
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import __version__
from .db import Store
from .qr import make_svg

STATIC = Path(__file__).parent / "static"
CODE_PATTERN = re.compile(r"^[0-9A-F]{32}$")

class ProductIn(BaseModel):
    sku: str = Field(min_length=1, max_length=60, pattern=r"^[A-Za-z0-9_.-]+$")
    name: str = Field(min_length=1, max_length=120)

    @field_validator("name", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value

class IssueIn(BaseModel):
    product_id: int = Field(gt=0)
    batch: str = Field(min_length=1, max_length=80)
    quantity: int = Field(default=1, ge=1, le=100)

    @field_validator("batch", mode="before")
    @classmethod
    def trim(cls, value):
        return value.strip() if isinstance(value, str) else value

class VerifyIn(BaseModel):
    code: str = Field(min_length=1, max_length=128)

def normalize(raw):
    code = raw.strip().upper()
    if not CODE_PATTERN.fullmatch(code):
        raise HTTPException(422, "Enter a 32-character hexadecimal verification code.")
    return code

def create_app(db_path=None, admin_key=None, public_base_url=None):
    store = Store(db_path or os.getenv("COMMERCEFLOW_DB", "data/commerceflow.db"))
    key = admin_key if admin_key is not None else os.getenv("COMMERCEFLOW_ADMIN_KEY", "")
    base = (public_base_url or os.getenv("COMMERCEFLOW_PUBLIC_URL", "http://localhost:8000")).rstrip("/")
    parsed = urlsplit(base)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.path or parsed.query or parsed.fragment or parsed.username:
        raise ValueError("COMMERCEFLOW_PUBLIC_URL must be an HTTP(S) origin without a path.")

    @asynccontextmanager
    async def lifespan(app):
        store.initialize()
        yield

    app = FastAPI(title="CommerceFlow OSS", version=__version__, lifespan=lifespan,
                  description="Product code issuance and verification. Registered codes do not prove physical authenticity.")
    app.state.store = store

    @app.middleware("http")
    async def headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        if request.url.path == "/" or request.url.path.startswith("/static/"):
            response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return response

    def require_admin(x_admin_key: str = Header(default="")):
        if len(key) < 24:
            raise HTTPException(503, "Admin access disabled. Configure an admin key of at least 24 characters.")
        if not secrets.compare_digest(x_admin_key.encode(), key.encode()):
            raise HTTPException(401, "Valid X-Admin-Key required.")

    admin = [Depends(require_admin)]

    @app.get("/api/v1/health")
    def health():
        with store.connect() as conn:
            conn.execute("SELECT 1").fetchone()
        return {"status": "ok", "version": __version__}

    @app.post("/api/v1/verify", tags=["Verification"])
    def verify(payload: VerifyIn):
        return store.verify(normalize(payload.code))

    @app.post("/api/v1/products", status_code=201, dependencies=admin, tags=["Administration"])
    def product(payload: ProductIn):
        try:
            return store.create_product(payload.sku, payload.name)
        except sqlite3.IntegrityError:
            raise HTTPException(409, "SKU already exists.")

    @app.get("/api/v1/products", dependencies=admin, tags=["Administration"])
    def products():
        return store.products()

    @app.post("/api/v1/codes", status_code=201, dependencies=admin, tags=["Administration"])
    def issue(payload: IssueIn):
        codes = store.issue(payload.product_id, payload.batch, payload.quantity)
        if codes is None:
            raise HTTPException(404, "Product not found.")
        for item in codes:
            # The fragment is not sent to HTTP servers; the browser prefills the form.
            item["verification_url"] = base + "/#code=" + item["code"]
        return {"codes": codes}

    @app.post("/api/v1/qr", dependencies=admin, tags=["Administration"])
    def qr_image(payload: VerifyIn):
        code = normalize(payload.code)
        return Response(make_svg(base + "/#code=" + code), media_type="image/svg+xml")

    @app.get("/api/v1/codes", dependencies=admin, tags=["Administration"])
    def codes(limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0)):
        return store.codes(limit, offset)

    @app.post("/api/v1/codes/{code_id}/revoke", dependencies=admin, tags=["Administration"])
    def revoke(code_id: int):
        if not store.revoke(code_id):
            raise HTTPException(404, "Code not found.")
        return {"status": "revoked", "id": code_id}

    @app.get("/api/v1/stats", dependencies=admin, tags=["Administration"])
    def stats():
        return store.stats()

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app

app = create_app()
