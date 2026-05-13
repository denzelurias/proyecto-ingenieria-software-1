# Base de datos de GeoFleet

Este documento explica la base de datos nueva de GeoFleet. La base se genera de forma local en SQLite, dentro de `data/geofleet.sqlite3`, y es administrada por el backend de FastAPI mediante SQLAlchemy. El navegador nunca modifica la base directamente; todas las operaciones pasan por las rutas y servicios del sistema.

## Explicacion a mi modo

La base de datos esta pensada para conservar el historial del uso de los vehiculos del Departamento de Geologia. La idea principal es que cada prestamo quede conectado con el vehiculo usado, la persona que lo solicito, las inspecciones realizadas y las fotos que sirven como evidencia. Asi, si aparece un dano, se puede revisar en que prestamo se reporto, que fotos existen y si ya se genero mantenimiento para resolverlo.

El centro del sistema son los vehiculos. Cada vehiculo tiene placa, marca, modelo, anio, kilometraje y un estado de disponibilidad. La placa es unica, por lo que el sistema no permite registrar dos unidades con la misma placa. Cuando un vehiculo se presta, su estado pasa a `en_prestamo`; cuando el prestamo se cierra, vuelve a `disponible`. Si una unidad deja de usarse, no se borra de la base: se marca como baja logica con `activo = false`, `fecha_baja` y `motivo_baja`. Esto evita perder historial.

Los prestatarios representan a las personas que pueden solicitar un vehiculo. En esta version se guardan datos minimos: numero de empleado, nombre completo, telefono y si el registro sigue activo. Un prestatario puede aparecer en muchos prestamos.

Los prestamos registran la salida de una unidad. Cada prestamo pertenece a un vehiculo y a un prestatario, y contiene fecha de salida, fecha esperada de regreso, fecha real de devolucion, proposito y destino. La fecha esperada de regreso no puede ser anterior a la fecha de salida. Esta tabla funciona como la bitacora principal.

Las inspecciones son el registro del estado fisico del vehiculo. Cada inspeccion pertenece a un prestamo y puede ser de `salida` o `entrega`. Aqui se guarda kilometraje, combustible, estado de llantas, observacion de dano y si el dano es critico. Cuando una inspeccion marca un dano critico, el sistema puede mostrar una alerta hasta que exista un mantenimiento completado relacionado con esa inspeccion.

Las fotos de inspeccion estan separadas en su propia tabla. Esto permite guardar varias evidencias para una misma inspeccion. La base no guarda la imagen completa como binario; guarda metadatos como nombre original, nombre seguro generado por el sistema, ruta relativa, tipo MIME y tamano. El archivo fisico queda en `data/uploads/inspecciones/`.

Los mantenimientos pertenecen a un vehiculo y pueden ser preventivos o correctivos. Tambien pueden estar relacionados con una inspeccion de origen cuando nacen a partir de un dano critico. Sus estados principales son `pendiente`, `programado`, `completado` y `cancelado`. Para mantenimiento preventivo se pueden usar fechas programadas o kilometrajes programados.

Las sesiones de carga existen para que una persona externa al panel administrativo pueda subir fotos mediante un enlace temporal. En lugar de crear cuentas para cada trabajador, se genera un token temporal asociado a un prestamo o mantenimiento. La base guarda solo el hash del token, no el token en texto plano.

Las alertas no son una tabla. Se calculan dinamicamente a partir de prestamos vencidos, mantenimientos cercanos o vencidos, kilometrajes alcanzados e inspecciones criticas sin mantenimiento completado. Esto evita guardar datos duplicados que pueden quedar obsoletos.

## Diagrama conceptual

