"""Command-line interface: ``technosearch "quantum computing with TRL above 6"``."""
import argparse
from pathlib import Path

from . import db
from .search import Engine

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "sample_companies.csv"


def main(argv=None):
    p = argparse.ArgumentParser(prog="technosearch")
    p.add_argument("query", help="natural-language query, e.g. 'robotics with MRL at least 5'")
    p.add_argument("--data", default=str(DEFAULT_DATA), help="CSV dataset")
    p.add_argument("--backend", default="tfidf", choices=["tfidf", "sbert"])
    p.add_argument("--domain"); p.add_argument("--framework")
    p.add_argument("--limit", type=int, default=10)
    a = p.parse_args(argv)
    conn = db.connect()
    db.load_csv(conn, a.data)
    eng = Engine(conn, a.backend)
    res = eng.search(a.query, a.domain, a.framework, limit=a.limit)
    if not res:
        print("No companies match your query and filters.")
    for r in res:
        sc = f"{r['score']:.2f}" if r["score"] is not None else " -- "
        print(f"[{sc}] {r['name']:<28} TRL {r['trl']} MRL {r['mrl']:<2} {r['domain']} | {', '.join(r['frameworks'])}")


if __name__ == "__main__":
    main()
