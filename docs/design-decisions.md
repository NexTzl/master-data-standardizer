# Architecture Decision Records (ADRs)

## ADR-001: Hybrid Rule + Fuzzy Matching over Pure Fuzzy Clustering
- **Context:** Pure string similarity can confuse short acronyms (e.g., `OLX` vs `SLX` or `ZAP` vs `MAP`).
- **Decision:** Evaluate deterministic canonical/alias dictionaries first, falling back to weighted sequence + token-Jaccard scoring only for unseen variants.
- **Consequences:** Zero false positives on known business acronyms while still automating >85% of long-tail typos.

## ADR-002: Human-in-the-Loop Steward Queue for Ambiguous Variants
- **Context:** Automated migration of low-confidence matches corrupts historical attribution.
- **Decision:** Require explicit steward approval for matches below `0.88` confidence and promote approved mappings into `mdm.alias_dictionary` for future runs.
- **Consequences:** Continuous learning loop where manual curation permanently improves future automated coverage.

## ADR-003: Batch-Scoped Reversible Migrations
- **Context:** Bulk updates across thousands of CRM records require a safe undo mechanism.
- **Decision:** Persist `old_value`, `new_value`, and `batch_id` in `governance.migration_audit_log` before mutating curated tables, paired with a `rollback_batch(batch_id)` command.
- **Consequences:** Complete auditability and instant recovery if a taxonomy rule needs adjustment.
