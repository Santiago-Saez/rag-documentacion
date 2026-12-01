# Mantenimiento y solución de problemas

## Copias de seguridad

Las copias se gestionan con el comando `backup`:

- Ejecuta `docubase backup --dest /var/backups/docubase`.
- Frecuencia recomendada: diaria, con tarea cron a las 02:00.
- Retención: se conservan 30 días; los más antiguos se borran solos.
- Para restaurar: `docubase restore --origen /var/backups/docubase/2026-01-15.zip`.

## Registros (logs)

Los registros están en `/var/log/docubase/app.log` en Linux.

- Rotación semanal automática, se guardan 4 ficheros (`app.log.1` a `app.log.4`).
- Nivel configurable con `log_level` (ver configuración).
- Para seguir en vivo: `tail -f /var/log/docubase/app.log`.

## Errores frecuentes

### E101: puerto ocupado

Mensaje: `E101: el puerto 8000 ya está en uso`.

Solución:

1. Busca el proceso con `lsof -i :8000`.
2. Cambia el puerto con `docubase init --port 8001` o libera el 8000.

### E202: disco lleno

Mensaje: `E202: espacio insuficiente en /var/lib/docubase`.

Solución:

1. Borra copias antiguas en `/var/backups/docubase`.
2. Ejecuta `docubase compacta` para recuperar espacio.

### E303: índice corrupto

Mensaje: `E303: índice de búsqueda corrupto`.

Solución: ejecuta `docubase reindex --completo` y reinicia el servicio.
