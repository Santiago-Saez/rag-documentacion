"""Extracción de texto de PDFs con solo stdlib.

Soporta los PDFs de ejemplo del corpus (streams sin comprimir o con
FlateDecode, texto en operadores Tj / TJ / ' / ").
Para PDFs arbitrarios hace lo mejor posible sin dependencias.
"""
import re
import zlib

_STREAM_RE = re.compile(rb"stream\r?\n(.*?)endstream", re.DOTALL)
_FILTER_RE = re.compile(rb"/Filter\s*(/FlateDecode|/Fl\s|\[\s*/FlateDecode[^\]]*\])")
_ESCAPES = {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}


def _decode_stream(raw: bytes, header: bytes) -> bytes:
    if b"FlateDecode" in header or b"/Fl" in header:
        try:
            return zlib.decompress(raw)
        except Exception:
            return raw
    return raw


def _pdf_string_content(content: bytes) -> list:
    """Extrae literales (...) y hex <...> que preceden a operadores de texto."""
    texts = []
    # Literales con escapes y paréntesis anidados simples
    i, n = 0, len(content)
    while i < n:
        c = content[i : i + 1]
        if c == b"(":
            depth = 1
            j = i + 1
            buf = bytearray()
            while j < n and depth > 0:
                ch = content[j : j + 1]
                if ch == b"\\" and j + 1 < n:
                    nxt = chr(content[j + 1])
                    if nxt in _ESCAPES:
                        buf.extend(_ESCAPES[nxt].encode("latin-1"))
                    elif nxt.isdigit():
                        m = re.match(rb"[0-7]{1,3}", content[j + 1 : j + 4])
                        buf.append(int(m.group(0), 8) % 256)
                        j += len(m.group(0)) - 1
                    else:
                        buf.extend(nxt.encode("latin-1"))
                    j += 2
                    continue
                if ch == b"(":
                    depth += 1
                    buf.extend(b"(")
                elif ch == b")":
                    depth -= 1
                    if depth > 0:
                        buf.extend(b")")
                else:
                    buf.extend(ch)
                j += 1
            # ¿le sigue un operador de texto?
            tail = content[j : j + 10]
            if re.match(rb"\s*(\[.*?\]|[<\[\(].*?)?\s*(Tj|TJ|'|\")", tail, re.DOTALL) or re.match(
                rb"\s*(Tj|TJ|'|\")", tail
            ):
                try:
                    texts.append(buf.decode("utf-8", errors="replace"))
                except Exception:
                    texts.append(buf.decode("latin-1", errors="replace"))
            i = j
        elif c == b"<" and content[i : i + 2] != b"<<":
            m = re.match(rb"<([0-9A-Fa-f\s]+)>", content[i : i + 2000])
            if m:
                try:
                    texts.append(bytes.fromhex(re.sub(rb"\s", b"", m.group(1)).decode()).decode(
                        "utf-8", errors="replace"
                    ))
                except Exception:
                    pass
                i += len(m.group(0))
            else:
                i += 1
        else:
            i += 1
    return texts


def _order_by_position(content: bytes, strings: list) -> list:
    """Si el stream usa Tm con coordenadas Y, ordena por Y descendente."""
    tm_ys = [float(m.group(1)) for m in re.finditer(rb"1 0 0 1 \d+ (\d+) Tm", content)]
    if tm_ys and len(tm_ys) == len(strings):
        paired = sorted(zip(tm_ys, strings), key=lambda p: -p[0])
        return [s for _, s in paired]
    return strings


def extract_text(pdf_bytes: bytes) -> str:
    parts = []
    # Divide cabecera/stream para saber el filtro
    for m in re.finditer(rb"<<(.*?)>>\s*stream\r?\n(.*?)endstream", pdf_bytes, re.DOTALL):
        header, raw = m.group(1), m.group(2)
        try:
            content = _decode_stream(raw, header)
        except Exception:
            content = raw
        # Solo bloques con operadores de texto
        if not re.search(rb"Tj|TJ|'|\"", content):
            continue
        strs = _pdf_string_content(content)
        strs = _order_by_position(content, strs)
        if strs:
            parts.append("\n".join(s for s in strs if s.strip()))
    if not parts:
        # Fallback: todo lo que parezca literal entre paréntesis
        strs = _pdf_string_content(pdf_bytes)
        return "\n".join(s for s in strs if s.strip())
    return "\n\n".join(parts)


def extract_pdf_file(path: str) -> str:
    with open(path, "rb") as f:
        return extract_text(f.read())