```mermaid
erDiagram
    USUARIOS {
        int id_usuario PK
        string nombre_completo
        string correo
        string password_hash
        boolean activo
    }

    VEHICULOS {
        int id_vehiculo PK
        string placa UK
        string marca
        string modelo
        int anio
        int kilometraje
        string estado_disponibilidad
        boolean activo
        date fecha_baja
        text motivo_baja
    }

    PRESTATARIOS {
        int id_prestatario PK
        int num_empleado UK
        string nombre_completo
        string telefono
        boolean activo
    }

    PRESTAMOS {
        int id_prestamo PK
        int id_vehiculo FK
        int id_prestatario FK
        date fecha_salida
        date fecha_regreso_esperada
        date fecha_devolucion_real
        string estado
        string proposito
        string destino
    }

    INSPECCIONES {
        int id_inspeccion PK
        int id_prestamo FK
        string tipo_inspeccion
        datetime fecha_inspeccion
        int kilometraje
        int nivel_combustible
        string estado_llantas
        text observacion_dano
        boolean dano_critico
    }

    FOTOS_INSPECCION {
        int id_foto PK
        int id_inspeccion FK
        int id_mantenimiento FK
        string nombre_original
        string nombre_guardado UK
        string ruta_relativa
        string content_type
        int tamano_bytes
        text observacion
    }

    MANTENIMIENTOS {
        int id_mantenimiento PK
        int id_vehiculo FK
        int id_inspeccion_origen FK
        string tipo
        text descripcion
        string estado
        string prioridad
        date fecha_programada
        int kilometraje_programado
        date fecha_realizada
        int kilometraje_realizado
        decimal costo
        text observaciones
    }

    SESIONES_CARGA {
        int id_sesion PK
        string token_hash UK
        int id_prestamo FK
        int id_mantenimiento FK
        string tipo_evidencia
        datetime expira_en
        int usos_maximos
        int usos
        boolean activa
    }

    VEHICULOS ||--o{ PRESTAMOS : "se utiliza en"
    PRESTATARIOS ||--o{ PRESTAMOS : "solicita"
    PRESTAMOS ||--o{ INSPECCIONES : "tiene"
    INSPECCIONES ||--o{ FOTOS_INSPECCION : "documenta"
    VEHICULOS ||--o{ MANTENIMIENTOS : "requiere"
    INSPECCIONES ||--o{ MANTENIMIENTOS : "origina"
    MANTENIMIENTOS ||--o{ FOTOS_INSPECCION : "documenta"
    PRESTAMOS ||--o{ SESIONES_CARGA : "genera"
    MANTENIMIENTOS ||--o{ SESIONES_CARGA : "genera"
```

## Tablas y atributos

### `usuarios`

Guarda las cuentas administrativas que pueden iniciar sesion en GeoFleet.

| Atributo | Tipo | Descripcion |
| --- | --- | --- |
| `id_usuario` | Integer, PK | Identificador del usuario. |
| `nombre_completo` | String(160) | Nombre de la persona encargada. |
| `correo` | String(160), unico | Correo usado para iniciar sesion. |
| `password_hash` | String(255) | Contrasena protegida mediante hash. |
| `activo` | Boolean | Indica si la cuenta puede usarse. |
| `creado_en` | DateTime | Fecha de creacion del registro. |
| `actualizado_en` | DateTime | Fecha de ultima actualizacion. |

### `vehiculos`

Representa cada unidad fisica administrada por el departamento.

| Atributo | Tipo | Descripcion |
| --- | --- | --- |
| `id_vehiculo` | Integer, PK | Identificador del vehiculo. |
| `placa` | String(24), unico | Placa normalizada a mayusculas. |
| `marca` | String(80) | Marca de la unidad. |
| `modelo` | String(120) | Modelo de la unidad. |
| `anio` | Integer | Anio del vehiculo. |
| `kilometraje` | Integer | Kilometraje actual conocido. |
| `estado_disponibilidad` | String(32) | Estado operativo: `disponible`, `en_prestamo`, `mantenimiento` o `baja`. |
| `activo` | Boolean | Indica si la unidad sigue activa en el inventario. |
| `fecha_baja` | Date | Fecha en que se dio de baja la unidad. |
| `motivo_baja` | Text | Motivo administrativo de la baja. |
| `creado_en` | DateTime | Fecha de creacion. |
| `actualizado_en` | DateTime | Fecha de ultima actualizacion. |

### `prestatarios`

Contiene a las personas autorizadas o registradas para solicitar vehiculos.

| Atributo | Tipo | Descripcion |
| --- | --- | --- |
| `id_prestatario` | Integer, PK | Identificador del prestatario. |
| `num_empleado` | Integer, unico | Numero de empleado. |
| `nombre_completo` | String(160) | Nombre de la persona. |
| `telefono` | String(30) | Telefono de contacto. |
| `activo` | Boolean | Indica si el prestatario sigue activo. |
| `creado_en` | DateTime | Fecha de creacion. |
| `actualizado_en` | DateTime | Fecha de ultima actualizacion. |

