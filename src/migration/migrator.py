import uuid
from datetime import datetime
from typing import Dict, List
from src.utils.db import UnifiedDBConnection
from src.matching.resolver import MasterDataResolver
from src.governance.steward_queue import StewardGovernanceQueue


class AuditableMigrator:
    """Executes traceable master-data standardization migrations with batch rollback support."""

    def __init__(self, con: UnifiedDBConnection, resolver: MasterDataResolver):
        self.con = con
        self.resolver = resolver
        self.queue = StewardGovernanceQueue(con)

    def migrate_records(self, records: List[Dict[str, str]], batch_id: str) -> Dict[str, object]:
        now = datetime.utcnow()
        pending_for_queue = []
        auto_resolved = 0
        pending_count = 0
        unique_raw_variants = set()

        audit_rows = []
        curated_rows = []

        for rec in records:
            record_id = rec["record_id"]
            entity_name = rec.get("entity_name", "Lead")
            raw_source = rec["raw_lead_source"]
            unique_raw_variants.add(raw_source)

            res = self.resolver.resolve(raw_source)
            if res.match_method in {"EXACT_ALIAS", "FUZZY_AUTO"}:
                auto_resolved += 1
                target_code = res.canonical_code
                target_label = res.canonical_label
            else:
                pending_count += 1
                pending_for_queue.append(res)
                target_code = "SRC_PENDING_REVIEW"
                target_label = f"Pendente ({raw_source})"

            audit_rows.append(
                (
                    str(uuid.uuid4()),
                    batch_id,
                    now,
                    record_id,
                    raw_source,
                    res.normalized_value,
                    target_code,
                    target_label,
                    res.match_method,
                    res.confidence_score,
                )
            )
            curated_rows.append(
                (
                    record_id,
                    entity_name,
                    raw_source,
                    target_code,
                    target_label,
                    res.match_method,
                    res.confidence_score,
                    batch_id,
                    now,
                )
            )

        if pending_for_queue:
            self.queue.enqueue_pending(pending_for_queue)

        if audit_rows:
            self.con.executemany(
                """
                INSERT INTO governance.migration_audit_log (
                    audit_id, batch_id, migrated_at, record_id, raw_value,
                    normalized_value, canonical_code, canonical_label,
                    match_method, confidence_score
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                audit_rows,
            )

        if curated_rows:
            self.con.executemany(
                """
                INSERT OR REPLACE INTO curated.standardized_records (
                    record_id, entity_name, raw_lead_source, canonical_code,
                    canonical_label, match_method, confidence_score,
                    last_batch_id, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                curated_rows,
            )

        return {
            "batch_id": batch_id,
            "total_records_processed": len(records),
            "unique_raw_variations_detected": len(unique_raw_variants),
            "auto_standardized_records": auto_resolved,
            "routed_to_steward_queue": pending_count,
            "automation_rate_pct": round((auto_resolved / len(records) * 100.0), 2) if records else 0.0,
        }

    def rollback_batch(self, batch_id: str) -> int:
        deleted = self.con.execute(
            "SELECT COUNT(*) FROM curated.standardized_records WHERE last_batch_id = ?",
            [batch_id],
        ).fetchone()[0]
        self.con.execute("DELETE FROM curated.standardized_records WHERE last_batch_id = ?", [batch_id])
        self.con.execute("DELETE FROM governance.migration_audit_log WHERE batch_id = ?", [batch_id])
        return int(deleted)
