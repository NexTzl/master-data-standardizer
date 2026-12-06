# System Architecture

## 1. Problem Statement
When CRM and operational platforms allow free-text entry for categorical dimensions (lead acquisition channels, property neighborhoods, campaign tags), reporting fragments rapidly. A single canonical source like `Portal ZAP Imóveis` frequently fractures into dozens of variations (`zap`, `ZAP IMOVEIS`, `portal-zap`, `Zap_Leads`, `zapimoveis.com.br`), breaking funnel attribution and BI groupings.

## 2. DuckDB Governance Schemas
- **`mdm.canonical_catalog`:** Master reference table holding `canonical_code`, `canonical_label`, `domain`, and `is_active`.
- **`mdm.alias_dictionary`:** Deterministic mapping from normalized dirty strings to `canonical_code`.
- **`governance.steward_review_queue`:** Holds unmapped or low-confidence variations (`status IN ('PENDING', 'APPROVED', 'REJECTED')`) for Data Steward triage.
- **`governance.migration_audit_log`:** Immutable lineage table recording every `record_id` transformation (`old_value` -> `new_canonical_code`) per `batch_id` to enable deterministic rollback.
- **`curated.standardized_records`:** Final clean analytical table ready for BI consumption.

## 3. Resolution Pipeline
1. **Normalize:** Lowercase, NFKD ASCII folding, punctuation stripping, token sorting.
2. **Exact Canonical / Alias Lookup:** `confidence = 1.00`, `match_method = 'EXACT_ALIAS'`.
3. **Fuzzy Hybrid Scoring:** Combines character sequence similarity (`SequenceMatcher`) and token Jaccard overlap (`0.65 * seq + 0.35 * jaccard`).
4. **Threshold Gate:**
   - `score >= auto_approve_threshold` (default `0.88`): Auto-approved (`match_method = 'FUZZY_AUTO'`).
   - `score < auto_approve_threshold`: Routed to `governance.steward_review_queue` (`match_method = 'PENDING_REVIEW'`), preserving original value safely until reviewed.