### `prestamos`

Registra la salida y devolucion de vehiculos.

| Atributo | Tipo | Descripcion |
| --- | --- | --- |
| `id_prestamo` | Integer, PK | Identificador del prestamo. |
| `id_vehiculo` | Integer, FK | Vehiculo prestado. |
| `id_prestatario` | Integer, FK | Persona que solicita el vehiculo. |
| `fecha_salida` | Date | Fecha de inicio del prestamo. |
| `fecha_regreso_esperada` | Date | Fecha esperada de devolucion. |
| `fecha_devolucion_real` | Date | Fecha real de devolucion, si ya se cerro. |
| `estado` | String(32) | Estado del prestamo: `activo` o `devuelto`. |
| `proposito` | String(180) | Motivo o actividad del prestamo. |
| `destino` | String(180) | Destino general del prestamo. |
| `creado_en` | DateTime | Fecha de creacion. |
| `actualizado_en` | DateTime | Fecha de ultima actualizacion. |

### `inspecciones`

Documenta el estado del vehiculo en una salida o entrega.

| Atributo | Tipo | Descripcion |
| --- | --- | --- |
| `id_inspeccion` | Integer, PK | Identificador de la inspeccion. |
| `id_prestamo` | Integer, FK | Prestamo al que pertenece. |
| `tipo_inspeccion` | String(24) | Tipo: `salida` o `entrega`. |
| `fecha_inspeccion` | DateTime | Momento en que se realizo. |
| `kilometraje` | Integer | Kilometraje reportado. |
| `nivel_combustible` | Integer | Nivel de combustible registrado. |
| `estado_llantas` | String(80) | Evaluacion de llantas. |
| `observacion_dano` | Text | Descripcion de danos observados. |
| `dano_critico` | Boolean | Marca si el dano requiere atencion prioritaria. |
| `creado_en` | DateTime | Fecha de creacion. |
| `actualizado_en` | DateTime | Fecha de ultima actualizacion. |

### `fotos_inspeccion`

Guarda los metadatos de las fotografias de evidencia.

| Atributo | Tipo | Descripcion |
| --- | --- | --- |
| `id_foto` | Integer, PK | Identificador de la foto. |
| `id_inspeccion` | Integer, FK opcional | Inspeccion asociada. |
| `id_mantenimiento` | Integer, FK opcional | Mantenimiento asociado. |
| `nombre_original` | String(255) | Nombre original recibido. |
| `nombre_guardado` | String(255), unico | Nombre aleatorio con el que se almacena. |
| `ruta_relativa` | String(255) | Ruta dentro de `data/`. |
| `content_type` | String(80) | Tipo MIME del archivo. |
| `tamano_bytes` | Integer | Tamano del archivo. |
| `observacion` | Text | Observacion ligada a la imagen. |
| `creado_en` | DateTime | Fecha de creacion. |
| `actualizado_en` | DateTime | Fecha de ultima actualizacion. |

### `mantenimientos`

Registra mantenimiento preventivo o correctivo de las unidades.

| Atributo | Tipo | Descripcion |
| --- | --- | --- |
| `id_mantenimiento` | Integer, PK | Identificador del mantenimiento. |
| `id_vehiculo` | Integer, FK | Vehiculo al que pertenece. |
| `id_inspeccion_origen` | Integer, FK opcional | Inspeccion critica que origino el mantenimiento. |
| `tipo` | String(60) | Tipo de mantenimiento. |
| `descripcion` | Text | Descripcion del trabajo requerido. |
| `estado` | String(32) | Estado: `pendiente`, `programado`, `completado` o `cancelado`. |
| `prioridad` | String(24) | Prioridad de atencion. |
| `fecha_programada` | Date | Fecha planeada. |
| `kilometraje_programado` | Integer | Kilometraje objetivo para mantenimiento. |
| `fecha_realizada` | Date | Fecha en que se completo. |
| `kilometraje_realizado` | Integer | Kilometraje registrado al completar. |
| `costo` | Numeric(10,2) | Costo estimado o real. |
| `observaciones` | Text | Comentarios adicionales. |
| `creado_en` | DateTime | Fecha de creacion. |
| `actualizado_en` | DateTime | Fecha de ultima actualizacion. |

