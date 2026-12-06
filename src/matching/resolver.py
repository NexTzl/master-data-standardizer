from dataclasses import dataclass
from datetime import datetime
from difflib import SequenceMatcher
from typing import Dict, List, Tuple
from src.utils.db import UnifiedDBConnection
from src.normalization.text_cleaner import normalize_text


DEFAULT_CANONICAL_CATALOG: List[Tuple[str, str, str]] = [
    ("SRC_PORTAL_ZAP", "Portal ZAP Imóveis", "Real Estate Portal"),
    ("SRC_PORTAL_VIVAREAL", "Portal VivaReal", "Real Estate Portal"),
    ("SRC_PORTAL_OLX", "Portal OLX Imóveis", "Real Estate Portal"),
    ("SRC_PORTAL_IMOVELWEB", "Portal Imovelweb", "Real Estate Portal"),
    ("SRC_META_ADS", "Meta Ads (Facebook / Instagram)", "Paid Social"),
    ("SRC_GOOGLE_ADS", "Google Ads Search", "Paid Search"),
    ("SRC_ORGANIC_SITE", "Website Orgânico", "Organic"),
    ("SRC_WHATSAPP_DIRECT", "WhatsApp Direto", "Direct Messaging"),
    ("SRC_REFERRAL", "Indicação / Carteira", "Referral"),
    ("SRC_OFFLINE_SIGNAGE", "Placa / Plantão Físico", "Offline"),
]

DEFAULT_ALIASES: Dict[str, str] = {
    "zap": "SRC_PORTAL_ZAP",
    "zap imoveis": "SRC_PORTAL_ZAP",
    "portal zap": "SRC_PORTAL_ZAP",
    "vivareal": "SRC_PORTAL_VIVAREAL",
    "viva real": "SRC_PORTAL_VIVAREAL",
    "olx": "SRC_PORTAL_OLX",
    "imovelweb": "SRC_PORTAL_IMOVELWEB",
    "imovel web": "SRC_PORTAL_IMOVELWEB",
    "facebook": "SRC_META_ADS",
    "instagram": "SRC_META_ADS",
    "meta ads": "SRC_META_ADS",
    "face ads": "SRC_META_ADS",
    "insta": "SRC_META_ADS",
    "google": "SRC_GOOGLE_ADS",
    "google ads": "SRC_GOOGLE_ADS",
    "adwords": "SRC_GOOGLE_ADS",
    "site": "SRC_ORGANIC_SITE",
    "site organico": "SRC_ORGANIC_SITE",
    "whatsapp": "SRC_WHATSAPP_DIRECT",
    "whats": "SRC_WHATSAPP_DIRECT",
    "wpp": "SRC_WHATSAPP_DIRECT",
    "indicacao": "SRC_REFERRAL",
    "carteira": "SRC_REFERRAL",
    "placa": "SRC_OFFLINE_SIGNAGE",
    "plantao": "SRC_OFFLINE_SIGNAGE",
}


@dataclass
class ResolutionResult:
    raw_value: str
    normalized_value: str
    canonical_code: str
    canonical_label: str
    match_method: str
    confidence_score: float


class MasterDataResolver:
    """Resolves messy free-text variants to canonical master codes using rules + fuzzy scoring."""

    def __init__(self, con: UnifiedDBConnection, auto_approve_threshold: float = 0.88):
        self.con = con
        self.auto_approve_threshold = auto_approve_threshold
        self._seed_defaults()

    def _seed_defaults(self) -> None:
        for code, label, cat in DEFAULT_CANONICAL_CATALOG:
            self.con.execute(
                """
                INSERT OR IGNORE INTO mdm.canonical_catalog (canonical_code, canonical_label, category, is_active)
                VALUES (?, ?, ?, TRUE)
                """,
                [code, label, cat],
            )
        now = datetime.utcnow()
        for alias, code in DEFAULT_ALIASES.items():
            norm_alias = normalize_text(alias)
            self.con.execute(
                """
                INSERT OR IGNORE INTO mdm.alias_dictionary (normalized_variant, canonical_code, source_rule, created_at)
                VALUES (?, ?, 'SEED_RULE', ?)
                """,
                [norm_alias, code, now],
            )

    @staticmethod
    def _hybrid_similarity(a: str, b: str) -> float:
        if not a or not b:
            return 0.0
        seq_score = SequenceMatcher(None, a, b).ratio()
        tokens_a = set(a.split())
        tokens_b = set(b.split())
        union = tokens_a | tokens_b
        jaccard = (len(tokens_a & tokens_b) / len(union)) if union else 0.0
        return round(0.65 * seq_score + 0.35 * jaccard, 4)

    def resolve(self, raw_value: str) -> ResolutionResult:
        norm = normalize_text(raw_value)
        if not norm:
            return ResolutionResult(
                raw_value=str(raw_value),
                normalized_value="",
                canonical_code="SRC_UNCLASSIFIED",
                canonical_label="Não Classificado",
                match_method="EMPTY_INPUT",
                confidence_score=0.0,
            )

        catalog_rows = self.con.execute(
            "SELECT canonical_code, canonical_label FROM mdm.canonical_catalog WHERE is_active = TRUE"
        ).fetchall()
        catalog_map = {r[0]: r[1] for r in catalog_rows}

        alias_rows = self.con.execute(
            "SELECT normalized_variant, canonical_code FROM mdm.alias_dictionary"
        ).fetchall()
        alias_map = {r[0]: r[1] for r in alias_rows}

        if norm in alias_map:
            code = alias_map[norm]
            return ResolutionResult(
                raw_value=raw_value,
                normalized_value=norm,
                canonical_code=code,
                canonical_label=catalog_map.get(code, code),
                match_method="EXACT_ALIAS",
                confidence_score=1.0,
            )

        best_code = "SRC_UNCLASSIFIED"
        best_score = 0.0

        candidates: List[Tuple[str, str]] = list(alias_map.items()) + [
            (normalize_text(label), code) for code, label in catalog_map.items()
        ]
        for candidate_text, code in candidates:
            score = self._hybrid_similarity(norm, candidate_text)
            if score > best_score:
                best_score = score
                best_code = code

        if best_score >= self.auto_approve_threshold:
            return ResolutionResult(
                raw_value=raw_value,
                normalized_value=norm,
                canonical_code=best_code,
                canonical_label=catalog_map.get(best_code, best_code),
                match_method="FUZZY_AUTO",
                confidence_score=best_score,
            )

        return ResolutionResult(
            raw_value=raw_value,
            normalized_value=norm,
            canonical_code=best_code if best_score >= 0.50 else "SRC_UNCLASSIFIED",
            canonical_label=catalog_map.get(best_code, "Não Classificado") if best_score >= 0.50 else "Não Classificado",
            match_method="PENDING_REVIEW",
            confidence_score=best_score,
        )
