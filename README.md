# Expedientes Digitales: Tarea 3 (subida de archivos)

Reto del Socio Formador **Hospital de Diagnóstico (Recursos Humanos)**.

**Integrantes:** Diego Peralta, Maria Guirola, Italo Vidaurre, Carlos Campos

**Repositorio:** https://github.com/vidaurreitalo-debug/Fase-2-del-proyecto

**Video de pruebas (YouTube):** PEGAR_AQUI_EL_ENLACE_DEL_VIDEO

## Qué hace el sistema

Administra los expedientes digitales de los empleados del hospital. Cada empleado tiene un perfil (administrativo o médico) y cada perfil exige un checklist de documentos: 5 para administrativo y 7 para médico.

El sistema permite:

- **iniciar sesión** con dos roles: **administrador** (Recursos Humanos: ve y cambia todo) y **visualizador** (Dirección, jefaturas o auditoría: solo mira y descarga);
- ver el **expediente consolidado** de cada empleado: todos sus documentos en una sola página, con vista previa de los PDF e imágenes, para imprimir o descargar juntos en un ZIP;

- elegir el **departamento** de una lista desplegable y **agregar departamentos nuevos** a esa lista;
- **registrar** empleados (con su expediente creado de forma automática según su perfil) y, si se quiere, subir su DUI en el mismo formulario;
- **subir** los documentos del expediente en **PDF, Word o imagen** (foto o escaneo en JPG o PNG), que se guardan dentro de MySQL (columna `LONGBLOB`);
- conservar el **historial de versiones**: subir de nuevo un documento crea una versión nueva y la anterior se conserva;
- **descargar** cualquier versión con su nombre original;
- mostrar el **estado** de cada documento: **vigente**, **vencido** o **versión anterior**;
- **consultar**, **modificar** y **eliminar** empleados (al eliminar se borran también sus documentos y archivos);
- ver un **resumen** que clasifica los expedientes según los archivos realmente subidos;
- ver las **alertas de vencimiento** (documentos vencidos y por vencer en los próximos 30 días);
- **guía 12:** proteger todas las rutas con una sola regla de permisos (`reglas.py`), anotar **quién subió cada archivo** (bitácora), mostrar páginas propias cuando algo falla y dejar que cada cuenta **cambie su contraseña**.

## Cómo ejecutarlo desde cero

1. Abrir el **Panel de Control de XAMPP** y presionar **Start** en **MySQL** y en **Apache**.
2. Abrir http://localhost/phpmyadmin, ir a la pestaña **Importar**, elegir el archivo `crear_bd.sql` y presionar **Importar**. Se crea la base de datos `hospital` con sus 7 tablas y los datos de ejemplo.
3. En una terminal, dentro de la carpeta del repositorio, instalar las dependencias:

```
pip install -r requirements.txt
```

4. (Opcional) Asignar de nuevo las contraseñas cifradas de las cuentas de prueba y correr las pruebas de caja negra:

```
python crear_usuarios.py
python pruebas.py
```

5. Ejecutar el sistema:

```
python app.py
```

6. Abrir en el navegador http://127.0.0.1:5000/login e iniciar sesión.

### Cuentas de prueba

| Usuario | Contraseña | Rol | Qué puede hacer |
|---|---|---|---|
| admin | admin123 | administrador | Todo: ver, registrar, modificar, subir y quitar documentos, crear cuentas |
| direccion | direccion123 | visualizador | Ver todos los expedientes, reportes y el consolidado, y descargar |
| auditoria | auditoria123 | visualizador | Lo mismo que direccion |

**Si ya tenías la base de la Tarea 3 con archivos subidos** y no quieres perderlos, no vuelvas a importar `crear_bd.sql`: en phpMyAdmin abre la base `hospital`, pestaña **SQL**, pega el contenido de `actualizar_bd_semana12.sql` y presiona **Continuar**. Solo agrega la columna `subidoPor`. Si sale `#1060 Duplicate column name`, ya estaba agregada.

La conexión está en `bd.py` y usa el usuario `root` de XAMPP con la contraseña vacía (puerto 3306, base `hospital`). Para comprobarla: `python bd.py`. Para volver a los datos iniciales basta con importar `crear_bd.sql` otra vez (la tabla `archivos` empieza vacía: los archivos se suben desde el navegador).

