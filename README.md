# RAG sobre Markdown y PDF (sin dependencias)

Preguntas y respuestas sobre un directorio de documentos `.md` y `.pdf`, con
citas al fragmento exacto. Solo Python 3.10+ de la biblioteca estándar
(`sqlite3`, `zlib`, `hashlib`, `struct`, `re`).

```
docs/ ──ingest──▶ indice.sqlite ──ask──▶ respuesta con citas [1][2]
```

## Uso rápido

```bash
cd rag-documentacion
python3 tools/make_pdfs.py            # regenera los 2 PDFs de ejemplo
python3 -m rag.cli ingest --docs docs --db indice.sqlite
python3 -m rag.cli ask "¿En qué puerto escucha por defecto?" --db indice.sqlite
python3 -m rag.cli ask "¿Cuánto cuesta el plan Pro?" --db indice.sqlite
python3 test_rag.py                   # 8 pruebas
python3 eval/evaluate.py --db indice.sqlite --top-k 5   # 20 preguntas
```

Ejemplo de respuesta:

```
Según la documentación:
- ## Autenticación Todas las peticiones a la API requieren cabecera
  `Authorization: Bearer <TOKEN>`. ... [1] 03-api.md § «Referencia de la API > Autenticación» (fragmento 1)
```

Si no hay contexto suficiente, responde literalmente:

```
No lo sé con el contexto disponible.
```

## Cómo funciona

1. **Troceado consciente de la estructura** (`rag/chunking.py`):
   Markdown se corta por encabezados ATX (`#`..`######`), conservando la ruta
   (`Guía > Instalación en Linux`) y metadatos (`source`, `title`, `headers`,
   `header_path`, `chunk_index`, `word_count`). PDF se extrae con
   `rag/pdf_extract.py` (operadores `Tj/TJ`, `FlateDecode` vía `zlib`) y se
   corta por pseudo-encabezados o párrafos. Nada se corta por caracteres:
   las secciones largas se subdividen por párrafos/frases hasta `max_words=280`
   con solapamiento de 50 palabras (`split_with_overlap`).

2. **Embeddings en SQLite** (`rag/embeddings.py`, `rag/store.py`):
   cada token tiene un vector pseudo-aleatorio determinista (hash → `random.gauss`);
   el chunk es la media ponderada TF-IDF, normalizada L2 (`dim=256`, blob
   `float32` en tabla `vectors`). La consulta usa el mismo IDF del corpus.
   Búsqueda por similitud coseno (producto escalar) en memoria.
   Tablas: `chunks`, `vectors`, `vocab(term,df,idf)`, `meta`.

3. **Híbrido vectorial + BM25 con RRF** (`rag/retrieval.py`):
   BM25 clásico (`k1=1.2`, `b=0.75`) sobre los mismos tokens ES (normalización
   sin tildes, stopwords, stemming ligero) + coseno denso. Se toman los
   `top-20` de cada rama y se fusionan con RRF (`k=60`,
   `score = Σ 1/(k+rank)`).

4. **Respuesta con citas y abstención** (`rag/qa.py`):
   extractiva: cita hasta 3 fragmentos con `[n] fuente § «ruta» (fragmento i)`
   y un extracto literal ≤320 caracteres. Se abstiene si
   `bm25 < 0.8 y coseno < 0.10` en el mejor hit.

## Evaluación

`eval/preguntas.json`: 20 preguntas (17 respondibles + 3 no-respondibles),
cada una con `respuesta_esperada`, `keywords` y `fuente`.
`eval/evaluate.py` mide:

- respondible OK si `recall(keywords) ≥ 50%` en respuesta+evidencia **y** hay cita;
- no-respondible OK si dice “no lo sé”.

Estado actual: **20/20 (100%)**, abstención 3/3.

## Estructura

```
rag-documentacion/
├── docs/  01-instalacion.md 02-configuracion.md 03-api.md
│          04-mantenimiento.md 05-seguridad.pdf 06-facturacion.pdf
├── rag/
│   ├── tokenizer.py   ES: minúsculas, sin tildes, stopwords, stemming
│   ├── pdf_extract.py Tj/TJ/'/" + FlateDecode, solo stdlib
│   ├── chunking.py    por encabezados + solapamiento + metadatos
│   ├── embeddings.py  densos deterministas 256-d, coseno
│   ├── store.py       SQLite: chunks/vectors/vocab/meta
│   ├── retrieval.py   BM25 + vector, fusión RRF
│   ├── qa.py          extractiva con citas + abstención
│   └── cli.py         ingest / ask
├── eval/preguntas.json (20) + eval/evaluate.py
├── tools/make_pdfs.py generador de PDFs mínimos
├── test_rag.py (8 pruebas stdlib)
└── README.md
```

## Límites conocidos

- Los embeddings son deterministas por hash, no un modelo neuronal: captan
  solape léxico ponderado, no sinonimia profunda. BM25 compensa lo literal.
- El extractor PDF cubre los PDFs generados y la mayoría con texto simple;
  PDFs escaneados (imagen) o con CMaps complejos no se leen.
- El índice vive en un único SQLite: perfecto hasta decenas de miles de
  fragmentos; para millones convendría ANN (HNSW) o FTS5.
