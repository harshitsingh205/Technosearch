"""FastAPI backend: /search, /compare, /domains and admin CRUD (paper Sec. III-C, IV)."""
from __future__ import annotations
import os
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field

from . import db
from .search import Engine

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "sample_companies.csv"


class CompanyIn(BaseModel):
    name: str
    domain: str
    website: Optional[str] = None
    researcher_count: int = 0
    founded_year: Optional[int] = None
    description: str = ""
    frameworks: list[str] = Field(default_factory=list)
    publications: int = 0
    patents: int = 0
    public_product: int = 0
    pilot_deployment: int = 0
    mfg_partnerships: int = 0
    production_scale: int = 0
    funding_stage: str = "none"
    team_size: int = 0


def create_app(engine: Engine | None = None, admin_key: str | None = None) -> FastAPI:
    if engine is None:
        conn = db.connect(os.environ.get("TECHNOSEARCH_DB", ":memory:"))
        if not conn.execute("SELECT 1 FROM Company LIMIT 1").fetchone():
            db.load_csv(conn, DEFAULT_DATA)
        engine = Engine(conn, backend=os.environ.get("TECHNOSEARCH_BACKEND", "tfidf"))
    key = admin_key or os.environ.get("TECHNOSEARCH_ADMIN_KEY")
    app = FastAPI(title="TechnoSearch", version="0.1.0")

    def require_admin(x_api_key: str | None = Header(default=None)):
        if not key:
            raise HTTPException(503, "Admin endpoints disabled: set TECHNOSEARCH_ADMIN_KEY")
        if x_api_key != key:
            raise HTTPException(401, "Invalid API key")

    @app.get("/search")
    def search(q: str = "", domain: Optional[str] = None, framework: Optional[str] = None,
               trl_min: Optional[int] = Query(None, ge=1, le=9), trl_max: Optional[int] = Query(None, ge=1, le=9),
               mrl_min: Optional[int] = Query(None, ge=1, le=10), mrl_max: Optional[int] = Query(None, ge=1, le=10),
               limit: int = Query(10, ge=1, le=100)):
        results = engine.search(q, domain, framework, trl_min, trl_max, mrl_min, mrl_max, limit)
        if not results:
            return {"count": 0, "results": [], "message": "No companies match your query and filters."}
        return {"count": len(results), "results": results}

    @app.get("/compare")
    def compare(ids: str):
        try:
            id_list = [int(x) for x in ids.split(",") if x]
        except ValueError:
            raise HTTPException(422, "ids must be comma-separated integers")
        if len(id_list) < 2:
            raise HTTPException(422, "Provide at least two company ids")
        return {"companies": engine.compare(id_list)}

    @app.get("/domains")
    def domains():
        rows = engine.conn.execute("SELECT DomainName, CompanyCount, ResearcherCount FROM Domain ORDER BY DomainName")
        return [dict(r) for r in rows]

    @app.post("/admin/companies", status_code=201, dependencies=[Depends(require_admin)])
    def add_company(company: CompanyIn):
        cid = engine.add(company.model_dump())
        return engine.compare([cid])[0]

    @app.delete("/admin/companies/{cid}", dependencies=[Depends(require_admin)])
    def remove_company(cid: int):
        if not engine.remove(cid):
            raise HTTPException(404, "Company not found")
        return {"deleted": cid}

    return app


app = create_app() if os.environ.get("TECHNOSEARCH_AUTOLOAD") else None
