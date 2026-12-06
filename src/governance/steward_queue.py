from datetime import datetime
from typing import Dict, List
from src.utils.db import UnifiedDBConnection
from src.matching.resolver import ResolutionResult


class StewardGovernanceQueue:
    """Routes low-confidence variants for Data Steward review and promotes approved mappings."""

    def __init__(self, con: UnifiedDBConnection):
        self.con = con

    def enqueue_pending(self, pending_results: List[ResolutionResult]) -> int:
        grouped: Dict[str, Dict] = {}
        for res in pending_results:
            key = res.normalized_value or "__EMPTY__"
            if key not in grouped:
                grouped[key] = {
                    "normalized_variant": key,
                    "sample_raw_value": res.raw_value,
                    "count": 0,
                    "suggested_code": res.canonical_code,
                    "confidence_score": res.confidence_score,
                }
            grouped[key]["count"] += 1

        for item in grouped.values():
            existing = self.con.execute(
                "SELECT occurrence_count, status FROM governance.steward_review_queue WHERE normalized_variant = ?",
                [item["normalized_variant"]],
            ).fetchone()
            if existing:
                new_count = int(existing[0]) + item["count"]
                self.con.execute(
                    "UPDATE governance.steward_review_queue SET occurrence_count = ? WHERE normalized_variant = ?",
                    [new_count, item["normalized_variant"]],
                )
            else:
                self.con.execute(
                    """
                    INSERT INTO governance.steward_review_queue (
                        normalized_variant, sample_raw_value, occurrence_count,
                        suggested_code, confidence_score, status
                    ) VALUES (?, ?, ?, ?, ?, 'PENDING')
                    """,
                    [
                        item["normalized_variant"],
                        item["sample_raw_value"],
                        item["count"],
                        item["suggested_code"],
                        item["confidence_score"],
                    ],
                )
        return len(grouped)

    def approve_variant(self, normalized_variant: str, approved_code: str, steward_name: str) -> None:
        now = datetime.utcnow()
        self.con.execute(
            """
            UPDATE governance.steward_review_queue
            SET status = 'APPROVED', suggested_code = ?, reviewed_by = ?, reviewed_at = ?
            WHERE normalized_variant = ?
            """,
            [approved_code, steward_name, now, normalized_variant],
        )
        self.con.execute(
            """
            INSERT OR REPLACE INTO mdm.alias_dictionary (normalized_variant, canonical_code, source_rule, created_at)
            VALUES (?, ?, ?, ?)
            """,
            [normalized_variant, approved_code, f"STEWARD:{steward_name}", now],
        )