En la carpeta `documentos_prueba/` hay documentos **inventados** para hacer las pruebas: nunca se debe subir un DUI ni otro documento real, porque el repositorio es público.

## Estructura de archivos

```
Fase-2-del-proyecto/
|-- app.py                          # rutas de Flask y logica del sistema
|-- bd.py                           # conexion al servidor MySQL de XAMPP (python bd.py la prueba)
|-- prueba_bd.py                    # imprime datos de la base para comprobar la conexion
|-- wsgi.py                         # puente para el servidor: from app import app as application
|-- hospital_servidor.sql           # igual a crear_bd.sql pero sin CREATE DATABASE/USE (para alwaysdata)
|-- reglas.py                       # reglas del negocio sin Flask ni MySQL: permisos, archivos, estados, contrasenas
|-- pruebas.py                      # pruebas de caja negra de reglas.py (python pruebas.py)
|-- crear_usuarios.py               # asigna las contrasenas cifradas de las cuentas de prueba
|-- actualizar_bd_semana12.sql      # agrega la columna subidoPor sin borrar los datos
|-- crear_bd.sql                    # crea la base, las 7 tablas relacionadas y carga los datos
|-- requirements.txt                # flask y mysql-connector-python
|-- README.md                       # esta documentacion
|-- documentos_prueba/              # archivos ficticios para las pruebas
|-- templates/
|   |-- base.html                   # plantilla comun: menu segun el rol, mensajes y enlace a style.css
|   |-- login.html                  # inicio de sesion
|   |-- clave.html                  # cambiar mi contrasena
|   |-- error.html                  # pagina comun para sin permiso (403) y errores (500)
|   |-- usuarios.html               # cuentas de acceso (solo administrador)
|   |-- consolidado.html            # expediente consolidado con vista previa
|   |-- 403.html                    # pagina para accesos no permitidos
|   |-- empleados.html              # listado de empleados con el estado del expediente
|   |-- nuevo.html                  # registrar empleado (con subida opcional del DUI)
|   |-- editar_empleado.html        # modificar los datos de un empleado
|   |-- expediente.html             # documentos de un empleado con todas sus versiones
|   |-- subir.html                  # formulario de subida de archivos
|   |-- archivos.html               # listado de todas las versiones subidas
|   |-- documentos.html             # empleados con sus documentos (consulta con JOIN)
|   |-- vencimientos.html           # alertas de vencimiento
|   |-- resumen.html                # resumen con los contadores por clasificacion
|   |-- reporte_departamentos.html  # reporte por departamento
|   |-- departamentos.html          # lista de departamentos y formulario para agregar
|   |-- 404.html                    # pagina para registros que no existen
|-- static/
|   |-- style.css                   # hoja de estilos unica del sitio
```

## Rutas

| Ruta | Método | Qué hace |
|---|---|---|
| `/login` | GET, POST | Inicio de sesión |
| `/logout` | GET | Cierra la sesión (borra todos los datos de `session`) |
| `/clave` | GET, POST | Cambiar mi contraseña (cualquier rol) |
| `/` | GET | Redirige al listado de empleados |
| `/empleados` | GET | Lista los empleados con el estado de su expediente. Acepta `?buscar=texto` |
| `/empleados/nuevo` | GET, POST | Registra un empleado y su expediente; permite subir el DUI |
| `/empleados/<id>` | GET | Expediente: cada documento con todas sus versiones |
| `/empleados/editar/<id>` | GET, POST | Modifica nombre, departamento y fecha de ingreso |
| `/empleados/eliminar/<id>` | POST | Borra el empleado; sus documentos y archivos se borran en cascada |
| **`/empleados/<id>/subir`** | GET, POST | **Subida** de un archivo (acepta `?documento=<id>` para elegirlo de una vez) |
| **`/archivos`** | GET | **Listado** de todas las versiones subidas. Acepta `?estado=vigente`, `vencido` o `version anterior` |
| **`/archivos/<id>/eliminar`** | POST | **Quita** una versión subida (solo administrador) |
| **`/archivos/<id>/ver`** | GET | Muestra el archivo en el navegador (PDF o imagen) |
| **`/empleados/<id>/consolidado`** | GET | **Expediente consolidado**: todos los documentos con su vista previa |
| **`/empleados/<id>/consolidado/zip`** | GET | Descarga en un ZIP la versión actual de todos sus documentos |
| `/usuarios` | GET, POST | Lista de cuentas y formulario para crear una |
| `/usuarios/eliminar/<id>` | POST | Elimina una cuenta (no la propia) |
| **`/archivos/<id>/descargar`** | GET | **Descarga** el archivo con su nombre original; 404 si no existe |
| `/documentos` | GET | Todos los empleados con sus documentos (consulta con **JOIN**) |
| `/documentos/csv` | GET | Descarga el listado en CSV, con versión, archivo y vencimiento |
| `/vencimientos` | GET | Alertas: documentos vencidos, por vencer y al día |
| `/departamentos` | GET, POST | Lista de departamentos (con cuántos empleados tiene cada uno) y formulario para agregar uno nuevo |
| `/resumen` | GET | Clasifica los expedientes y cuenta cuántos hay de cada tipo. Acepta `?estado=` |
| `/reporte/departamentos` | GET | Contadores y acumuladores por departamento |
| `/api/expediente/<id>` | GET | Estado del expediente en JSON |

