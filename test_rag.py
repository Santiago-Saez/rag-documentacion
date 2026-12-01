"""Pruebas del RAG sin dependencias (unittest)."""
import os
import sqlite3
import tempfile
import unittest

from rag import chunking, embeddings
from rag.pdf_extract import extract_pdf_file
from rag.qa import answer
from rag.retrieval import hybrid_search
from rag.store import build_index, load_index
from rag.tokenizer import tokenize

ROOT = os.path.dirname(os.path.abspath(__file__))


class TestChunking(unittest.TestCase):
    def test_por_encabezados_no_por_caracteres(self):
        md = "# T\n\nHola mundo.\n\n## A\n\nTexto A.\n\n## B\n\nTexto B.\n"
        chunks = chunking.chunk_markdown(md, "t.md", max_words=50, overlap=5)
        paths = [c["header_path"] for c in chunks]
        self.assertTrue(any("A" in p for p in paths))
        self.assertTrue(any("B" in p for p in paths))

    def test_solapamiento(self):
        words = [f"w{i}" for i in range(100)]
        parts = chunking.split_with_overlap(words, 30, 10)
        self.assertGreater(len(parts), 1)
        # la segunda ventana empieza con w20
        self.assertTrue(parts[1].split()[:5] == ["w20", "w21", "w22", "w23", "w24"])

    def test_metadatos_origen(self):
        chunks = chunking.chunk_markdown("# T\n\nHola.\n", "docs/x.md")
        c = chunks[0]
        for k in ("source", "title", "headers", "header_path", "chunk_index", "word_count", "text"):
            self.assertIn(k, c)


class TestEmbeddingsStore(unittest.TestCase):
    def test_embedding_normalizado_y_determinista(self):
        v1 = embeddings.embed_tokens({"hola": 1.0, "mundo": 0.5})
        v2 = embeddings.embed_tokens({"hola": 1.0, "mundo": 0.5})
        self.assertEqual(v1, v2)
        import math
        self.assertAlmostEqual(math.sqrt(sum(x * x for x in v1)), 1.0, places=5)

    def test_cosine(self):
        v = embeddings.embed_tokens({"a": 1.0})
        self.assertAlmostEqual(embeddings.cosine(v, v), 1.0, places=5)

    def test_pdf_extrae_texto(self):
        txt = extract_pdf_file(os.path.join(ROOT, "docs", "05-seguridad.pdf"))
        self.assertIn("admin", txt.lower())
        self.assertIn("90", txt)

    def test_tokenizer_es(self):
        self.assertIn("8000", tokenize("Puerto 8000"))
        self.assertNotIn("de", tokenize("casa de campo"))


class TestPipeline(unittest.TestCase):
    def test_ingest_recupera_y_cita(self):
        with tempfile.TemporaryDirectory() as td:
            db = os.path.join(td, "t.sqlite")
            info = build_index(os.path.join(ROOT, "docs"), db)
            self.assertGreater(info["chunks"], 5)
            index = load_index(db)
            hits = hybrid_search("puerto por defecto", index, top_k=3)
            self.assertEqual(len(hits), 3)
            self.assertIn("rrf", hits[0])
            res = answer("¿En qué puerto escucha por defecto?", index)
            self.assertIn("[1]", res["answer"])
            self.assertTrue(res["citations"])
            # abstención
            res2 = answer("receta de tortilla de patatas con cebolla", index)
            self.assertIn("No lo sé", res2["answer"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
