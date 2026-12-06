import os
import sqlite3
from typing import Any, Iterable, List, Optional, Tuple

try:
    import duckdb  # type: ignore
    HAS_DUCKDB = True
except ImportError:
    duckdb = None
    HAS_DUCKDB = False


class UnifiedDBConnection:
    """Thin database adapter supporting DuckDB (primary) with stdlib SQLite fallback."""

    def __init__(self, db_path: str):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        if HAS_DUCKDB:
            self.backend = "duckdb"
            # O DuckDB nomeia o banco pelo nome do arquivo. Um arquivo chamado
            # mdm.duckdb, governance.duckdb ou curated.duckdb colidiria com os schemas
            # de mesmo nome ("Ambiguous reference to catalog or schema"). Por isso o
            # arquivo e anexado com um alias fixo, independente do nome do arquivo.
            self._con = duckdb.connect()
            escaped = db_path.replace("'", "''")
            self._con.execute(f"ATTACH '{escaped}' AS mdm_store")
            self._con.execute("USE mdm_store")
        else:
            self.backend = "sqlite"
            self._con = sqlite3.connect(db_path)

    def _adapt_sql(self, sql: str) -> str:
        if self.backend == "duckdb":
            return sql
        # Map logical schemas to table prefixes in SQLite
        adapted = (
            sql.replace("mdm.", "mdm_")
            .replace("governance.", "governance_")
            .replace("curated.", "curated_")
        )
        return adapted

    def execute(self, sql: str, params: Optional[Iterable[Any]] = None):
        adapted = self._adapt_sql(sql)
        if self.backend == "duckdb":
            return self._con.execute(adapted, list(params) if params is not None else [])
        cur = self._con.cursor()
        cur.execute(adapted, tuple(params) if params is not None else ())
        self._con.commit()
        return cur

    def executemany(self, sql: str, rows: List[Tuple[Any, ...]]) -> None:
        adapted = self._adapt_sql(sql)
        if self.backend == "duckdb":
            self._con.executemany(adapted, rows)
            return
        cur = self._con.cursor()
        cur.executemany(adapted, rows)
        self._con.commit()

    def close(self) -> None:
        self._con.close()


DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS mdm.canonical_catalog (
        canonical_code VARCHAR PRIMARY KEY,
        canonical_label VARCHAR NOT NULL,
        category VARCHAR NOT NULL,
        is_active BOOLEAN DEFAULT TRUE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS mdm.alias_dictionary (
        normalized_variant VARCHAR PRIMARY KEY,
        canonical_code VARCHAR NOT NULL,
        source_rule VARCHAR NOT NULL,
        created_at TIMESTAMP NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS governance.steward_review_queue (
        normalized_variant VARCHAR PRIMARY KEY,
        sample_raw_value VARCHAR NOT NULL,
        occurrence_count BIGINT NOT NULL,
        suggested_code VARCHAR,
        confidence_score DOUBLE NOT NULL,
        status VARCHAR NOT NULL,
        reviewed_by VARCHAR,
        reviewed_at TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS governance.migration_audit_log (
        audit_id VARCHAR PRIMARY KEY,
        batch_id VARCHAR NOT NULL,
        migrated_at TIMESTAMP NOT NULL,
        record_id VARCHAR NOT NULL,
        raw_value VARCHAR NOT NULL,
        normalized_value VARCHAR NOT NULL,
        canonical_code VARCHAR NOT NULL,
        canonical_label VARCHAR NOT NULL,
        match_method VARCHAR NOT NULL,
        confidence_score DOUBLE NOT NULL
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS curated.standardized_records (
        record_id VARCHAR PRIMARY KEY,
        entity_name VARCHAR NOT NULL,
        raw_lead_source VARCHAR NOT NULL,
        canonical_code VARCHAR NOT NULL,
        canonical_label VARCHAR NOT NULL,
        match_method VARCHAR NOT NULL,
        confidence_score DOUBLE NOT NULL,
        last_batch_id VARCHAR NOT NULL,
        updated_at TIMESTAMP NOT NULL
    );
    """,
]


def get_connection(db_path: str) -> UnifiedDBConnection:
    con = UnifiedDBConnection(db_path)
    if con.backend == "duckdb":
        con.execute("CREATE SCHEMA IF NOT EXISTS mdm;")
        con.execute("CREATE SCHEMA IF NOT EXISTS governance;")
        con.execute("CREATE SCHEMA IF NOT EXISTS curated;")
    for stmt in DDL_STATEMENTS:
        con.execute(stmt)
    return con
