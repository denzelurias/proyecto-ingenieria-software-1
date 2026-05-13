# GeoFleet - Estandares del Proyecto

## Proposito
GeoFleet es una aplicacion web local para el Departamento de Geologia de la Universidad de Sonora. Su objetivo es administrar prestamos vehiculares, inspecciones de salida/entrega, evidencias fotograficas y mantenimiento preventivo/correctivo.

El sistema esta pensado para uso de muy bajo volumen: normalmente una secretaria o persona encargada opera la app desde una computadora del departamento.

## Arquitectura
- Stack principal: Python, FastAPI, SQLAlchemy, SQLite, Jinja2, HTML/CSS/JS.
- La base SQLite solo debe ser manipulada por el backend, nunca directamente desde el navegador.
- La operacion diaria no debe requerir terminal. El punto de entrada para usuarios no tecnicos es `GeoFleet.app`, `Abrir GeoFleet.command` o `Abrir GeoFleet.bat`.
- La app corre inicialmente en `localhost`; el lanzador abre automaticamente `/registro`.
- Los insumos originales del proyecto viven en `docs/` y las bases antiguas en `data/legacy/`.

## Estructura
- `app/`: aplicacion FastAPI.
- `app/models.py`: modelo relacional nuevo.
- `app/services.py`: reglas de negocio.
- `app/routers/`: rutas HTML, autenticacion, API y subida publica.
- `app/templates/`: pantallas Jinja.
- `app/static/`: CSS y JS propios, sin CDN.
- `data/geofleet.sqlite3`: base local generada al arrancar.
- `data/uploads/inspecciones/`: evidencias fotograficas.
- `data/backups/`: respaldos manuales.
- `scripts/`: tareas operativas.
- `tests/`: pruebas automatizadas.

## Reglas de Datos
- No borrar historial. Las bajas de vehiculos son logicas: `activo`, `fecha_baja`, `motivo_baja`.
- Un vehiculo con prestamo activo debe quedar en estado `en_prestamo`.
- Al cerrar un prestamo, `fecha_devolucion_real` se llena y el vehiculo vuelve a `disponible`.
- Las inspecciones esperadas son `salida` y `entrega`.
- Las alertas se calculan desde prestamos, inspecciones y mantenimientos; no se guardan como tabla propia.
- Toda conexion SQLite debe activar `PRAGMA foreign_keys=ON`.

## Seguridad
- Los usuarios administrativos inician sesion con cookie `HttpOnly` y `SameSite=Lax`.
- Nunca guardar contrasenas en texto plano. Usar Argon2 si esta disponible; el fallback PBKDF2 existe solo para entornos sin dependencia opcional.
- Las fotos se suben con tokens temporales, no con cuentas para terceros.
- Validar tipo MIME y tamano de imagen. Guardar con nombres aleatorios, no con el nombre original.
- No exponer `/data` como archivos estaticos.

## Diseno
- Mantener una interfaz sobria, institucional y densa.
- Usar la paleta del logo de GeoFleet: verde `#1f553e`/`#3f765b`, oscuro `#14252b`, naranja `#bd6331`/`#d47a3d`, dorado `#caa45a`/`#d6b66b` y tierra `#b2a07c`/`#cab891`.
- No agregar landing pages. La primera pantalla despues del login debe ser operativa.
- La pantalla movil de evidencia debe ser minima y usable junto al vehiculo.

## Comandos
Para el usuario final, no documentar comandos como flujo principal.

- Crear entorno: `python3 -m venv .venv`
- Instalar dependencias: `.venv/bin/pip install -r requirements.txt`
- Ejecutar app local: `.venv/bin/uvicorn app.main:app --reload`
- Exponer en LAN: `.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000`
- Ejecutar pruebas: `.venv/bin/pytest`
- Crear respaldo: `.venv/bin/python scripts/backup.py`

## Entrada de Usuario Final
- `scripts/launch_geofleet.py` prepara dependencias, inicia el servidor y abre el navegador.
- `GeoFleet.app` debe usar `scripts/launch_geofleet.py --detached` para evitar dejar una terminal tecnica abierta.
- `Cerrar GeoFleet.command` detiene el servidor local si se abrio en segundo plano.
- La pantalla inicial debe ser `/registro`, no `/dashboard`.
- Si se cambia el flujo de prestamos, mantenerlo usable por una persona administrativa sin conocimiento tecnico.

## Credenciales Iniciales
- Usuario: `secretaria.geologia@unison.mx`
- Contrasena: `admin1234`

Cambiar la contrasena antes de usar el sistema con datos reales.