Sin sesión iniciada, todas las rutas redirigen a `/login`. Antes de cada ruta, `revisarAcceso()` le pregunta a `permitido(rol, ruta, metodo)` de `reglas.py` si el rol puede entrar; si no, responde la página **403**. Las rutas de consulta y descarga las pueden usar los dos roles.

Todas las sentencias SQL usan parámetros con `%s`. Los `UPDATE` y `DELETE` siempre llevan `WHERE`.

## Base de datos (`hospital`)

En esta entrega se **unificó** el catálogo de documentos. Antes la tabla `checklist` repetía el nombre del documento para cada perfil (el DUI tenía un id para administrativo y otro para médico). Ahora cada documento existe **una sola vez** en `tipos_documento` y el resto de las tablas lo usan por su id.

```
departamentos   1 ── * empleados
tipos_documento 1 ── * checklist           (que documentos exige cada perfil)
tipos_documento 1 ── * documentos
empleados       1 ── * documentos          ON DELETE CASCADE
documentos      1 ── * archivos            ON DELETE CASCADE
usuarios        1 ── * archivos            ON DELETE SET NULL  (subidoPor: quien subio el archivo)
```

**Tabla `usuarios`** (login):

| Campo | Tipo | Descripción |
|---|---|---|
| id | INT AUTO_INCREMENT | Llave primaria |
| usuario | VARCHAR(40) UNIQUE | Nombre para entrar |
| contrasena | VARCHAR(255) | Contraseña **cifrada** con `generate_password_hash` (nunca en texto) |
| nombre | VARCHAR(80) | Persona o área de la cuenta (Recursos Humanos, Dirección Médica...) |
| rol | VARCHAR(20) | `administrador` o `visualizador` |

**Tabla `tipos_documento`** (catálogo único):

| Campo | Tipo | Descripción |
|---|---|---|
| id | INT AUTO_INCREMENT | Llave primaria |
| nombre | VARCHAR(60) UNIQUE | DUI, Titulo academico, Solvencia de la PNC, etc. |
| requiereVencimiento | TINYINT(1) | 1 = la fecha de vencimiento es obligatoria (DUI) |

**Tabla `checklist`**: id, perfil (VARCHAR) y tipoDocumentoId (**llave foránea** hacia `tipos_documento.id`).

**Tabla `departamentos`**: id y nombre (`UNIQUE`, no se puede repetir). El script carga una lista básica de 10 departamentos; desde `/departamentos` se pueden agregar más, y todos aparecen en el menú desplegable de los formularios.

**Tabla `empleados`** (tabla principal): id, nombre, perfil, departamentoId (**llave foránea** hacia `departamentos.id`) y fechaIngreso. Las consultas traen el nombre del departamento con un JOIN.

**Tabla `documentos`** (el expediente: un registro por documento del checklist del empleado):

