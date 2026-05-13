# GeoFleet

Aplicacion web local para control de prestamos, inspecciones con evidencia fotografica y mantenimiento vehicular del Departamento de Geologia de la UNISON.

## Para la secretaria

La forma normal de abrir el sistema es con doble clic:

- En macOS: abrir `GeoFleet.app` o `Abrir GeoFleet.command`.
- En Windows: abrir `Abrir GeoFleet.bat`.

El sistema abre automaticamente el navegador en la pantalla **Registro de prestamo**. No es necesario escribir comandos ni abrir la terminal manualmente.

La primera vez puede tardar unos minutos porque prepara el programa. Despues abre mas rapido.

Para cerrar el servicio local, usa `Cerrar GeoFleet.command` o reinicia la computadora.

Credenciales iniciales:

- Usuario: `secretaria.geologia@unison.mx`
- Contrasena: `admin1234`

## Uso diario

1. Dar doble clic en `GeoFleet`.
2. Iniciar sesion.
3. Llenar el formulario de **Nuevo prestamo**.
4. Guardar el prestamo.
5. Si se requieren fotos, usar el boton **Crear link** y compartirlo con quien tomara la evidencia.
6. Al devolver el vehiculo, cerrar el prestamo desde la misma pantalla.

## Acceso desde celular

Si se quiere subir fotos desde un celular, el personal tecnico puede configurar el equipo para abrir GeoFleet en la red local. La secretaria no necesita ejecutar comandos para eso.

## Para desarrollo o soporte tecnico

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
```

Abre `http://127.0.0.1:8000`.

## Flujo recomendado

1. Registrar vehiculos y prestatarios.
2. Crear prestamo.
3. Generar link temporal de inspeccion de salida.
4. Subir foto desde celular.
5. Al devolver el vehiculo, generar link temporal de entrega.
6. Cerrar prestamo y registrar mantenimiento si aplica.

## Organizacion

- `docs/source/`: PDFs, diagrama y README original del planteamiento.
- `docs/design/`: prototipos HTML y capturas del diseno base.
- `data/legacy/`: bases SQLite originales.
- `data/geofleet.sqlite3`: base nueva generada automaticamente.
- `data/uploads/inspecciones/`: fotos cargadas por links temporales.
- `app/`: codigo de la aplicacion.
- `GeoFleet.app`: acceso de doble clic para macOS.
- `Abrir GeoFleet.command` / `Cerrar GeoFleet.command`: accesos auxiliares para abrir y cerrar.

## Respaldo

Para soporte tecnico:

```bash
.venv/bin/python scripts/backup.py
```

El respaldo copia la base SQLite y las fotos a `data/backups/`.