### `sesiones_carga`

Permite subir evidencias con un enlace temporal sin crear cuentas adicionales.

| Atributo | Tipo | Descripcion |
| --- | --- | --- |
| `id_sesion` | Integer, PK | Identificador de la sesion. |
| `token_hash` | String(64), unico | Hash del token temporal. |
| `id_prestamo` | Integer, FK opcional | Prestamo asociado. |
| `id_mantenimiento` | Integer, FK opcional | Mantenimiento asociado. |
| `tipo_evidencia` | String(32) | Tipo de evidencia solicitada. |
| `expira_en` | DateTime | Fecha y hora de expiracion. |
| `usos_maximos` | Integer | Numero maximo de cargas permitidas. |
| `usos` | Integer | Cantidad de usos registrados. |
| `activa` | Boolean | Indica si el enlace sigue disponible. |
| `creado_en` | DateTime | Fecha de creacion. |
| `actualizado_en` | DateTime | Fecha de ultima actualizacion. |

## Reglas de integridad y comportamiento

- Todas las conexiones SQLite activan `PRAGMA foreign_keys=ON`, por lo que las relaciones por llave foranea se respetan.
- La base usa `journal_mode=WAL` para mejorar el comportamiento local de SQLite mientras la aplicacion esta abierta.
- Las placas se normalizan a mayusculas y no se permiten duplicados.
- La baja de vehiculos es logica, no fisica.
- Un vehiculo con prestamo activo cambia a estado `en_prestamo`.
- Al cerrar un prestamo se registra `fecha_devolucion_real` y el vehiculo vuelve a `disponible`.
- La fecha de regreso esperada no puede ser anterior a la fecha de salida.
- Las imagenes no se guardan con el nombre original; se almacenan con nombres aleatorios.
- Los tokens de carga no se guardan en texto plano, solo como hash.
- Una alerta de dano critico se considera resuelta cuando existe un mantenimiento asociado a la inspeccion y dicho mantenimiento esta `completado`.
- Las alertas se calculan desde los datos existentes; no existe tabla `alertas`.

## Redaccion con estilo de los documentos del proyecto

### Identificacion y definicion de entidades

En base a los requerimientos funcionales y al alcance propuesto para el sistema GeoFleet, se presentan a continuacion las entidades que conforman la nueva base de datos. Estas entidades tienen como objetivo permitir el control de prestamos, inspecciones, evidencias fotograficas y mantenimiento de vehiculos institucionales del Departamento de Geologia.

- **Usuario:** Representa a la persona encargada de operar el sistema desde el panel administrativo. Esta entidad permite controlar el acceso mediante correo y contrasena protegida.

- **Vehiculo:** Representa cada unidad fisica perteneciente al departamento. Contiene los datos necesarios para identificar el vehiculo, consultar su disponibilidad y conservar su historial aun cuando sea dado de baja.

- **Prestatario:** Representa al personal universitario que solicita o utiliza los vehiculos institucionales para actividades academicas, de investigacion o administrativas.

- **Prestamo:** Representa el evento en el que un vehiculo es asignado temporalmente a un prestatario. Esta entidad registra las fechas de salida, regreso esperado y devolucion real.

- **Inspeccion:** Representa la revision del estado fisico de una unidad durante la salida o entrega. Permite documentar kilometraje, combustible, llantas, danos observados y danos criticos.

- **Foto de inspeccion:** Representa la evidencia fotografica asociada a una inspeccion o mantenimiento. La entidad almacena informacion del archivo, no la imagen directamente dentro de la base de datos.

- **Mantenimiento:** Representa una accion preventiva o correctiva sobre un vehiculo. Puede generarse por programacion normal o a partir de una inspeccion donde se reporte un dano critico.

- **Sesion de carga:** Representa un enlace temporal para subir evidencias fotograficas. Esta entidad permite que una persona pueda cargar fotos sin requerir una cuenta administrativa.

### Entidades derivadas o no persistentes

