"""Tokenizador español compartido (BM25 + embeddings). Solo stdlib."""
import re
import unicodedata

_TOKEN_RE = re.compile(r"[a-z0-9ñü]+")

STOPWORDS = frozenset(
    """
    de la el en y a los del se las por un para con no una su al lo como mas pero
    sus le ya o este esta estos estas ese esa esos esas esto esto aquel aquella
    muy sin sobre tambien me hasta hay donde quien desde todo nos durante todos
    uno entre son dos tres tan fue han era estoy estan tenemos tiene tienen puede
    pueden cada cual cuando cuanto que qué cuál cuáles quién quiénes cómo dónde
    porque pues así aquí allí entonces luego después antes mientras tanto ser hay
    son es fue fueron era eran sido siendo hacer hace hacen hecho puede pueden
    puede mismo misma mismos mismas otro otra otros otras
    """.split()
    | {"mas": "más"}.keys()
)
# Nota: 'mas' ya incluido sin tilde porque normalizamos antes.


def normalize(text: str) -> str:
    text = text.lower()
    # conserva ñ y ü, quita el resto de tildes
    out = []
    for ch in unicodedata.normalize("NFD", text):
        if unicodedata.category(ch) == "Mn":
            continue
        out.append(ch)
    return unicodedata.normalize("NFC", "".join(out))


def stem(token: str) -> str:
    """Stemming ligero ES por reglas. No toca tokens cortos ni números."""
    if len(token) <= 4 or not token.isalpha():
        return token
    # sufijos derivacionales frecuentes (orden: más largos primero)
    for suf in ("mientos", "miento", "ciones", "siones", "cion", "sion", "mente"):
        if token.endswith(suf) and len(token) - len(suf) >= 3:
            token = token[: -len(suf)]
            break
    # adjetivos -ico/-ica/-ivo/-iva/-ismo/-ista -> autentico y autentica confluyen en 'autent'
    for suf in ("icos", "icas", "ismo", "ismos", "ista", "istas", "ico", "ica", "ivo", "iva"):
        if token.endswith(suf) and len(token) - len(suf) >= 3:
            token = token[: -len(suf)]
            break
    # verbales
    for suf in ("iendo", "ando", "ieron", "aron", "aban", "arian", "eria"):
        if token.endswith(suf) and len(token) - len(suf) >= 3:
            token = token[: -len(suf)]
            break
    # plurales
    if token.endswith("es") and len(token) >= 6:
        return token[:-2]
    if token.endswith("s") and len(token) >= 5:
        return token[:-1]
    return token


def tokenize(text: str, remove_stopwords: bool = True, do_stem: bool = True):
    toks = _TOKEN_RE.findall(normalize(text))
    out = []
    for t in toks:
        if remove_stopwords and t in STOPWORDS:
            continue
        out.append(stem(t) if do_stem else t)
    return out
