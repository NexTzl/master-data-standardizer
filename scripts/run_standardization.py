import argparse
import csv
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.utils.db import get_connection
from src.matching.resolver import MasterDataResolver
from src.migration.migrator import AuditableMigrator


def run(source_csv: str, db_path: str, auto_approve_threshold: float = 0.88) -> dict:
    batch_id = datetime.utcnow().strftime("MDM-%Y%m%dT%H%M%SZ")
    con = get_connection(db_path)

    with open(source_csv, "r", encoding="utf-8") as f:
        records = list(csv.DictReader(f))

    resolver = MasterDataResolver(con, auto_approve_threshold=auto_approve_threshold)
    migrator = AuditableMigrator(con, resolver)
    summary = migrator.migrate_records(records, batch_id=batch_id)

    distinct_after = con.execute(
        "SELECT COUNT(DISTINCT canonical_code) FROM curated.standardized_records"
    ).fetchone()[0]
    summary["distinct_canonical_categories_after"] = int(distinct_after)
    con.close()
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Master Data Standardization & Audit Pipeline.")
    parser.add_argument("--source", type=str, required=True, help="Input dirty CSV path")
    parser.add_argument("--db", type=str, default="data/mdm_governance.duckdb", help="DuckDB database path")
    parser.add_argument("--auto-approve-threshold", type=float, default=0.88)
    args = parser.parse_args()

    summary = run(args.source, args.db, args.auto_approve_threshold)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
