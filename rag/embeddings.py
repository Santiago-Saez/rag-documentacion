"""Embeddings densos deterministas sin dependencias.

Idea: cada token tiene un vector pseudo-aleatorio fijo (derivado de su hash,
distribución normal). El embedding de un chunk es la media ponderada por
TF-IDF de sus vectores de token, normalizada L2. El de la consulta se calcula
igual con el IDF del corpus. Al ser determinista, indexar dos veces da los
mismos vectores y el coseno funciona sin descargar modelos.

No sustituye a un modelo neuronal, pero cumple el contrato del sistema
(embeddings densos en SQLite + similitud coseno) solo con stdlib.
Si hay `sentence-transformers` instalado se puede usar igualmente desde
fuera; el resto del pipeline no cambia.
"""
import hashlib
import math
import random
import struct

DIM_DEFAULT = 256


def token_seed(token: str) -> int:
    h = hashlib.sha256(token.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big")


def token_vector(token: str, dim: int = DIM_DEFAULT) -> list:
    rng = random.Random(token_seed(token))
    vec = [rng.gauss(0.0, 1.0) for _ in range(dim)]
    n = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / n for v in vec]


def embed_tokens(weighted_terms: dict, dim: int = DIM_DEFAULT) -> list:
    """weighted_terms: {token: peso}. Devuelve vector L2-normalizado."""
    acc = [0.0] * dim
    for tok, w in weighted_terms.items():
        if w == 0:
            continue
        tv = token_vector(tok, dim)
        for i in range(dim):
            acc[i] += w * tv[i]
    n = math.sqrt(sum(v * v for v in acc))
    if n == 0:
        return acc
    return [v / n for v in acc]


def pack_vector(vec: list) -> bytes:
    return struct.pack(f"<{len(vec)}f", *vec)


def unpack_vector(blob: bytes) -> list:
    n = len(blob) // 4
    return list(struct.unpack(f"<{n}f", blob))


def cosine(a: list, b: list) -> float:
    # vectores ya normalizados -> producto escalar
    return sum(x * y for x, y in zip(a, b))
