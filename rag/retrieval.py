"""Recuperación híbrida: vectorial (coseno) + BM25, fusión RRF."""
import math
from collections import Counter

from . import embeddings
from .tokenizer import tokenize

K1 = 1.2
B = 0.75
RRF_K = 60


def bm25_scores(query_toks: list, chunks: list, avgdl: float, n: int, idf: dict) -> dict:
    scores = {}
    for c in chunks:
        toks = c["tokens"].split() if isinstance(c["tokens"], str) else []
        dl = len(toks) or 1
        tf = Counter(toks)
        s = 0.0
        for t in query_toks:
            f = tf.get(t, 0)
            if f == 0:
                continue
            w = idf.get(t, 0.0)
            denom = f + K1 * (1 - B + B * dl / avgdl)
            s += w * (f * (K1 + 1) / denom)
        scores[c["id"]] = s
    return scores


def vector_scores(query_vec: list, vectors: dict) -> dict:
    return {cid: embeddings.cosine(query_vec, v) for cid, v in vectors.items()}


def query_vector(query: str, idf: dict, dim: int) -> list:
    toks = tokenize(query)
    tf = Counter(toks)
    weights = {t: (1 + math.log(c)) * idf[t] for t, c in tf.items() if t in idf}
    if not weights:  # consulta sin vocabulario: vector nulo
        return [0.0] * dim
    return embeddings.embed_tokens(weights, dim)


def rrf_fuse(rankings: list, k: int = RRF_K) -> dict:
    """rankings: lista de listas de ids ordenados (mejor primero)."""
    fused = {}
    for ranking in rankings:
        for rank, cid in enumerate(ranking, start=1):
            fused[cid] = fused.get(cid, 0.0) + 1.0 / (k + rank)
    return fused


def hybrid_search(query: str, index: dict, top_k: int = 5, overfetch: int = 20) -> list:
    chunks = index["chunks"]
    vectors = index["vectors"]
    idf = {t: v[1] for t, v in index["vocab"].items()}
    n = len(chunks)
    avgdl = float(index["meta"].get("avgdl", 100) or 100)
    dim = int(index["meta"].get("dim", 256))

    qtoks = tokenize(query)
    qvec = query_vector(query, idf, dim)
    vs = vector_scores(qvec, vectors)
    bs = bm25_scores(qtoks, chunks, avgdl, n, idf)

    v_rank = [cid for cid, _ in sorted(vs.items(), key=lambda x: -x[1])[:overfetch]]
    b_rank = [cid for cid, _ in sorted(bs.items(), key=lambda x: -x[1])[:overfetch]]
    # solo candidatos BM25>0 para no contaminar con ceros; vector siempre aporta
    b_rank_nz = [cid for cid in b_rank if bs.get(cid, 0) > 0] or b_rank[:5]

    fused = rrf_fuse([v_rank, b_rank_nz])
    by_id = {c["id"]: c for c in chunks}
    ranked = sorted(fused.items(), key=lambda x: -x[1])[:top_k]
    out = []
    for cid, rrf in ranked:
        out.append(
            {
                **by_id[cid],
                "rrf": rrf,
                "bm25": bs.get(cid, 0.0),
                "cosine": vs.get(cid, 0.0),
            }
        )
    return out
