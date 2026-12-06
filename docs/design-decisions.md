# Architecture Decision Records (ADRs)

## ADR-001: Hybrid Rule + Fuzzy Matching over Pure Fuzzy Clustering
- **Context:** Pure string similarity can confuse short acronyms (e.g., `OLX` vs `SLX` or `ZAP` vs `MAP`).
- **Decision:** Evaluate deterministic canonical/alias dictionaries first, falling back to weighted sequence + token-Jaccard scoring only for unseen variants.
- **Consequences:** Precision over recall, by design. Exact dictionary matches are deterministic, and the fuzzy stage only auto-approves at or above the `0.88` gate, so ambiguous variants wait for a steward instead of being silently misclassified.
- **Measured behavior** (synthetic dataset from `scripts/generate_dirty_master_data.py`: 1,758 records, 238 unique variations, default seed, first run with only the seeded dictionary):
  - 471 records (**26.79%**) are standardized automatically: 423 by exact alias and 48 by fuzzy match.
  - 1,287 records (177 unique variations) are routed to the steward queue.
  - All 6 fuzzy auto-approvals in this run were correct.
  - The gate prevents real mistakes: the variant `IG_ADS` has `SRC_GOOGLE_ADS` as its nearest candidate (score 0.52), which would have been a wrong match without the threshold.
  - Automated coverage grows as stewards approve variants into `mdm.alias_dictionary` (see ADR-002). Reproduce the first-run figures with `scripts/run_standardization.py`, which prints `automation_rate_pct`.

## ADR-002: Human-in-the-Loop Steward Queue for Ambiguous Variants
- **Context:** Automated migration of low-confidence matches corrupts historical attribution.
- **Decision:** Require explicit steward approval for matches below `0.88` confidence and promote approved mappings into `mdm.alias_dictionary` for future runs.
- **Consequences:** Continuous learning loop where manual curation permanently improves future automated coverage.

## ADR-003: Batch-Scoped Reversible Migrations
- **Context:** Bulk updates across thousands of CRM records require a safe undo mechanism.
- **Decision:** Persist `old_value`, `new_value`, and `batch_id` in `governance.migration_audit_log` before mutating curated tables, paired with a `rollback_batch(batch_id)` command.
- **Consequences:** Complete auditability and instant recovery if a taxonomy rule needs adjustment.