| Campo | Tipo | Descripción |
|---|---|---|
| id | INT AUTO_INCREMENT | Llave primaria |
| empleadoId | INT | **Llave foránea** hacia `empleados.id` con `ON DELETE CASCADE` |
| tipoDocumentoId | INT | **Llave foránea** hacia `tipos_documento.id` |

**Tabla `archivos`** (cada versión subida):

| Campo | Tipo | Descripción |
|---|---|---|
| id | INT AUTO_INCREMENT | Llave primaria |
| documentoId | INT | **Llave foránea** hacia `documentos.id` con `ON DELETE CASCADE` |
| version | INT | 1, 2, 3... (no se repite para el mismo documento) |
| nombreOriginal | VARCHAR(255) | Nombre con el que se subió el archivo |
| tamano | INT | Tamaño en bytes |
| contenido | LONGBLOB | El archivo completo |
| fechaVencimiento | DATE | Obligatoria para el DUI; opcional para los demás |
| fechaSubida | DATETIME | Se llena sola con la fecha y hora de la subida |
| subidoPor | INT NULL | **Llave foránea** hacia `usuarios.id` con `ON DELETE SET NULL`: cuenta que subió la versión (bitácora). Es NULL en los archivos subidos antes de la guía 12 |

El tipo de documento de cada archivo se obtiene con su `documentoId` → `tipoDocumentoId`, sin repetir el nombre.

**Sin huérfanos:** al eliminar un empleado, MySQL borra sus documentos y, en cadena, todos sus archivos.

**Los listados no traen el archivo:** todas las consultas de los listados usan `SELECT` solo con las columnas que muestran. La única consulta que lee la columna `contenido` es la de la descarga.

## Subida de archivos

El formulario lleva `method="POST"` y `enctype="multipart/form-data"`; en Flask el archivo se recibe con `request.files`. Antes de guardar se valida, en este orden:

1. Que se eligió un tipo de documento del expediente de ese empleado.
2. Que se eligió un archivo.
3. Que la extensión es `.pdf`, `.doc`, `.docx`, `.jpg`, `.jpeg` o `.png` (sin importar mayúsculas).
4. Que el archivo no está vacío.
5. Que no pasa de **500 KB**.
6. Que la fecha de vencimiento es válida, y que existe si el documento es el DUI.

Si algo falla no se guarda nada y se muestra el mensaje de error.

**Tamaño máximo:** el MySQL de XAMPP trae `max_allowed_packet=1M`; con un límite de 500 KB el archivo siempre cabe. Para aceptar archivos más pesados se cambia `max_allowed_packet=16M` en el `my.ini` de XAMPP, se reinicia MySQL y se sube la constante `TAMANO_MAXIMO_KB` en `app.py`.

## Login y roles

El login revisa el usuario en la tabla `usuarios` y compara la contraseña escrita con la cifrada usando `check_password_hash`. Si coinciden, guarda en `session` el id de la cuenta, su rol y su empleado. La función `revisarSesion()`, marcada con `@app.before_request`, se ejecuta antes de cada ruta y manda al login a quien no ha iniciado sesión.

| Rol | Quién es en el hospital | Qué puede hacer |
|---|---|---|
| administrador | Personal de Recursos Humanos, que lleva los expedientes | Ver todo, registrar y modificar empleados, subir documentos y **quitarlos**, eliminar empleados, agregar departamentos y crear cuentas |
| visualizador | Dirección Médica, jefaturas de departamento o auditoría, que consultan los expedientes | Ver expedientes, documentos, reportes, alertas y el consolidado, y **descargar**; no puede cambiar nada |

En las plantillas, la variable `esAdmin` (enviada con `@app.context_processor`) muestra u oculta los botones de cambiar. Así el visualizador no los ve, y si intenta entrar a la ruta escribiéndola a mano, `soloAdmin()` lo bloquea con 403.

**Quitar un documento:** el administrador puede borrar una versión subida por error con el botón **Quitar**. Si era la versión más reciente, la anterior vuelve a ser la actual y su estado se recalcula.

## Expediente consolidado

La página `/empleados/<id>/consolidado` junta en una sola vista la ficha del empleado, sus contadores, un índice de todos sus documentos y la versión actual de cada uno. Los PDF se muestran dentro de la página y las imágenes se ven directamente; los Word se descargan. Desde ahí se puede **imprimir** el expediente o **descargarlo completo en un ZIP**, armado en memoria con `zipfile`.

