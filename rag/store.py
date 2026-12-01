"""Índice SQLite: chunks + embeddings + vocabulario/IDF."""
import json
import math
import os
import sqlite3
from collections import Counter

from . import chunking, embeddings
from .pdf_extract import extract_pdf_file
from .tokenizer import tokenize

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS chunks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source TEXT NOT NULL,
  title TEXT,
  headers TEXT,
  header_path TEXT,
  level INTEGER,
  chunk_index INTEGER,
  word_count INTEGER,
  text TEXT NOT NULL,
  tokens TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS vectors (
  chunk_id INTEGER PRIMARY KEY,
  vector BLOB NOT NULL,
  FOREIGN KEY(chunk_id) REFERENCES chunks(id)
);
CREATE TABLE IF NOT EXISTS vocab (
  term TEXT PRIMARY KEY,
  df INTEGER NOT NULL,
  idf REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_source ON chunks(source);
"""


def connect(db_path: str) -> sqlite3.Connection:
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def _load_file(path: str, docs_root: str) -> tuple:
    rel = os.path.relpath(path, docs_root)
    if path.lower().endswith(".md"):
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read()
        return rel, chunking.chunk_markdown(raw, rel)
    elif path.lower().endswith(".pdf"):
        raw = extract_pdf_file(path)
        return rel, chunking.chunk_plain_text(raw, rel)
    return None


def build_index(docs_dir: str, db_path: str, dim: int = 256) -> dict:
    if os.path.exists(db_path):
        os.remove(db_path)
    con = connect(db_path)
    files = []
    for root, _, names in os.walk(docs_dir):
        for nm in sorted(names):
            if nm.lower().endswith((".md", ".pdf")):
                files.append(os.path.join(root, nm))
    files.sort()
    all_chunks = []
    for fp in files:
        got = _load_file(fp, docs_dir)
        if not got:
            continue
        rel, chunks = got
        if not chunks:
            continue
        all_chunks.extend(chunks)

    if not all_chunks:
        raise ValueError(f"Sin documentos en {docs_dir}")

    # tokens por chunk + DF
    toks_list = [tokenize(c["text"]) for c in all_chunks]
    df = Counter()
    for toks in toks_list:
        for t in set(toks):
            df[t] += 1
    n = len(all_chunks)
    idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
    avgdl = sum(len(t) for t in toks_list) / max(1, n)

    with con:
        con.execute("DELETE FROM chunks")
        con.execute("DELETE FROM vectors")
        con.execute("DELETE FROM vocab")
        con.execute("INSERT INTO meta(key,value) VALUES('dim',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(dim),))
        con.execute("INSERT INTO meta(key,value) VALUES('count',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(n),))
        con.execute("INSERT INTO meta(key,value) VALUES('avgdl',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(avgdl),))
        con.executemany("INSERT INTO vocab(term,df,idf) VALUES(?,?,?)", [(t, df[t], idf[t]) for t in df])
        for chunk, toks in zip(all_chunks, toks_list):
            tf = Counter(toks)
            cur = con.execute(
                "INSERT INTO chunks(source,title,headers,header_path,level,chunk_index,word_count,text,tokens)"
                " VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    chunk["source"], chunk["title"], json.dumps(chunk["headers"], ensure_ascii=False),
                    chunk["header_path"], chunk["level"], chunk["chunk_index"],
                    chunk["word_count"], chunk["text"], " ".join(toks),
                ),
            )
            cid = cur.lastrowid
            weights = {t: (1 + math.log(c)) * idf[t] for t, c in tf.items() if t in idf}
            vec = embeddings.embed_tokens(weights, dim)
            con.execute("INSERT INTO vectors(chunk_id, vector) VALUES(?,?)", (cid, embeddings.pack_vector(vec)))
    con.close()
    return {"chunks": n, "files": len(files), "dim": dim, "avgdl": avgdl}


def load_index(db_path: str) -> dict:
    con = connect(db_path)
    chunks = [dict(r) for r in con.execute("SELECT * FROM chunks ORDER BY id").fetchall()]
    vecs = {r["chunk_id"]: embeddings.unpack_vector(r["vector"]) for r in con.execute("SELECT * FROM vectors")}
    vocab = {r["term"]: (r["df"], r["idf"]) for r in con.execute("SELECT * FROM vocab")}
    meta = {r["key"]: r["value"] for r in con.execute("SELECT * FROM meta")}
    con.close()
    return {"chunks": chunks, "vectors": vecs, "vocab": vocab, "meta": meta}
