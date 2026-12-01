# Guía de instalación

Sistema de gestión documental DocuBase, versión 2.4.

## Requisitos mínimos

Para instalar DocuBase necesitas:

- Python 3.10 o superior.
- 2 GB de memoria RAM y 500 MB de disco libre.
- Puerto 8000 disponible. El servidor escucha por defecto en el puerto 8000.
- Sistema operativo: Ubuntu 22.04, Debian 12 o Windows 10/11.

## Instalación en Linux

Pasos para Ubuntu o Debian:

1. Actualiza los paquetes con `sudo apt update`.
2. Instala con `sudo apt install docubase`.
3. Inicializa con `docubase init --port 8000`.
4. Arranca el servicio con `sudo systemctl start docubase`.

El archivo de datos se crea en `/var/lib/docubase/data.sqlite`.

## Instalación en Windows

En Windows 10 u 11:

1. Descarga el instalador `DocuBase-Setup-2.4.exe`.
2. Ejecuta el instalador y acepta la ruta `C:\Program Files\DocuBase`.
3. Inicializa con `docubase init --port 8000` desde PowerShell.
4. El servicio se registra como `DocuBase Service`.

## Verificación de la instalación

Verifica que todo funciona:

1. Ejecuta `curl http://localhost:8000/health`.
2. La respuesta esperada es `{"status": "ok", "version": "2.4"}`.
3. Si el puerto está ocupado verás el error E101 (ver guía de mantenimiento).
4. Abre `http://localhost:8000/` en el navegador para ver el panel.