- **Alerta:** No se maneja como tabla propia. Se determino que las alertas son comportamientos calculados del sistema y no datos independientes. Estas se generan a partir de prestamos vencidos, mantenimientos programados, kilometrajes alcanzados e inspecciones criticas pendientes de resolucion.

### Atributos de las entidades

| Entidad | Atributos aceptados | Justificacion general |
| --- | --- | --- |
| Usuario | `id_usuario` (PK), `nombre_completo`, `correo`, `password_hash`, `activo`, `creado_en`, `actualizado_en` | Permite identificar y autenticar a la persona encargada del sistema sin almacenar contrasenas en texto plano. |
| Vehiculo | `id_vehiculo` (PK), `placa`, `marca`, `modelo`, `anio`, `kilometraje`, `estado_disponibilidad`, `activo`, `fecha_baja`, `motivo_baja`, `creado_en`, `actualizado_en` | Permite administrar el inventario vehicular, su disponibilidad y bajas logicas sin perder historial. |
| Prestatario | `id_prestatario` (PK), `num_empleado`, `nombre_completo`, `telefono`, `activo`, `creado_en`, `actualizado_en` | Permite registrar a las personas que pueden recibir un vehiculo en prestamo. |
| Prestamo | `id_prestamo` (PK), `id_vehiculo` (FK), `id_prestatario` (FK), `fecha_salida`, `fecha_regreso_esperada`, `fecha_devolucion_real`, `estado`, `proposito`, `destino`, `creado_en`, `actualizado_en` | Permite documentar la asignacion de vehiculos y controlar la devolucion de cada unidad. |
| Inspeccion | `id_inspeccion` (PK), `id_prestamo` (FK), `tipo_inspeccion`, `fecha_inspeccion`, `kilometraje`, `nivel_combustible`, `estado_llantas`, `observacion_dano`, `dano_critico`, `creado_en`, `actualizado_en` | Permite comparar el estado del vehiculo antes y despues del uso. |
| Foto de inspeccion | `id_foto` (PK), `id_inspeccion` (FK), `id_mantenimiento` (FK), `nombre_original`, `nombre_guardado`, `ruta_relativa`, `content_type`, `tamano_bytes`, `observacion`, `creado_en`, `actualizado_en` | Permite conservar evidencia fotografica sin cargar la base de datos con archivos binarios. |
| Mantenimiento | `id_mantenimiento` (PK), `id_vehiculo` (FK), `id_inspeccion_origen` (FK), `tipo`, `descripcion`, `estado`, `prioridad`, `fecha_programada`, `kilometraje_programado`, `fecha_realizada`, `kilometraje_realizado`, `costo`, `observaciones`, `creado_en`, `actualizado_en` | Permite dar seguimiento a trabajos preventivos y correctivos, incluyendo los derivados de danos criticos. |
| Sesion de carga | `id_sesion` (PK), `token_hash`, `id_prestamo` (FK), `id_mantenimiento` (FK), `tipo_evidencia`, `expira_en`, `usos_maximos`, `usos`, `activa`, `creado_en`, `actualizado_en` | Permite generar enlaces temporales seguros para la carga de fotografias. |

### Cambios respecto al modelo inicial

La nueva base conserva las entidades principales planteadas inicialmente: vehiculo, prestatario, prestamo, inspeccion, mantenimiento y encargado. Sin embargo, se hicieron ajustes para que el sistema pudiera funcionar como una aplicacion real:

- La entidad **Encargado** se implemento como **Usuario**, agregando `password_hash` y control de cuenta activa.
- La evidencia fotografica dejo de ser un solo campo `ruta_foto_evidencia` dentro de inspeccion y se convirtio en la tabla **fotos_inspeccion**, permitiendo multiples fotos por inspeccion.
- Se agrego **sesiones_carga** para manejar enlaces temporales de subida de imagenes.
- Se agregaron campos de baja logica en **vehiculos** para no eliminar historial.
- Se agrego `id_inspeccion_origen` en **mantenimientos** para resolver alertas de dano critico cuando el mantenimiento correspondiente sea completado.
- Las **alertas** permanecen como comportamiento calculado, no como entidad persistente.

### Conclusion

