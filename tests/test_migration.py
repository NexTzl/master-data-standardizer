from src.utils.db import get_connection
from src.matching.resolver import MasterDataResolver
from src.migration.migrator import AuditableMigrator


def test_steward_approval_and_rollback(tmp_path):
    con = get_connection(str(tmp_path / "mdm_mig.duckdb"))
    resolver = MasterDataResolver(con, auto_approve_threshold=0.88)
    migrator = AuditableMigrator(con, resolver)

    batch_records = [
        {"record_id": "R-1", "entity_name": "Lead 1", "raw_lead_source": "ZAP"},
        {"record_id": "R-2", "entity_name": "Lead 2", "raw_lead_source": "Outdoor SC-401"},
    ]

    summary = migrator.migrate_records(batch_records, batch_id="B-001")
    assert summary["auto_standardized_records"] == 1
    assert summary["routed_to_steward_queue"] == 1

    migrator.queue.approve_variant("outdoor sc 401", "SRC_OFFLINE_SIGNAGE", "leandro.xavier")

    summary_2 = migrator.migrate_records(batch_records, batch_id="B-002")
    assert summary_2["auto_standardized_records"] == 2
    assert summary_2["routed_to_steward_queue"] == 0

    rolled_back = migrator.rollback_batch("B-002")
    assert rolled_back == 2
    con.close()
