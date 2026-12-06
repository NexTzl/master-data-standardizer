# Master Data Standardizer (`master-data-standardizer`)

[![CI Pipeline & Master Data Governance Tests](https://github.com/NexTzl/master-data-standardizer/actions/workflows/ci.yml/badge.svg)](https://github.com/NexTzl/master-data-standardizer/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)
![DuckDB](https://img.shields.io/badge/DuckDB-Governance_Audit-yellow.svg)

An auditable **Master Data Management (MDM) & Entity Standardization Pipeline** built in **Python** and **DuckDB**. Designed to consolidate hundreds of free-text CRM and operational variations (e.g., 230+ messy lead-source, neighborhood, and campaign strings across 1,750+ records) into a canonical taxonomy using Unicode/token normalization, deterministic dictionary mapping, multi-signal fuzzy matching, steward review queues, and reversible migrations.

> **Note on Context & Data:** This repository is an independent reference implementation modeling real-world Data Engineering and Master Data Governance workflows in commercial operations. All datasets and taxonomies are 100% synthetic.

---

## Architecture Overview

```text
+--------------------+     +------------------------+     +------------------------+
|  Dirty Free-Text   | --> |  Unicode & Token       | --> |  Canonical Dictionary  |
|  Records (CSV/JSON)|     |  Normalizer (ASCII)    |     |  & Rule Matcher        |
+--------------------+     +------------------------+     +------------------------+
                                                                      |
                           +------------------------+                 v
                           |  Steward Review Queue  | <-- [Score < Auto-Threshold]
                           |  (Human-in-the-Loop)   |                 |
                           +------------------------+                 v
                                       |                  +------------------------+
                                       +----------------> |  Auditable Migration   |
                                                          |  Engine & Rollback Log |
                                                          +------------------------+
```

## Key Engineering Capabilities

1. **Multi-Stage Text Normalization:** Strips accents/diacritics (NFKD), punctuation noise, redundant whitespace, corporate suffixes, and common typos before matching.
2. **Hybrid Resolution Engine (Rules + Fuzzy Similarity):** Combines exact alias dictionaries with token-set Jaccard + SequenceMatcher similarity scoring against a canonical master catalog.
3. **Human-in-the-Loop Governance Queue:** High-confidence matches (`score >= 0.88`) resolve automatically; ambiguous variations are routed to an auditable `governance.steward_review_queue` instead of risking silent misclassification.
4. **Reversible & Auditable Record Migration:** Every migrated record writes a before/after lineage entry (`record_id`, `raw_value`, `canonical_code`, `canonical_label`, `match_method`, `confidence_score`, `migration_batch_id`) into `governance.migration_audit_log`, supporting full batch rollback.
5. **Retrospective Engineering Log:** Complete daily engineering journal (`docs/DEVLOG.md`) covering architecture evolution, edge cases, and migration milestones from November 1, 2025 through July 31, 2026.

## Repository Structure

```text
master-data-standardizer/
├── README.md
├── requirements.txt
├── docs/
│   ├── architecture.md               # MDM pipeline stages & governance model
│   ├── design-decisions.md           # ADRs (Hybrid matching, Steward queue, Rollback)
│   └── DEVLOG.md                     # Retrospective daily engineering journal (273 days)
├── src/
│   ├── normalization/
│   │   └── text_cleaner.py           # Unicode NFKD, accent folding & token canonicalization
│   ├── matching/
│   │   └── resolver.py               # Canonical catalog, alias rules & fuzzy scorer
│   ├── governance/
│   │   └── steward_queue.py          # Confidence routing & steward approval workflow
│   ├── migration/
│   │   └── migrator.py               # Transactional record migration & batch rollback
│   └── utils/
│       └── db.py                     # DuckDB DDL bootstrapper for MDM & audit schemas
├── scripts/
│   ├── generate_dirty_master_data.py # Synthetic generator producing ~238 text variations
│   └── run_standardization.py        # End-to-end CLI standardization & audit runner
├── tests/
│   ├── test_matching.py              # Normalization, alias & fuzzy scoring tests
│   └── test_migration.py             # Steward queue, migration audit & rollback tests
└── .github/workflows/ci.yml          # Automated CI validation
```

## Quickstart

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate synthetic dirty CRM records (1,758 records across ~238 free-text variations)
python scripts/generate_dirty_master_data.py --records 1758 --output examples/synthetic_data/raw_lead_sources.csv

# 3. Run standardization, governance routing, and auditable migration
python scripts/run_standardization.py --source examples/synthetic_data/raw_lead_sources.csv --db data/mdm_governance.duckdb

# 4. Run automated test suite
pytest -v
```
