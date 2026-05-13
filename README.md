# GeoFleet

GeoFleet es una aplicacion web local para administrar prestamos vehiculares, inspecciones con evidencia fotografica y mantenimiento preventivo/correctivo del Departamento de Geologia de la Universidad de Sonora.

El proyecto esta pensado para uso administrativo de bajo volumen: una persona encargada abre la aplicacion desde una computadora del departamento, registra prestamos, consulta bitacoras y da seguimiento al estado de las unidades.

## Caracteristicas

- Registro de prestamos desde una pantalla sencilla para personal administrativo.
- Inventario de vehiculos con bajas logicas, sin borrar historial.
- Bitacora de prestamos con detalle, inspecciones y fotos por registro.
- Registro de prestatarios.
- Inspecciones de salida y entrega con evidencia fotografica.
- Links temporales para subir fotos desde celular sin crear cuentas adicionales.
- Mantenimiento preventivo y correctivo por fecha, kilometraje o dano critico.
- Alertas calculadas desde prestamos, inspecciones y mantenimientos.
- Base de datos SQLite local, manipulada solo por el backend.
- Lanzadores de doble clic para evitar uso diario de terminal.

## Uso Para La Secretaria

La forma normal de abrir GeoFleet es con doble clic:

- macOS: `GeoFleet.app` o `Abrir GeoFleet.command`
- Windows: `Abrir GeoFleet.bat`

La aplicacion abre automaticamente el navegador en `Registro de prestamo`. No es necesario escribir comandos para el uso diario.

Credenciales iniciales:

- Usuario: `secretaria.geologia@unison.mx`
- Contrasena: `admin1234`

> Cambia la contrasena antes de usar el sistema con datos reales.

## Flujo Principal

1. Registrar vehiculos y prestatarios.
2. Crear un prestamo desde `Registro`.
3. Generar un link temporal para fotos de salida, si aplica.
4. Subir evidencia desde celular o desde la computadora.
5. Consultar el prestamo desde `Prestamos`.
6. Al regresar la unidad, registrar evidencia de entrega y cerrar el prestamo.
7. Crear mantenimiento cuando exista dano critico o servicio programado.

## Capturas Y Diseno

La interfaz usa una paleta tomada del logo de GeoFleet:

- Verde principal: `#1f553e`, `#3f765b`
- Oscuro institucional: `#14252b`
- Naranja de alerta: `#bd6331`, `#d47a3d`
- Dorado/tierra: `#caa45a`, `#d6b66b`, `#b2a07c`, `#cab891`

Los prototipos de referencia viven en `docs/design/`.

## Estructura Del Proyecto

```text
.
├── app/
│   ├── routers/          # Rutas HTML, auth, API y carga publica
│   ├── static/           # CSS, JS e imagenes locales
│   ├── templates/        # Plantillas Jinja2
│   ├── models.py         # Modelo relacional SQLAlchemy
│   ├── services.py       # Reglas de negocio
│   └── main.py           # Entrada FastAPI
├── data/
│   ├── backups/          # Respaldos locales ignorados por Git
│   ├── legacy/           # Bases antiguas locales ignoradas por Git
│   ├── logs/             # Logs locales ignorados por Git
│   └── uploads/          # Evidencias locales ignoradas por Git
├── docs/
│   ├── design/           # Prototipos y referencias visuales
│   ├── source/           # Insumos originales locales ignorados por Git
│   └── base-datos-geofleet.md
├── scripts/              # Lanzador, respaldo e importacion manual
├── tests/                # Pruebas automatizadas
├── GeoFleet.app          # Lanzador macOS
├── Abrir GeoFleet.command
├── Cerrar GeoFleet.command
└── Abrir GeoFleet.bat
```

## Base De Datos

GeoFleet genera `data/geofleet.sqlite3` al arrancar. Esa base no se versiona en Git porque puede contener datos operativos, fotografias asociadas o informacion personal.

Al crear una base nueva, el sistema inicia vacio salvo por el usuario administrativo inicial. Los datos legacy no se importan automaticamente; si se requiere migrarlos, se usa el script manual:

```bash
.venv/bin/python scripts/import_legacy.py
```

Documentacion detallada:

- [Base de datos de GeoFleet](docs/base-datos-geofleet.md)

## Desarrollo

Requisitos:

- Python 3.11 o superior
- `pip`

Preparar entorno:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Ejecutar en modo desarrollo:

```bash
.venv/bin/uvicorn app.main:app --reload
```

Abrir:

```text
http://127.0.0.1:8000/registro
```

Ejecutar pruebas:

```bash
.venv/bin/pytest
```

## Respaldos

Para crear un respaldo local de la base y evidencias:

```bash
.venv/bin/python scripts/backup.py
```

Los respaldos se guardan en `data/backups/` y no se suben al repositorio.

## Seguridad Y Limpieza Del Repo

Este repositorio no debe incluir:

- `.venv/`
- bases SQLite reales (`data/geofleet.sqlite3`, `data/legacy/*.db`)
- fotos cargadas en `data/uploads/`
- logs locales
- respaldos
- documentos fuente con datos personales o internos

Solo se versionan `.gitkeep` en carpetas operativas para conservar la estructura.
