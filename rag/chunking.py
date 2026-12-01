"""Troceado consciente de la estructura.

- Markdown: secciones por encabezados ATX (# .. ######). Se conserva la ruta
  de encabezados (p. ej. ["Guía", "Instalación en Linux"]).
- PDF / texto plano: pseudo-encabezados (líneas cortas en mayúsculas o
  numeradas) o, si no hay, bloques por párrafos.
- Si una sección supera max_words se subdivide por párrafos/frases con
  solapamiento (overlap_words).
- Cada chunk lleva metadatos de origen: source, title, headers, header_path,
  level, chunk_index, word_count.
"""
import os
import re
from dataclasses import dataclass, field

HEADER_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
# Pseudo-encabezados para PDFs: "1. Título", "I. Título", MAYÚSCULAS cortas, Title Case corto
PSEUDO_PATTERNS = [
    re.compile(r"^\d+(\.\d+)*\.?\s+[A-ZÁÉÍÓÚÑ][\w\s\-:]{3,60}$"),
    re.compile(r"^[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s\-:]{4,60}$"),
]

MAX_WORDS_DEFAULT = 280
OVERLAP_DEFAULT = 50


@dataclass
class Section:
    headers: list  # lista de (level, title)
    lines: list = field(default_factory=list)


def _is_pseudo_header(line: str) -> bool:
    s = line.strip()
    if not s or len(s) > 70 or len(s.split()) > 9:
        return False
    if s.endswith(".") and len(s.split()) > 6:
        return False
    return any(p.match(s) for p in PSEUDO_PATTERNS)


def _word_count(text: str) -> int:
    return len(text.split())


def _split_sentences(paragraph: str) -> list:
    parts = re.split(r"(?<=[.!?;:])\s+(?=[A-ZÁÉÍÓÚÑ0-9«\"“])", paragraph.strip())
    return [p for p in (x.strip() for x in parts) if p]


def split_with_overlap(words: list, max_words: int, overlap: int) -> list:
    """Ventana deslizante por palabras (no por caracteres)."""
    if len(words) <= max_words:
        return [" ".join(words)]
    out, step = [], max(1, max_words - overlap)
    i = 0
    while i < len(words):
        out.append(" ".join(words[i : i + max_words]))
        if i + max_words >= len(words):
            break
        i += step
    return out


def _subdivide(text: str, max_words: int, overlap: int) -> list:
    if _word_count(text) <= max_words:
        return [text.strip()]
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    # Agrupa párrafos hasta max_words
    groups, cur, cur_n = [], [], 0
    for p in paragraphs:
        n = _word_count(p)
        if n > max_words:
            # párrafo largo: por frases y luego por palabras
            if cur:
                groups.append(" ".join(cur))
                cur, cur_n = [], 0
            acc, acc_n = [], 0
            for sent in _split_sentences(p):
                sn = _word_count(sent)
                if sn > max_words:
                    if acc:
                        groups.append(" ".join(acc))
                        acc, acc_n = [], 0
                    groups.extend(split_with_overlap(sent.split(), max_words, overlap))
                elif acc_n + sn > max_words:
                    groups.append(" ".join(acc))
                    acc, acc_n = [sent], sn
                else:
                    acc.append(sent)
                    acc_n += sn
            if acc:
                groups.append(" ".join(acc))
        elif cur_n + n > max_words and cur:
            groups.append("\n\n".join(cur))
            cur, cur_n = [p], n
        else:
            cur.append(p)
            cur_n += n
    if cur:
        groups.append("\n\n".join(cur))
    # Aplica solapamiento entre grupos consecutivos
    if overlap > 0 and len(groups) > 1:
        overlapped = [groups[0]]
        for g in groups[1:]:
            prev_words = overlapped[-1].split()
            prefix = " ".join(prev_words[-overlap:]) if len(prev_words) > overlap else overlapped[-1]
            overlapped.append(prefix + "\n\n" + g if prefix not in g else g)
        return overlapped
    return groups


def chunk_markdown(text: str, source: str, max_words=MAX_WORDS_DEFAULT, overlap=OVERLAP_DEFAULT) -> list:
    lines = text.splitlines()
    # título: primer H1 o nombre de fichero
    title = os.path.basename(source)
    for ln in lines:
        m = HEADER_RE.match(ln.strip())
        if m and len(m.group(1)) == 1:
            title = m.group(2).strip()
            break
    sections, stack, buf = [], [], []

    def flush():
        if buf and "".join(buf).strip():
            sections.append(Section(headers=list(stack), lines=list(buf)))
        buf.clear()

    for ln in lines:
        m = HEADER_RE.match(ln.strip())
        if m:
            flush()
            level = len(m.group(1))
            htitle = m.group(2).strip()
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, htitle))
            buf.append(ln)
        else:
            buf.append(ln)
    flush()
    if not sections:  # sin encabezados
        sections.append(Section(headers=[], lines=lines))

    chunks = []
    for sec in sections:
        body = "\n".join(sec.lines).strip()
        if not body:
            continue
        headers_only = [t for _, t in sec.headers]
        level = sec.headers[-1][0] if sec.headers else 0
        for piece in _subdivide(body, max_words, overlap):
            chunks.append(
                {
                    "source": source,
                    "title": title,
                    "headers": headers_only,
                    "header_path": " > ".join(headers_only) if headers_only else "",
                    "level": level,
                    "text": piece,
                    "word_count": _word_count(piece),
                }
            )
    # chunk_index global por documento
    for i, c in enumerate(chunks):
        c["chunk_index"] = i
    return chunks


def chunk_plain_text(text: str, source: str, max_words=MAX_WORDS_DEFAULT, overlap=OVERLAP_DEFAULT) -> list:
    lines = [ln.rstrip() for ln in text.splitlines()]
    title = os.path.basename(source).rsplit(".", 1)[0].replace("-", " ").replace("_", " ")
    # primera línea no vacía como título candidato
    for ln in lines:
        if ln.strip():
            title = ln.strip()[:80]
            break
    sections, cur_headers, buf = [], [], []
    for ln in lines:
        if _is_pseudo_header(ln):
            if "".join(buf).strip():
                sections.append(Section(headers=[(2, h) for h in cur_headers], lines=list(buf)))
                buf.clear()
            cur_headers = (cur_headers + [ln.strip()])[-3:]
            buf.append(ln)
        else:
            buf.append(ln)
    if "".join(buf).strip() or not sections:
        sections.append(Section(headers=[(2, h) for h in cur_headers], lines=list(buf)))

    chunks = []
    for sec in sections:
        body = "\n".join(sec.lines).strip()
        if not body:
            continue
        headers_only = [t for _, t in sec.headers]
        for piece in _subdivide(body, max_words, overlap):
            chunks.append(
                {
                    "source": source,
                    "title": title,
                    "headers": headers_only,
                    "header_path": " > ".join(headers_only) if headers_only else "",
                    "level": 2 if headers_only else 0,
                    "text": piece,
                    "word_count": _word_count(piece),
                }
            )
    for i, c in enumerate(chunks):
        c["chunk_index"] = i
    return chunks
