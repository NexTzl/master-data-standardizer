from src.normalization.text_cleaner import normalize_text
from src.utils.db import get_connection
from src.matching.resolver import MasterDataResolver


def test_text_normalization():
    assert normalize_text("  WWW.ZAPIMOVEIS.COM.BR / Leads  ") == "zapimoveis"
    assert normalize_text("Indicação_Cliente!!") == "indicacao cliente"


def test_hybrid_resolution(tmp_path):
    con = get_connection(str(tmp_path / "mdm.duckdb"))
    resolver = MasterDataResolver(con, auto_approve_threshold=0.88)

    exact = resolver.resolve("Portal ZAP")
    assert exact.canonical_code == "SRC_PORTAL_ZAP"
    assert exact.match_method == "EXACT_ALIAS"
    assert exact.confidence_score == 1.0

    unknown = resolver.resolve("Outdoor SC-401")
    assert unknown.match_method == "PENDING_REVIEW"
    con.close()
