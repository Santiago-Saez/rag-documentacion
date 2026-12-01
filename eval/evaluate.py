"""Evaluación del RAG: 20 preguntas, métricas y abstención. Solo stdlib.

Uso:
    python3 -m rag.cli ingest --docs docs --db indice.sqlite
    python3 eval/evaluate.py --db indice.sqlite --top-k 5
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rag.qa import answer
from rag.store import load_index
from rag.tokenizer import normalize


def norm(s: str) -> str:
    return normalize(s)


def score_one(item: dict, result: dict) -> dict:
    ans = result["answer"]
    ans_n = norm(ans)
    evid = " ".join(h.get("text", "") for h in result.get("hits", []))
    evid_n = norm(evid)
    combined = ans_n + "\n" + evid_n
    if not item["answerable"]:
        ok = "no lo se" in ans_n  # "No lo sé con el contexto disponible."
        return {"ok": ok, "motivo": "abstencion_correcta" if ok else "no_se_abstuvo", "respuesta": ans}
    kws = [norm(k) for k in item.get("keywords", [])]
    hits = sum(1 for k in kws if k and k in combined)
    recall = hits / max(1, len(kws))
    has_cite = bool(result.get("citations")) and ("[" in ans or "§" in ans or "fragmento" in ans_n)
    ok = recall >= 0.5 and has_cite
    return {"ok": ok, "recall_kw": recall, "con_cita": has_cite, "respuesta": ans}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="indice.sqlite")
    ap.add_argument("--preguntas", default=os.path.join(os.path.dirname(__file__), "preguntas.json"))
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--salida", default="")
    args = ap.parse_args()

    with open(args.preguntas, encoding="utf-8") as f:
        dataset = json.load(f)
    index = load_index(args.db)
    detalles, n_ok = [], 0
    for item in dataset:
        res = answer(item["pregunta"], index, top_k=args.top_k)
        sc = score_one(item, res)
        n_ok += 1 if sc["ok"] else 0
        fuentes = [f"{h['source']}§{h.get('header_path','')}" for h in res.get("hits", [])[:2]]
        detalles.append(
            {
                "id": item["id"],
                "pregunta": item["pregunta"],
                "esperada": item["respuesta_esperada"],
                "ok": sc["ok"],
                **{k: v for k, v in sc.items() if k != "respuesta"},
                "fuentes_top": fuentes,
            }
        )
        marca = "OK " if sc["ok"] else "FAIL"
        print(f"[{marca}] Q{item['id']:02d} {item['pregunta']}")
        print(f"       -> {' '.join(res['answer'].split())[:220]}")
        if not sc["ok"]:
            print(f"       esperada: {item['respuesta_esperada']} | detalle={sc}")

    total = len(dataset)
    acc = n_ok / total
    # abstención: sobre las no respondibles
    no_ans = [d for d, it in zip(detalles, dataset) if not it["answerable"]]
    abs_ok = sum(1 for d in no_ans if d["ok"])
    print(f"\nExactitud: {n_ok}/{total} = {acc:.1%}")
    print(f"Abstención correcta: {abs_ok}/{len(no_ans)}")
    print("Criterio: respondible OK si recall_keywords>=50% y hay cita; no-respondible OK si dice que no lo sabe.")
    if args.salida:
        with open(args.salida, "w", encoding="utf-8") as f:
            json.dump({"exactitud": acc, "detalles": detalles}, f, ensure_ascii=False, indent=2)
        print(f"Informe en {args.salida}")
    if acc < 1.0:
        sys.exit(1 if acc < 0.7 else 0)


if __name__ == "__main__":
    main()
