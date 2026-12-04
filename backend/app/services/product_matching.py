import re
from difflib import SequenceMatcher
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Product

def _normalize(value: str) -> str:
    value = value.casefold().strip()
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return " ".join(value.split())

def _score(query: str, candidate: str) -> float:
    query_n = _normalize(query)
    candidate_n = _normalize(candidate)
    if not query_n or not candidate_n:
        return 0.0
    if query_n == candidate_n:
        return 1.0
    if candidate_n in query_n:
        return 0.9
    if query_n in candidate_n:
        return 0.84
    query_tokens = set(query_n.split())
    candidate_tokens = set(candidate_n.split())
    overlap = len(query_tokens & candidate_tokens) / max(len(query_tokens), 1)
    return max(SequenceMatcher(None, query_n, candidate_n).ratio(), overlap * 0.88)

def match_product(db: Session, store_id: int, product_text: str) -> dict:
    products = db.scalars(select(Product).where(Product.store_id == store_id).order_by(Product.name)).all()
    scored = []
    for product in products:
        confidence = max((_score(product_text, alias) for alias in [product.name, *(product.aliases or [])]), default=0.0)
        if confidence >= 0.45:
            scored.append({"product": product, "confidence": round(confidence, 3)})
    scored.sort(key=lambda item: (-item["confidence"], item["product"].name))
    if not scored:
        return {"status": "unmatched", "candidates": []}
    top = scored[0]
    second = scored[1] if len(scored) > 1 else None
    ambiguous = top["confidence"] < 0.82 or (second is not None and top["confidence"] - second["confidence"] < 0.12)
    candidates = [
        {"product_id": item["product"].id, "name": item["product"].name, "unit": item["product"].unit, "confidence": item["confidence"]}
        for item in scored[:5]
    ]
    return {"status": "ambiguous" if ambiguous else "matched", "candidates": candidates}