La base de datos nueva permite que GeoFleet lleve un control mas completo del ciclo de vida de cada prestamo vehicular. La estructura conserva la informacion historica, separa correctamente las evidencias fotograficas, protege el acceso administrativo y permite que los mantenimientos se relacionen con inspecciones criticas. Con esto, el sistema puede apoyar al Departamento de Geologia en la administracion local de sus vehiculos sin depender de plataformas externas de alto costo.

## Diferencias con la base de datos legacy

La base de datos legacy corresponde al archivo `data/legacy/CarRent.db`. Esta base sirvio como punto de partida para comprender las entidades principales del sistema, pero su estructura era mas simple y estaba pensada como un modelo inicial. La nueva base de datos conserva la idea central del modelo anterior, aunque agrega campos, restricciones y tablas necesarias para operar GeoFleet como una aplicacion local completa.

### Tablas existentes en la base legacy

La base legacy contiene seis tablas principales:

- `Vehiculo`
- `Prestatario`
- `Prestamo`
- `Inspeccion`
- `Encargado`
- `Mantenimiento`

La nueva base mantiene equivalentes para esas entidades, pero cambia nombres a plural y agrega nuevas tablas de soporte:

- `usuarios`
- `vehiculos`
- `prestatarios`
- `prestamos`
- `inspecciones`
- `mantenimientos`
- `fotos_inspeccion`
- `sesiones_carga`

### Comparacion general

| Aspecto | Base legacy | Base nueva |
| --- | --- | --- |
| Motor | SQLite | SQLite |
| Acceso | Modelo de datos simple | Acceso mediante backend FastAPI y SQLAlchemy |
| Nombres de tablas | Singular y con mayusculas (`Vehiculo`, `Prestamo`) | Plural y en minusculas (`vehiculos`, `prestamos`) |
| Historial de bajas | No contempla baja logica | Agrega `activo`, `fecha_baja` y `motivo_baja` en vehiculos |
| Evidencia fotografica | Una ruta de foto dentro de `Inspeccion` | Tabla separada `fotos_inspeccion` para multiples fotos |
| Usuarios | `Encargado` con `contrasena` | `usuarios` con `password_hash` |
| Links temporales | No existen | `sesiones_carga` permite subir evidencias con token temporal |
| Alertas | No existen como estructura propia | Se calculan desde prestamos, inspecciones y mantenimientos |
| Timestamps | No registra creacion/actualizacion | Todas las entidades principales heredan `creado_en` y `actualizado_en` |
| Integridad | Llaves foraneas declaradas en algunas tablas | Llaves foraneas y `PRAGMA foreign_keys=ON` al conectar |

### Diferencias por entidad

#### Vehiculo

En la base legacy, `Vehiculo` contiene:

- `id_vehiculo`
- `placa`
- `marca`
- `modelo`
- `anio`
- `kilometraje`
- `estado_disponibilidad`

En la base nueva, `vehiculos` conserva esos atributos y agrega:

- `activo`
- `fecha_baja`
- `motivo_baja`
- `creado_en`
- `actualizado_en`

Ademas, `placa` ahora es unica e indexada. Esto evita registrar dos vehiculos con la misma placa. La base nueva tambien permite separar las unidades activas de las dadas de baja sin eliminar registros historicos.

#### Prestatario

En la base legacy, `Prestatario` contiene:

- `id_prestatario`
- `num_empleado`
- `nombre_completo`
- `telefono`

En la base nueva, `prestatarios` conserva esos atributos y agrega:

- `activo`
- `creado_en`
- `actualizado_en`

Tambien se marca `num_empleado` como unico e indexado. Esto ayuda a evitar duplicados y permite desactivar prestatarios sin borrar su historial de prestamos.

#### Prestamo

En la base legacy, `Prestamo` contiene:

- `id_prestamo`
- `id_vehiculo`
- `id_prestatario`
- `fecha_salida`
- `fecha_regreso_esperada`
- `fecha_devolucion_real`

En la base nueva, `prestamos` conserva esos atributos y agrega:

- `estado`
- `proposito`
- `destino`
- `creado_en`
- `actualizado_en`

Una diferencia importante es que en la base legacy `fecha_devolucion_real` aparece como obligatoria. En la nueva base puede quedar vacia mientras el prestamo sigue activo. Esto representa mejor el flujo real: primero se registra la salida y despues, cuando el vehiculo vuelve, se llena la devolucion real.

