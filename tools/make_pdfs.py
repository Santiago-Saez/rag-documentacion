"""Genera PDFs mínimos (sin dependencias) para el corpus de ejemplo."""
import os

DOCS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")

SEGURIDAD = [
    ("Seguridad y roles de DocuBase", 18),
    ("", 12),
    ("Roles de usuario", 14),
    ("Hay tres roles: admin, editor y lector.", 12),
    ("El admin gestiona usuarios y tokens.", 12),
    ("El editor puede subir y borrar documentos.", 12),
    ("El lector solo puede buscar y leer.", 12),
    ("", 12),
    ("Autenticacion y MFA", 14),
    ("El MFA es obligatorio para el rol admin.", 12),
    ("Se acepta TOTP con ventana de 30 segundos.", 12),
    ("Los intentos de acceso se bloquean tras 5 fallos durante 15 minutos.", 12),
    ("", 12),
    ("Rotacion de claves y cifrado", 14),
    ("Las claves API rotan cada 90 dias.", 12),
    ("El cifrado en reposo es AES-256.", 12),
    ("El cifrado en transito es TLS 1.2 o superior.", 12),
    ("Las sesiones caducan a los 60 minutos de inactividad.", 12),
]

FACTURACION = [
    ("Facturacion y planes de DocuBase", 18),
    ("", 12),
    ("Planes y precios", 14),
    ("Plan Basico: 9 euros al mes, hasta 1000 documentos.", 12),
    ("Plan Pro: 29 euros al mes, hasta 10000 documentos.", 12),
    ("Plan Empresa: precio personalizado, documentos ilimitados.", 12),
    ("", 12),
    ("Prueba y SLA", 14),
    ("La prueba gratuita dura 14 dias sin tarjeta.", 12),
    ("El SLA del plan Pro es del 99.9% mensual.", 12),
    ("El soporte del plan Pro responde en menos de 4 horas.", 12),
    ("El plan Basico tiene soporte por correo en 48 horas.", 12),
]


def _escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(lines, path):
    # Construye un stream de contenido simple con operador Tj por linea.
    ops = ["BT /F1 12 Tf"]
    y = 750
    for text, size in lines:
        if text == "":
            y -= 12
            continue
        ops.append(f"{size} Tf 72 {y} Td ({_escape(text)}) Tj")
        # Td es relativo en PDF real; aqui lo compensamos volviendo al origen:
        # usamos Tm absoluto en su lugar para simplificar el parseo.
        y -= 22 if size >= 14 else 16
    # Reescribimos usando Tm absoluto para que el extractor no dependa de estado.
    # (generamos de nuevo de forma limpia)
    content_lines = []
    content_lines.append("BT /F1 12 Tf")
    y = 750
    for text, size in lines:
        if text == "":
            y -= 12
            continue
        content_lines.append(f"/F1 {size} Tf 1 0 0 1 72 {y} Tm ({_escape(text)}) Tj")
        y -= 26 if size >= 14 else 18
    content_lines.append("ET")
    stream = "\n".join(content_lines).encode("latin-1", errors="replace")

    objs = []
    objs.append("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objs.append("2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    objs.append(
        "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
    )
    objs.append(
        "4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    )
    objs.append(
        f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1")
        + stream
        + b"\nendstream\nendobj\n"
    )

    out = b"%PDF-1.4\n"
    offsets = [0]
    for o in objs:
        ob = o if isinstance(o, bytes) else o.encode("latin-1")
        offsets.append(len(out))
        out += ob
    xref_pos = len(out)
    out += f"xref\n0 {len(objs)+1}\n".encode("latin-1")
    out += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode("latin-1")
    out += (
        f"trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n"
    ).encode("latin-1")
    with open(path, "wb") as f:
        f.write(out)
    print(f"OK {path} ({len(out)} bytes)")


if __name__ == "__main__":
    os.makedirs(DOCS_DIR, exist_ok=True)
    make_pdf(SEGURIDAD, os.path.join(DOCS_DIR, "05-seguridad.pdf"))
    make_pdf(FACTURACION, os.path.join(DOCS_DIR, "06-facturacion.pdf"))
