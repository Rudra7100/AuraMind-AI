import hashlib
import io
import json
import math
from functools import lru_cache

from database import db


@lru_cache(maxsize=1)
def model():
    from fastembed import TextEmbedding
    return TextEmbedding("BAAI/bge-small-en-v1.5")


def embed(texts):
    return [v.tolist() for v in model().embed(texts)]


def pages(name, data):
    """Return [(page_number or None, text)]."""
    if name.lower().endswith(".pdf"):
        if not data.startswith(b"%PDF"):
            raise ValueError("This is not a valid PDF.")
        from pypdf import PdfReader
        found = [(n, p.extract_text() or "") for n, p in enumerate(PdfReader(io.BytesIO(data)).pages, 1)]
    else:
        found = [(None, data.decode("utf-8"))]
    return [(n, t) for n, t in found if t.strip()]


def chunk(text, size=180, overlap=30):
    words = text.split()
    return [" ".join(words[i:i + size]) for i in range(0, max(len(words) - overlap, 1), size - overlap) if words]


def add(name, data, embedder=embed, path=None):
    digest = hashlib.sha256(data).hexdigest()
    if db.run("SELECT id FROM documents WHERE hash=?", (digest,), path):
        return 0
    parts = [(n, c) for n, t in pages(name, data) for c in chunk(t)]
    if not parts:
        raise ValueError("No readable text. Scanned PDFs need OCR, which is not supported.")
    if len(parts) > 800:
        raise ValueError("Document is too long.")
    vectors = embedder([c for _, c in parts])
    doc = db.run("INSERT INTO documents(name,hash) VALUES(?,?)", (name, digest), path)
    for (page, text), vec in zip(parts, vectors):
        db.run("INSERT INTO document_chunks(document_id,page,content,embedding) VALUES(?,?,?,?)",
               (doc, page, text, json.dumps(vec)), path)
    return len(parts)


def cosine(a, b):
    norm = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0


def search(query, ids, k=5, embedder=embed, path=None):
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    rows = db.run("SELECT c.*, d.name FROM document_chunks c JOIN documents d ON d.id=c.document_id "
                  f"WHERE d.id IN ({marks})", tuple(ids), path)
    q = embedder([query])[0]
    return sorted(rows, key=lambda r: -cosine(q, json.loads(r["embedding"])))[:k]
