"""Respuesta extractiva con citas y abstención."""
from .retrieval import hybrid_search

NO_SE = "No lo sé con el contexto disponible."

COS_MIN = 0.10
BM25_MIN = 0.8


def _cite(r: dict, i: int) -> str:
    loc = f"{r['source']}"
    if r.get("header_path"):
        loc += f" § «{r['header_path']}»"
    loc += f" (fragmento {r.get('chunk_index', '?')})"
    return f"[{i+1}] {loc}"


def answer(query: str, index: dict, top_k: int = 5) -> dict:
    hits = hybrid_search(query, index, top_k=top_k)
    if not hits:
        return {"answer": NO_SE, "citations": [], "hits": []}
    best = max(hits, key=lambda h: (h["bm25"], h["cosine"]))
    # Abstención: sin solape léxico (BM25≈0) y sin similitud vectorial
    if best["bm25"] < BM25_MIN and best["cosine"] < COS_MIN:
        return {"answer": NO_SE, "citations": [], "hits": hits}
    # Evidencia útil: al menos 2 hits con algo de señal, o el mejor claramente bueno
    useful = [h for h in hits if h["bm25"] >= BM25_MIN or h["cosine"] >= COS_MIN][:3]
    if not useful:
        return {"answer": NO_SE, "citations": [], "hits": hits}

    lines = [f"Según la documentación:"]
    citations = []
    for i, h in enumerate(useful):
        excerpt = " ".join(h["text"].split())
        if len(excerpt) > 320:
            excerpt = excerpt[:320].rstrip() + "…"
        lines.append(f"- {excerpt} {_cite(h, i)}")
        citations.append(
            {
                "n": i + 1,
                "source": h["source"],
                "header_path": h.get("header_path", ""),
                "chunk_index": h.get("chunk_index"),
                "excerpt": excerpt,
                "bm25": round(h["bm25"], 3),
                "cosine": round(h["cosine"], 3),
            }
        )
    lines.append("\nSi necesitas el fragmento completo, revisa las fuentes citadas.")
    return {"answer": "\n".join(lines), "citations": citations, "hits": hits}
