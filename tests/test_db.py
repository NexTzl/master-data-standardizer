import pytest

from src.utils.db import get_connection


@pytest.mark.parametrize("filename", ["mdm.duckdb", "governance.duckdb", "curated.duckdb", "qualquer-nome.duckdb"])
def test_db_filename_never_clashes_with_schema_names(tmp_path, filename):
    """Regressao: o DuckDB nomeia o banco pelo arquivo; nomes iguais aos schemas davam 'Ambiguous reference'."""
    con = get_connection(str(tmp_path / filename))
    tables = {
        row[0]
        for row in con.execute(
            "SELECT table_schema || '.' || table_name FROM information_schema.tables"
        ).fetchall()
    }
    assert {
        "mdm.canonical_catalog",
        "mdm.alias_dictionary",
        "governance.steward_review_queue",
        "governance.migration_audit_log",
        "curated.standardized_records",
    } <= tables
    con.close()


def test_data_persists_across_connections(tmp_path):
    path = str(tmp_path / "mdm.duckdb")
    con = get_connection(path)
    con.execute(
        "INSERT INTO curated.standardized_records VALUES (?, ?, ?, ?, ?, ?, ?, ?, now())",
        ["R-1", "Lead", "ZAP", "SRC_PORTAL_ZAP", "Portal ZAP", "EXACT_ALIAS", 1.0, "B-1"],
    )
    con.close()

    again = get_connection(path)
    assert again.execute("SELECT COUNT(*) FROM curated.standardized_records").fetchone()[0] == 1
    again.close()
