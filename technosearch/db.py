"""Relational data model (paper Table II) on SQLite, plus a CompanySignal table
that stores the raw observable signals used by the scorer."""
from __future__ import annotations
import csv
import sqlite3
from datetime import date
from pathlib import Path

from .scoring import estimate_readiness

SCHEMA = """
CREATE TABLE IF NOT EXISTS Domain (
  DomainID INTEGER PRIMARY KEY, DomainName TEXT UNIQUE NOT NULL,
  CompanyCount INTEGER DEFAULT 0, ResearcherCount INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS Company (
  CompanyID INTEGER PRIMARY KEY, Name TEXT NOT NULL,
  DomainID INTEGER NOT NULL REFERENCES Domain(DomainID),
  Website TEXT, ResearcherCount INTEGER DEFAULT 0, FoundedYear INTEGER,
  Description TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS Framework (
  FrameworkID INTEGER PRIMARY KEY, Name TEXT UNIQUE NOT NULL, Category TEXT);
CREATE TABLE IF NOT EXISTS Company_Framework (
  CompanyID INTEGER REFERENCES Company(CompanyID) ON DELETE CASCADE,
  FrameworkID INTEGER REFERENCES Framework(FrameworkID),
  PRIMARY KEY (CompanyID, FrameworkID));
CREATE TABLE IF NOT EXISTS ReadinessScore (
  CompanyID INTEGER PRIMARY KEY REFERENCES Company(CompanyID) ON DELETE CASCADE,
  TRL INTEGER CHECK (TRL BETWEEN 1 AND 9),
  MRL INTEGER CHECK (MRL BETWEEN 1 AND 10), LastUpdated TEXT);
CREATE TABLE IF NOT EXISTS CompanySignal (
  CompanyID INTEGER PRIMARY KEY REFERENCES Company(CompanyID) ON DELETE CASCADE,
  Publications INTEGER, Patents INTEGER, PublicProduct INTEGER,
  PilotDeployment INTEGER, MfgPartnerships INTEGER, ProductionScale INTEGER,
  FundingStage TEXT, TeamSize INTEGER);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def add_company(conn: sqlite3.Connection, rec: dict) -> int:
    """Insert a company (+ frameworks, signals, readiness score); return its id."""
    conn.execute("INSERT OR IGNORE INTO Domain(DomainName) VALUES (?)", (rec["domain"],))
    dom = conn.execute("SELECT DomainID FROM Domain WHERE DomainName=?", (rec["domain"],)).fetchone()[0]
    cur = conn.execute(
        "INSERT INTO Company(Name, DomainID, Website, ResearcherCount, FoundedYear, Description)"
        " VALUES (?,?,?,?,?,?)",
        (rec["name"], dom, rec.get("website"), int(rec.get("researcher_count") or 0),
         int(rec["founded_year"]) if rec.get("founded_year") else None, rec.get("description", "")))
    cid = cur.lastrowid
    frameworks = rec.get("frameworks") or []
    if isinstance(frameworks, str):
        frameworks = [f.strip() for f in frameworks.split(";") if f.strip()]
    for fw in frameworks:
        conn.execute("INSERT OR IGNORE INTO Framework(Name) VALUES (?)", (fw,))
        fid = conn.execute("SELECT FrameworkID FROM Framework WHERE Name=?", (fw,)).fetchone()[0]
        conn.execute("INSERT OR IGNORE INTO Company_Framework VALUES (?,?)", (cid, fid))
    conn.execute("INSERT INTO CompanySignal VALUES (?,?,?,?,?,?,?,?,?)", (
        cid, int(rec.get("publications") or 0), int(rec.get("patents") or 0),
        int(rec.get("public_product") or 0), int(rec.get("pilot_deployment") or 0),
        int(rec.get("mfg_partnerships") or 0), int(rec.get("production_scale") or 0),
        rec.get("funding_stage") or "none", int(rec.get("team_size") or 0)))
    trl, mrl = estimate_readiness(rec)
    conn.execute("INSERT INTO ReadinessScore VALUES (?,?,?,?)", (cid, trl, mrl, date.today().isoformat()))
    _refresh_domain_counts(conn)
    conn.commit()
    return cid


def delete_company(conn: sqlite3.Connection, cid: int) -> bool:
    cur = conn.execute("DELETE FROM Company WHERE CompanyID=?", (cid,))
    _refresh_domain_counts(conn)
    conn.commit()
    return cur.rowcount > 0


def _refresh_domain_counts(conn: sqlite3.Connection) -> None:
    conn.execute("""UPDATE Domain SET
      CompanyCount=(SELECT COUNT(*) FROM Company c WHERE c.DomainID=Domain.DomainID),
      ResearcherCount=(SELECT COALESCE(SUM(ResearcherCount),0) FROM Company c WHERE c.DomainID=Domain.DomainID)""")


def load_csv(conn: sqlite3.Connection, path: str | Path) -> int:
    n = 0
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            add_company(conn, row)
            n += 1
    return n


def fetch_companies(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute("""
      SELECT c.CompanyID AS id, c.Name AS name, d.DomainName AS domain, c.Website AS website,
             c.ResearcherCount AS researcher_count, c.FoundedYear AS founded_year,
             c.Description AS description, r.TRL AS trl, r.MRL AS mrl, r.LastUpdated AS last_updated
      FROM Company c JOIN Domain d USING(DomainID) JOIN ReadinessScore r USING(CompanyID)
      ORDER BY c.CompanyID""").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["frameworks"] = [x[0] for x in conn.execute(
            "SELECT f.Name FROM Framework f JOIN Company_Framework cf USING(FrameworkID) "
            "WHERE cf.CompanyID=? ORDER BY f.Name", (d["id"],))]
        out.append(d)
    return out
