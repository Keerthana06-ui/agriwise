"""Retrieval-Augmented Generation helpers: chunk -> embed/score -> retrieve."""
import math
import re
from collections import Counter

EMBED_MODEL = "gemini-embedding-2"
DEFAULT_QUERY = "soil pH nitrogen phosphorus potassium crop irrigation fertilizer pest disease"


def chunk_text(text: str, size: int = 500, overlap: int = 100) -> list:
    """Split text into overlapping chunks so no fact is lost at a boundary."""
    text = re.sub(r"[ \t]+", " ", text).strip()
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        if start + size >= len(text):
            break
        start += size - overlap
    return chunks


def _cosine(a, b) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def _keyword_scores(chunks, query):
    """TF-IDF keyword scoring, used if embeddings are unavailable."""
    docs = [Counter(re.findall(r"\w+", c.lower())) for c in chunks]
    terms = set(re.findall(r"\w+", query.lower()))
    scores = []
    for doc in docs:
        score = 0.0
        for t in terms:
            df = sum(1 for d in docs if t in d)
            if t in doc:
                score += (1 + math.log(doc[t])) * (math.log((1 + len(docs)) / (1 + df)) + 1)
        scores.append(score)
    return scores


def retrieve(pdf_text: str, question: str, client=None, top_k: int = 3):
    """Return (list of (chunk_number, chunk), method) for the most relevant chunks."""
    chunks = chunk_text(pdf_text)
    query = question.strip() or DEFAULT_QUERY
    if not question.strip():
        top_k = max(top_k, 6)  # full advice needs wider context
    method = "keyword search"
    scores = None
    if client is not None:
        try:
            def embed(t):
                return client.models.embed_content(model=EMBED_MODEL, contents=t).embeddings[0].values
            q = embed(query)
            scores = [_cosine(q, embed(c)) for c in chunks]
            method = "embedding search"
        except Exception:
            scores = None
    if scores is None:
        scores = _keyword_scores(chunks, query)
    best = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:top_k]
    return [(i + 1, chunks[i]) for i in sorted(best)], method