#### Inspeccion

En la base legacy, `Inspeccion` contiene:

- `id_inspeccion`
- `id_prestamo`
- `tipo_inspeccion`
- `fecha_inspeccion`
- `nivel_combustible`
- `estado_llantas`
- `observacion_dano`
- `ruta_foto_evidencia`

En la base nueva, `inspecciones` conserva la parte central y agrega:

- `kilometraje`
- `dano_critico`
- `creado_en`
- `actualizado_en`

Tambien elimina `ruta_foto_evidencia` de esta tabla, porque esa responsabilidad pasa a `fotos_inspeccion`. Este cambio es relevante porque una inspeccion puede tener mas de una foto, y cada foto necesita metadatos propios.

#### Encargado / Usuario

En la base legacy, `Encargado` contiene:

- `id_usuario`
- `nombre_completo`
- `correo`
- `contrasena`

En la base nueva, esta entidad se convierte en `usuarios` y contiene:

- `id_usuario`
- `nombre_completo`
- `correo`
- `password_hash`
- `activo`
- `creado_en`
- `actualizado_en`

El cambio mas importante es de seguridad. La base nueva no debe guardar contrasenas en texto plano. Por eso se usa `password_hash`, que almacena una version protegida de la contrasena.

#### Mantenimiento

En la base legacy, `Mantenimiento` contiene:

- `id_mantenimiento`
- `id_vehiculo`
- `tipo`
- `descripcion`
- `estado`

En la base nueva, `mantenimientos` conserva esos atributos y agrega:

- `id_inspeccion_origen`
- `prioridad`
- `fecha_programada`
- `kilometraje_programado`
- `fecha_realizada`
- `kilometraje_realizado`
- `costo`
- `observaciones`
- `creado_en`
- `actualizado_en`

La nueva tabla permite manejar mantenimientos preventivos y correctivos con mayor detalle. Tambien permite relacionar un mantenimiento con la inspeccion que lo origino, lo cual sirve para resolver alertas de dano critico.

### Tablas nuevas que no existian en legacy

#### `fotos_inspeccion`

Esta tabla no existia en la base legacy. Se agrego para separar la evidencia fotografica de la inspeccion. En lugar de tener una sola ruta de foto, ahora se pueden registrar varias imagenes con sus metadatos:

- nombre original
- nombre guardado
- ruta relativa
- tipo de archivo
- tamano
- observacion

Esto hace que el sistema pueda manejar evidencias de salida, entrega o mantenimiento de forma mas flexible.

#### `sesiones_carga`

Esta tabla tampoco existia en legacy. Se agrego para manejar enlaces temporales de subida de fotos. Su funcion es permitir que alguien suba evidencia desde otro dispositivo sin entrar al panel administrativo.

La tabla guarda el hash del token, la fecha de expiracion, el numero maximo de usos y si la sesion sigue activa. Esto permite un flujo mas seguro y mas facil para personal que solo necesita tomar o subir fotografias.

### Diferencias funcionales importantes

- La base legacy funcionaba como una estructura inicial de registro; la nueva base esta preparada para soportar flujos reales de uso.
- La nueva base conserva historial mediante bajas logicas, en lugar de borrar vehiculos.
- La nueva base permite que un prestamo este activo sin fecha de devolucion real.
- La nueva base separa imagenes en una tabla propia para permitir multiples evidencias.
- La nueva base mejora seguridad al cambiar `contrasena` por `password_hash`.
- La nueva base permite alertas calculadas por fecha, kilometraje y danos criticos.
- La nueva base agrega trazabilidad mediante `creado_en` y `actualizado_en`.
- La nueva base incorpora sesiones temporales para carga de evidencias sin crear cuentas adicionales.

### Conclusion de la comparacion

La base legacy representa correctamente las entidades principales del problema, pero se queda corta para operar el sistema con seguridad, evidencia fotografica multiple, bajas logicas y mantenimiento relacionado con inspecciones. La base nueva toma esa estructura inicial y la extiende para que GeoFleet pueda funcionar como una herramienta local, administrativa y usable por el Departamento de Geologia.
