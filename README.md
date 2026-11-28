# Technosearch

AI-assisted discovery of technology companies by **domain**, **framework** and
**readiness level (TRL 1-9 / MRL 1-10)**, with natural-language semantic search.
Inspired by [TechSagar](https://www.techsagar.in/) (NCSC & DSCI). Developed as a
final-year B.Tech project at Noida International University.

> **Data notice.** `data/sample_companies.csv` is an **illustrative sample** with
> fictional companies ("Example ...") and made-up signal values. It exists to run
> the software and tests. Replace it with verified data before drawing conclusions.
> TRL/MRL values are *estimates* from a configurable rule set, not audited assessments.

## Features
- Relational data model (Company, Domain, Framework, Company_Framework, ReadinessScore) on SQLite
- Weighted, interpretable TRL/MRL estimator (`technosearch/scoring.py`, paper Eq. 2)
- Semantic search with cosine similarity (Eq. 1); TF-IDF backend by default, Sentence-BERT optional
- Natural-language readiness filters: `"quantum computing with TRL above 6"`, `"MRL between 3 and 6"`
- Domain / framework / TRL / MRL filters, side-by-side comparison, admin add/delete
- REST API (FastAPI) and command-line interface

## Install
```bash
git clone https://github.com/harshitsingh205/Technosearch.git
cd Technosearch
pip install -e ".[test]"          # add ".[sbert]" for Sentence-BERT + FAISS
pytest -q
```

## Usage
```bash
technosearch "quantum technology companies with TRL above 4"
technosearch "robotics" --framework "ROS 2"

export TECHNOSEARCH_ADMIN_KEY=change-me
TECHNOSEARCH_AUTOLOAD=1 uvicorn technosearch.api:app --reload
# GET  /search?q=robotics with MRL at least 3&domain=Robotics
# GET  /compare?ids=1,2
# GET  /domains
# POST /admin/companies   (header X-API-Key)
```

Use Sentence-BERT as in the paper: `TECHNOSEARCH_BACKEND=sbert` (needs `.[sbert]` and a model download).

## Layout
```
technosearch/   scoring.py  db.py  search.py  api.py  cli.py
data/           sample_companies.csv
tests/          unit + API tests (cover the paper's TC-01..TC-05)
docs/           TechnoSearch_IEEE_Paper.pdf
paper.md, paper.bib   JOSS-format manuscript
```

## Limitations
Pilot-scale sample data; rule-based scoring not validated against expert labels;
no retrieval benchmark yet; FAISS is optional and not used by the default backend.

## Citation / License
MIT License. See `LICENSE`.
