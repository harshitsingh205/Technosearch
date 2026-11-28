---
title: 'TechnoSearch: semantic discovery of technology companies with framework filtering and TRL/MRL estimation'
tags:
  - Python
  - semantic search
  - technology readiness level
  - manufacturing readiness level
  - technology scouting
authors:
  - name: Soumyajyoti Routh
    affiliation: 1
  - name: Harshit Singh
    affiliation: 1
  - name: Vineet Kumar
    affiliation: 1
  - name: Veer Jain
    affiliation: 1
affiliations:
  - name: Department of Computer Science and Engineering, Noida International University, Greater Noida, India
    index: 1
date: 28 November 2026
bibliography: paper.bib
---

# Summary

TechnoSearch is a Python package and REST service for exploring technology
companies across sixteen technology domains. Users enter natural-language
queries such as "quantum computing companies with TRL above 6", filter by domain
and by the software or hardware frameworks a company uses, and compare companies
side by side. Each company receives an estimated Technology Readiness Level
(TRL, 1--9) [@nasa_trl] and Manufacturing Readiness Level (MRL, 1--10) [@dod_mrl]
computed by a transparent, weighted rule-based scorer over publicly observable
signals (publications, patents, product and pilot status, manufacturing
partnerships, funding stage, team size, age).

# Statement of need

Directories such as TechSagar [@techsagar] support domain-wise discovery of
technology capability but do not provide framework-level filtering or
standardised readiness scores; commercial directories focus on funding and
market data. Researchers, students, and technology-transfer or investment
analysts therefore lack an open tool to shortlist organisations by technical
area, underlying frameworks, and maturity. TechnoSearch provides an open,
inspectable implementation of this workflow that others can adapt to their own
datasets and scoring weights.

# Functionality

The software has four components: (1) a relational SQLite data model linking
companies, domains, frameworks and readiness scores; (2) a scorer implementing
$\hat{R} = \mathrm{clip}(\sum_i w_i s_i)$ with configurable weights, mapped to the
TRL or MRL range; (3) a semantic index using cosine similarity between query and
company vectors, with a default offline TF-IDF backend and an optional
Sentence-BERT backend [@reimers2019sbert]; and (4) a query parser that converts
phrases like "MRL between 3 and 6" into structured filters. A FastAPI service
and a command-line interface expose these features, and an authenticated admin
API adds or removes records. Automated tests cover the scorer, the query parser,
filters, comparison and admin workflows.

# Limitations

The bundled dataset is a small illustrative sample of fictional companies, not
a verified directory. TRL/MRL values are heuristic estimates and are not a
substitute for audited assessments; the scorer has not yet been calibrated
against expert-labelled data, and no retrieval benchmark is reported. FAISS
[@johnson2019faiss] indexing is planned for larger datasets.

# Acknowledgements

We thank our project guide, Mr. Puneet Kumar Yadav, and Noida International
University for their support, and acknowledge TechSagar as the inspiration for
this work.

# References