## Cómo funcionan las versiones y los estados

**Versiones:** subir un documento nunca reemplaza al anterior. La función `guardarArchivo()` calcula la versión siguiente con `SELECT MAX(version)` (si no hay ninguna, la primera es 1) e inserta un registro nuevo. El expediente y `/archivos` muestran todas las versiones de la más reciente a la más antigua.

**Estado de cada versión** (función `estadoArchivo()`, con `if/elif/else`):

| Condición | Estado |
|---|---|
| Su versión es menor que la última del documento | **versión anterior** |
| Es la última y su fecha de vencimiento ya pasó | **vencido** |
| En cualquier otro caso | **vigente** |

Un documento sin archivos se muestra como **pendiente**.

## Cómo funciona el resumen

La función `obtenerExpedientes()` recorre con `for` todos los empleados y, para cada uno, recorre sus documentos contando cuántos tienen la última versión **vigente** y cuántos **vencida**. Después `evaluarEstado()` decide:

- ningún archivo subido → **sin iniciar**;
- menos documentos vigentes que los requeridos → **incompleto** (un documento vencido no cuenta);
- todos los documentos vigentes → **completo**.

La ruta `/resumen` recorre esa lista y suma 1 al contador de cada clasificación, y además cuenta cuántos expedientes tienen documentos vencidos.

## Equipo: parte del código y mejora individual de cada integrante

| Integrante | Usuario de GitHub | Mejora individual (Desafío 2) | Adaptación a los archivos (Tarea 3) |
|---|---|---|---|
| Italo Vidaurre | vidaurreitalo-debug | **Filtro por clasificación** en `/resumen` (`?estado=`) | El resumen clasifica con los archivos subidos y `/archivos` filtra por estado del documento (vigente, vencido, versión anterior) |
| Carlos Campos | Camp3s | **Búsqueda por texto** en `/empleados` (`?buscar=`) | También encuentra al empleado por el **nombre del archivo** subido |
| Majo Guirola | MajoGuirola | **Exportar a CSV** (`/documentos/csv`) | El CSV incluye estado, versión actual, nombre del archivo, vencimiento y fecha de subida |
| Diego Peralta | Leapeonn | **Reporte por departamento** (`/reporte/departamentos`) | Cuenta documentos vigentes y acumula los vencidos por departamento |

**Mejora extra del equipo: alertas de vencimiento** (`/vencimientos`). Revisa la versión actual de cada documento con fecha de vencimiento, calcula los días que le faltan y lo clasifica con `if/elif/else` como **vencido**, **por vencer** (30 días o menos) o **al día**. Muestra contadores y un botón para subir la renovación.

## Guía 12: usuarios, roles y errores

| Paso de la guía | Cómo quedó en este proyecto |
|---|---|
| 1. Base y contraseñas | Columna `archivos.subidoPor` (llave foránea a `usuarios`). `crear_usuarios.py` cifra las contraseñas con `generate_password_hash`. `actualizar_bd_semana12.sql` la agrega sin borrar datos |
| 2. Regla de permisos | `permitido(rol, ruta, metodo)` en `reglas.py`, sin Flask ni MySQL. El administrador puede todo; el visualizador no puede hacer POST (salvo `/clave`) ni abrir `/empleados/nuevo`, `/empleados/editar/`, `/empleados/eliminar/`, `/usuarios` o `.../subir`; un rol desconocido no entra a nada |
| 3. Iniciar y cerrar sesión | `/login` compara con `check_password_hash` y da el mismo mensaje si falla el usuario o la contraseña; `/logout` borra la sesión |
| 4. Proteger todas las rutas | `@app.before_request revisarAcceso()`: rutas libres (`/login`, `/logout`, `/static/`), dirección inexistente → 404, sin sesión → `/login`, sin permiso → `error.html` con 403 |
| 5. Un menú para cada rol | `base.html` muestra u oculta Registrar y Administrar con `esAdmin`; junto a Cerrar sesión está **Mi contraseña** |
| 6. Bitácora | `guardarArchivo()` guarda `session["usuarioId"]` en `subidoPor`; el expediente, `/archivos`, el consolidado y el CSV muestran **Subido por** (con `LEFT JOIN usuarios`) |
| 7. Manejo de errores | `try/except mysql.connector.Error` al subir (el mensaje sale en la misma página) y `@app.errorhandler` para 404, `mysql.connector.Error` y 500 |
| 8. Pruebas de caja negra | `python pruebas.py`: 41 casos válidos, inválidos y de límite de `reglas.py` |
| 9. Práctica independiente | `/clave` con `validarClave(nueva, confirmacion)`: mínimo 8 caracteres, letras y números, y que coincidan. Si la actual es incorrecta, se muestran todos los errores juntos |

