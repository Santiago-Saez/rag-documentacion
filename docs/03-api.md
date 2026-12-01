# Referencia de la API

Base URL: `http://localhost:8000/v1`. Todas las respuestas son JSON.

## Autenticación

Todas las peticiones a la API requieren cabecera `Authorization: Bearer <TOKEN>`.

- Genera un token con `docubase token --usuario admin`.
- Los tokens caducan a los 30 días.
- Sin token obtendrás el error `401 Unauthorized`.

## Endpoints principales

### Subir un documento

`POST /v1/documentos`

Parámetros: archivo `file` (PDF o Markdown, máximo 10 MB).

Respuesta `201`:

```json
{"id": "doc_123", "paginas": 4}
```

### Buscar documentos

`GET /v1/buscar?q=contrato&limit=20`

- Parámetro `q`: texto de búsqueda, mínimo 3 caracteres.
- Parámetro `limit`: por defecto `20`, máximo `100`.
- Respuesta `200`: lista `{"resultados": [...], "total": 42}`.

### Obtener un documento

`GET /v1/documentos/{id}` devuelve los metadatos y el texto extraído.

## Límites y errores

- Límite de ritmo: 100 peticiones por minuto por token. Si lo superas obtienes `429 Too Many Requests`.
- Tamaño máximo por archivo: 10 MB. Si lo superas obtienes `413 Payload Too Large`.
- Códigos comunes: `400` petición inválida, `401` sin autenticación, `404` no encontrado, `429` límite superado, `413` archivo demasiado grande.

## Paginación

Todos los listados aceptan `limit` y `offset`.

- `limit`: por defecto `20`, máximo `100`.
- `offset`: por defecto `0`.
- Ejemplo: `GET /v1/documentos?limit=50&offset=100`.
