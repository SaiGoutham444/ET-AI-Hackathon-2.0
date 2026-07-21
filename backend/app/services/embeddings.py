from __future__ import annotations
import hashlib
import math
from typing import List

_model = None


def _try_load():
    global _model
    if _model is not None:
        return _model
    try:
        from sentence_transformers import SentenceTransformer
        from ..config import settings
        _model = SentenceTransformer(settings.embed_model)
    except Exception:
        _model = "fallback"
    return _model


def _hash_embed(text: str, dim: int = 384) -> List[float]:
    """Deterministic fallback embedding using SHA-256 hash buckets."""
    text = (text or "").lower()
    vec = [0.0] * dim
    tokens = [t for t in text.split() if t]
    if not tokens:
        return vec
    for tok in tokens:
        h = hashlib.sha256(tok.encode("utf-8")).digest()
        for i, b in enumerate(h):
            vec[i % dim] += (b / 255.0) - 0.5
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def embed(texts: List[str]) -> List[List[float]]:
    model = _try_load()
    if model == "fallback":
        return [_hash_embed(t) for t in texts]
    vectors = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    return [list(map(float, v)) for v in vectors]


def embed_one(text: str) -> List[float]:
    return embed([text])[0]