## Guía 13: publicar en alwaysdata

En los comandos, cambia `CUENTA` por el nombre de tu cuenta de alwaysdata. La base del servidor se llama `CUENTA_hospital`.

| En tu PC (XAMPP) | En el servidor (alwaysdata) |
|---|---|
| `python app.py` | Sitio **Python WSGI** con `wsgi.py` |
| `localhost`, usuario `root`, sin contraseña | `mysql-CUENTA.alwaysdata.net`, usuario `CUENTA`, con contraseña |
| Base `hospital` | Base `CUENTA_hospital` |
| `venv\Scripts\activate` | `source venv/bin/activate` |

**1. Paquete:** en phpMyAdmin exporta la base `hospital` (Exportar → Rápido → SQL) y guarda el archivo **dentro** de la carpeta del proyecto. Así viajan también los archivos subidos. Si prefieres empezar con los datos de ejemplo, usa `hospital_servidor.sql`. Después comprime la **carpeta** `Tarea3-Expedientes` en un zip.

**2 a 5.** Crea la cuenta gratuita y una sola contraseña (SSH, MySQL y WebDAV). Crea la base `CUENTA_hospital` y sube el zip por WebDAV.

**6. Consola: descomprime e instala**
```
unzip Tarea3-Expedientes.zip -x "*/venv/*" "*/__pycache__/*"
cd Tarea3-Expedientes
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**7. Importa la base y conecta `bd.py`**
```
mysql -h mysql-CUENTA.alwaysdata.net -u CUENTA -p CUENTA_hospital < hospital.sql
nano bd.py
```
En `bd.py` cambia solo el diccionario `SERVIDOR` (Ctrl+O, Enter para guardar y Ctrl+X para salir):
```python
SERVIDOR = {
    "host": "mysql-CUENTA.alwaysdata.net",
    "port": 3306,
    "user": "CUENTA",
    "password": "TU_CLAVE_MYSQL",
    "database": "CUENTA_hospital",
}
```
Comprueba con `python prueba_bd.py` (o `python bd.py`).

**8. Sitio Python:** Web → Sites → engrane. Type **Python WSGI**. Application path `Tarea3-Expedientes/wsgi.py`, Working directory `Tarea3-Expedientes`, virtualenv directory `Tarea3-Expedientes/venv`. Presiona Submit.

**9. Prueba:** abre `https://CUENTA.alwaysdata.net/login` y entra con `admin / admin123`. Si algo falla, revisa el registro con `ls admin/logs/uwsgi` y `tail -20 admin/logs/uwsgi/NUMERO.log`. Después de cambiar un archivo, cópialo por WebDAV y pulsa **Restart** en Web → Sites. **No reemplaces el `bd.py` del servidor** con el de tu PC.

**10. Práctica independiente**
- Reto 1: el pie de todas las páginas muestra el equipo y la fecha de hoy (`base.html` y `hoy` en `app.py`). Para actualizarlo en internet basta copiar esos dos archivos y reiniciar el sitio.
- Reto 2: el otro equipo entra como `direccion` y escribe a mano, por ejemplo, `/empleados/nuevo`; debe ver **403 Sin permiso**.
- Reto 3: registra un empleado en el sitio publicado y compruébalo desde la consola:
```
mysql -h mysql-CUENTA.alwaysdata.net -u CUENTA -p CUENTA_hospital -e "SELECT id, nombre, perfil, fechaIngreso FROM empleados ORDER BY id DESC LIMIT 3"
```
