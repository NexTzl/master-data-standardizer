import re
import unicodedata
from typing import List


NOISE_TOKENS = {"ltda", "sa", "com", "br", "www", "http", "https", "leads", "lead", "canal", "origem"}


def normalize_text(raw: str) -> str:
    """Normalizes free-text strings via NFKD ASCII folding, punctuation removal, and token cleanup."""
    if raw is None:
        return ""
    text = str(raw).strip().lower()
    if not text:
        return ""

    text = re.sub(r"https?://", " ", text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9\s]", " ", text)

    tokens: List[str] = [tok for tok in text.split() if tok not in NOISE_TOKENS]
    if not tokens:
        tokens = text.split()
    return " ".join(tokens)
