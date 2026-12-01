# Configuración de DocuBase

Este documento describe el archivo de configuración y las variables de entorno.

## Archivo config.yaml

El archivo principal es `config.yaml`, ubicado en `/etc/docubase/config.yaml` en Linux o en `C:\ProgramData\DocuBase\config.yaml` en Windows.

Ejemplo mínimo:

```yaml
host: "0.0.0.0"
port: 8000
log_level: "info"
max_workers: 4
backup_enabled: true
```

### Opciones principales

- `host`: dirección de escucha. Por defecto `127.0.0.1`. Usa `0.0.0.0` para exponer en red.
- `port`: puerto del servidor. Por defecto `8000`.
- `log_level`: uno de `debug`, `info`, `warning`, `error`. Por defecto `info`.
- `max_workers`: número de hilos de indexación. Por defecto `4`. No pongas más de `8`.
- `backup_enabled`: `true` o `false`. Por defecto `true`.

## Variables de entorno

Las variables de entorno tienen prioridad sobre `config.yaml`:

- `APP_PORT`: sustituye a `port`.
- `APP_HOST`: sustituye a `host`.
- `APP_DEBUG`: si vale `1`, fuerza `log_level` a `debug`.
- `APP_DATA_DIR`: cambia el directorio de datos. Por defecto `/var/lib/docubase`.

## Perfiles dev y prod

Hay dos perfiles:

- `dev`: recarga automática, `log_level` en `debug`, sin caché.
- `prod`: caché activada, `log_level` en `info`, `max_workers` en `4` o más.

Activa el perfil con `docubase serve --perfil prod`. Si no se indica, se usa `dev`.
