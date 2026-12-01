"""CLI: ingest / ask / stats. Solo stdlib."""
import argparse
import json
import os
import sys

from .qa import answer
from .retrieval import hybrid_search
from .store import build_index, load_index


def cmd_ingest(args):
    info = build_index(args.docs, args.db)
    print(f"Indexados {info['chunks']} fragmentos de {info['files']} ficheros -> {args.db}")


def cmd_ask(args):
    index = load_index(args.db)
    if args.hibrido == "vector":
        from .retrieval import query_vector, vector_scores
        import math
        from collections import Counter
        from .tokenizer import tokenize
        idf = {t: v[1] for t, v in index["vocab"].items()}
        dim = int(index["meta"].get("dim", 256))
        toks = tokenize(args.pregunta)
        tf = Counter(toks)
        weights = {t: (1 + math.log(c)) * idf[t] for t, c in tf.items() if t in idf}
        from . import embeddings
        qvec = embeddings.embed_tokens(weights, dim) if weights else [0.0] * dim
        vs = vector_scores(qvec, index["vectors"])
        by_id = {c["id"]: c for c in index["chunks"]}
        hits = sorted(vs.items(), key=lambda x: -x[1])[: args.top_k]
        for cid, s in hits:
            c = by_id[cid]
            print(f"[{s:.3f}] {c['source']} § {c.get('header_path','')} :: {' '.join(c['text'].split())[:200]}")
        return
    res = answer(args.pregunta, index, top_k=args.top_k)
    print(res["answer"])
    if res["citations"]:
        print("\nFuentes:")
        for c in res["citations"]:
            print(f"  [{c['n']}] {c['source']} § {c['header_path']} (cos={c['cosine']} bm25={c['bm25']})")


def main():
    ap = argparse.ArgumentParser(prog="rag", description="RAG sobre Markdown y PDF (stdlib)")
    sub = ap.add_subparsers(required=True)
    p = sub.add_parser("ingest", help="Indexa un directorio de .md/.pdf")
    p.add_argument("docs", nargs="?", default="docs")
    p.add_argument("--docs", dest="docs", default="docs")
    p.add_argument("--db", default="indice.sqlite")
    p.set_defaults(func=cmd_ingest)
    p2 = sub.add_parser("ask", help="Pregunta al índice")
    p2.add_argument("pregunta")
    p2.add_argument("--db", default="indice.sqlite")
    p2.add_argument("--top-k", type=int, default=5)
    p2.add_argument("--hibrido", default="rrf", choices=["rrf", "vector"])
    p2.set_defaults(func=cmd_ask)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
