import csv
import io
import zipfile
import mysql.connector
from datetime import date, datetime
from flask import (Flask, render_template, request, redirect, jsonify, abort,
                   Response, send_file, flash, session)
from werkzeug.security import check_password_hash, generate_password_hash

# Conexion al servidor MySQL de XAMPP (los datos del servidor estan en bd.py)
from bd import conectar
# Reglas del negocio (guia 12): no usan Flask ni MySQL y se prueban con pruebas.py
from reglas import (TAMANO_MAXIMO_KB, validarNombreTamano, validarVencimiento, estadoArchivo,
                    evaluarEstado, permitido, validarClave)

app = Flask(__name__)
app.json.sort_keys = False
# La clave secreta la necesitan flash() y session (el login) para guardar datos entre paginas
app.secret_key = "expedientes-digitales-tarea3"

# Extensiones que el navegador puede mostrar como imagen
EXTENSIONES_IMAGEN = [".jpg", ".jpeg", ".png"]
# Roles del login
ROLES = ["administrador", "visualizador"]
# Dias antes del vencimiento en que un documento se marca "por vencer"
DIAS_AVISO = 30



# ---------------------------------------------------------------------
# Login y permisos
#   administrador = Recursos Humanos: ve todo, registra, modifica,
#                   sube y quita documentos, y crea las cuentas.
#   visualizador  = Direccion, jefaturas o auditoria: solo mira y descarga.
# ---------------------------------------------------------------------
def esAdmin():
    return session.get("rol") == "administrador"


def soloAdmin():
    # Segunda revision dentro de las rutas que CAMBIAN algo (registrar, editar,
    # subir, quitar, eliminar). revisarAcceso ya las protege; esto es por si acaso.
    if not esAdmin():
        abort(403)


@app.context_processor
def datosParaPlantillas():
    # esAdmin queda disponible en todas las plantillas para mostrar u ocultar botones.
    # hoy (guia 13, reto 1): la fecha que se muestra en el pie de todas las paginas.
    return {"esAdmin": esAdmin(), "hoy": date.today()}


# Rutas que se abren sin haber iniciado sesion
RUTAS_LIBRES = ("/login", "/logout", "/static/")


@app.before_request
def revisarAcceso():
    """Se ejecuta antes de CADA ruta (guia 12): decide si la persona puede entrar.
    Si devuelve algo, esa es la respuesta; si devuelve None, la ruta sigue normal."""
    if request.path.startswith(RUTAS_LIBRES):
        return None
    if request.url_rule is None:
        # La direccion no existe: responde la pagina 404
        return None
    if "usuarioId" not in session:
        return redirect("/login")
    if not permitido(session.get("rol"), request.path, request.method):
        return render_template("error.html", codigo=403, titulo="Sin permiso",
                               mensaje="Su rol (" + session.get("rol", "") + ") no puede abrir esta pagina."), 403
    return None


def tipoArchivo(nombre):
    # Dice como mostrar un archivo en el navegador segun su extension
    nombre = nombre.lower()
    if nombre.endswith(".pdf"):
        return "pdf"
    elif nombre.endswith(tuple(EXTENSIONES_IMAGEN)):
        return "imagen"
    else:
        return "word"


# ---------------------------------------------------------------------
# Filtros para mostrar datos en las plantillas
# ---------------------------------------------------------------------
@app.template_filter("fecha")
def formatoFecha(valor):
    # Muestra una fecha como dd/mm/aaaa (o un guion si esta vacia)
    if valor is None or valor == "":
        return "-"
    return valor.strftime("%d/%m/%Y")


@app.template_filter("kb")
def formatoKb(bytes):
    # Muestra un tamano en KB con un decimal
    return str(round(bytes / 1024, 1)) + " KB"


# ---------------------------------------------------------------------
# Funciones de apoyo
# ---------------------------------------------------------------------
def obtenerPerfiles(conexion):
    # Los perfiles validos salen del checklist guardado en la base de datos
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT DISTINCT perfil FROM checklist ORDER BY perfil")
    filas = cursor.fetchall()
    cursor.close()
    perfiles = []
    for fila in filas:
        perfiles.append(fila["perfil"])
    return perfiles


# Consulta de empleados con el nombre de su departamento (JOIN).
# Se le agrega al final el WHERE o el ORDER BY que haga falta.
SQL_EMPLEADOS = ("SELECT e.id, e.nombre, e.perfil, e.departamentoId, dep.nombre AS departamento, "
                 "e.fechaIngreso FROM empleados e "
                 "JOIN departamentos dep ON dep.id = e.departamentoId ")


def obtenerDepartamentos(conexion):
    # Lista de departamentos para el menu desplegable de los formularios
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre FROM departamentos ORDER BY nombre")
    departamentos = cursor.fetchall()
    cursor.close()
    return departamentos


def validarEmpleado(datos, perfiles, departamentos):
    # Devuelve el mensaje de error, o "" si los datos son correctos
    if datos["nombre"] == "" or datos["departamentoId"] == "" or datos["fechaIngreso"] == "":
        return "Todos los campos son obligatorios."
    if not datos["nombre"].replace(" ", "").isalpha():
        return "El nombre solo puede tener letras y espacios."
    if datos["perfil"] not in perfiles:
        return "Perfil no reconocido. Perfiles validos: " + ", ".join(perfiles)
    # El departamento debe ser uno de la lista guardada en la base de datos
    idsDepartamentos = []
    for departamento in departamentos:
        idsDepartamentos.append(str(departamento["id"]))
    if datos["departamentoId"] not in idsDepartamentos:
        return "Elija un departamento de la lista."
    try:
        fecha = datetime.strptime(datos["fechaIngreso"], "%Y-%m-%d").date()
    except ValueError:
        return "La fecha de ingreso no es valida (formato AAAA-MM-DD)."
    if fecha > date.today():
        return "La fecha de ingreso no puede ser futura."
    return ""


def validarArchivo(archivo):
    # Revisa el archivo recibido con request.files.
    # Devuelve (error, nombreOriginal, contenido). Si error no es "", no se guarda nada.
    if archivo is None or archivo.filename == "":
        return "Elija un archivo para subir.", "", None
    # Nombre original sin la ruta de la carpeta (algunos navegadores la envian)
    nombreOriginal = archivo.filename.replace("\\", "/").split("/")[-1]
    contenido = archivo.read()
    # La regla (extension, vacio, tamano) esta en reglas.py
    error = validarNombreTamano(nombreOriginal, len(contenido))
    if error != "":
        return error, "", None
    return "", nombreOriginal, contenido


def guardarArchivo(cursor, documentoId, nombreOriginal, contenido, fechaVencimiento):
    # Nunca reemplaza: calcula la version siguiente y guarda un registro nuevo.
    # Bitacora (guia 12): subidoPor guarda el id de la cuenta que subio el archivo.
    cursor.execute("SELECT MAX(version) AS ultima FROM archivos WHERE documentoId = %s", (documentoId,))
    fila = cursor.fetchone()
    if fila["ultima"] is None:
        version = 1
    else:
        version = fila["ultima"] + 1
    cursor.execute(
        "INSERT INTO archivos (documentoId, version, nombreOriginal, tamano, contenido, fechaVencimiento, subidoPor) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (documentoId, version, nombreOriginal, len(contenido), contenido, fechaVencimiento,
         session.get("usuarioId"))
    )
    return version


def obtenerDocumentos(conexion, empleadoId=None):
    # Documentos del expediente (JOIN de 3 tablas) con sus versiones subidas.
    # Si se manda empleadoId, solo trae los de ese empleado.
    cursor = conexion.cursor(dictionary=True)
    sqlDocumentos = ("SELECT d.id, d.empleadoId, e.nombre, e.perfil, dep.nombre AS departamento, "
                     "t.nombre AS documento, t.requiereVencimiento "
                     "FROM documentos d "
                     "JOIN empleados e ON e.id = d.empleadoId "
                     "JOIN departamentos dep ON dep.id = e.departamentoId "
                     "JOIN tipos_documento t ON t.id = d.tipoDocumentoId ")
    # Los listados NO traen la columna contenido: solo los datos que se muestran
    # Bitacora: LEFT JOIN con usuarios para saber quien subio cada version
    # (LEFT porque los archivos subidos antes de la guia 12 no tienen subidoPor)
    sqlArchivos = ("SELECT a.id, a.documentoId, a.version, a.nombreOriginal, a.tamano, "
                   "a.fechaVencimiento, a.fechaSubida, u.nombre AS subidoPor "
                   "FROM archivos a JOIN documentos d ON d.id = a.documentoId "
                   "LEFT JOIN usuarios u ON u.id = a.subidoPor ")
    if empleadoId is None:
        cursor.execute(sqlDocumentos + "ORDER BY e.nombre, d.id")
        documentos = cursor.fetchall()
        cursor.execute(sqlArchivos + "ORDER BY a.documentoId, a.version DESC")
        archivos = cursor.fetchall()
    else:
        cursor.execute(sqlDocumentos + "WHERE d.empleadoId = %s ORDER BY d.id", (empleadoId,))
        documentos = cursor.fetchall()
        cursor.execute(sqlArchivos + "WHERE d.empleadoId = %s ORDER BY a.documentoId, a.version DESC",
                       (empleadoId,))
        archivos = cursor.fetchall()
    cursor.close()

    for documento in documentos:
        # Versiones de este documento, de la mas reciente a la mas antigua
        versiones = []
        for archivo in archivos:
            if archivo["documentoId"] == documento["id"]:
                versiones.append(archivo)

        if len(versiones) == 0:
            documento["estado"] = "pendiente"
            documento["actual"] = None
            documento["version"] = 0
        else:
            versionMaxima = versiones[0]["version"]
            for archivo in versiones:
                archivo["estado"] = estadoArchivo(archivo, versionMaxima)
                archivo["tipo"] = tipoArchivo(archivo["nombreOriginal"])
            documento["actual"] = versiones[0]
            documento["estado"] = versiones[0]["estado"]
            documento["version"] = versionMaxima
        documento["versiones"] = versiones

    return documentos


def obtenerExpedientes(conexion):
    # Recorre todos los empleados y cuenta sus documentos vigentes y vencidos
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(SQL_EMPLEADOS + "ORDER BY e.nombre")
    empleados = cursor.fetchall()
    cursor.close()
    documentos = obtenerDocumentos(conexion)

    expedientes = []
    for empleado in empleados:
        requeridos = 0
        vigentes = 0
        vencidos = 0
        subidos = 0
        for documento in documentos:
            if documento["empleadoId"] == empleado["id"]:
                requeridos = requeridos + 1
                if documento["estado"] == "vigente":
                    vigentes = vigentes + 1
                    subidos = subidos + 1
                elif documento["estado"] == "vencido":
                    vencidos = vencidos + 1
                    subidos = subidos + 1

        expedientes.append({
            "id": empleado["id"],
            "nombre": empleado["nombre"],
            "perfil": empleado["perfil"],
            "departamento": empleado["departamento"],
            "fechaIngreso": empleado["fechaIngreso"],
            "documentosVigentes": vigentes,
            "documentosVencidos": vencidos,
            "documentosRequeridos": requeridos,
            "documentosPendientes": requeridos - vigentes,
            "estado": evaluarEstado(vigentes, subidos, requeridos)
        })

    return expedientes


# ---------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------
@app.route("/")
def inicio():
    return redirect("/empleados")


# LOGIN: revisa el usuario y la contrasena cifrada, y guarda los datos en la sesion
@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    usuario = ""
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        contrasena = request.form.get("contrasena", "")
        if usuario == "" or contrasena == "":
            error = "Escriba su usuario y su contrasena."
        else:
            conexion = conectar()
            cursor = conexion.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, usuario, contrasena, nombre, rol FROM usuarios WHERE usuario = %s",
                (usuario,))
            cuenta = cursor.fetchone()
            cursor.close()
            conexion.close()
            # check_password_hash compara lo escrito con la contrasena cifrada
            if cuenta is None or not check_password_hash(cuenta["contrasena"], contrasena):
                error = "Usuario o contrasena incorrectos."
            else:
                session.clear()
                session["usuarioId"] = cuenta["id"]
                session["usuario"] = cuenta["usuario"]
                session["rol"] = cuenta["rol"]
                session["nombre"] = cuenta["nombre"]
                flash("Bienvenida o bienvenido, " + cuenta["nombre"] + ".", "exito")
                return redirect("/")
    return render_template("login.html", error=error, usuario=usuario)


@app.route("/logout")
def logout():
    # Salir borra todos los datos de la sesion
    session.clear()
    flash("Sesion cerrada.", "exito")
    return redirect("/login")


# CAMBIAR MI CONTRASENA (practica independiente de la guia 12).
# Cualquier rol puede cambiar SU propia contrasena.
@app.route("/clave", methods=["GET", "POST"])
def cambiarClave():
    errores = []
    if request.method == "POST":
        actual = request.form.get("actual", "")
        nueva = request.form.get("nueva", "")
        confirmacion = request.form.get("confirmacion", "")

        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT contrasena FROM usuarios WHERE id = %s", (session["usuarioId"],))
        cuenta = cursor.fetchone()

        # Se juntan TODOS los errores para mostrarlos de una vez
        if cuenta is None or not check_password_hash(cuenta["contrasena"], actual):
            errores.append("La contrasena actual es incorrecta.")
        errores = errores + validarClave(nueva, confirmacion)

        if len(errores) == 0:
            cursor.execute("UPDATE usuarios SET contrasena = %s WHERE id = %s",
                           (generate_password_hash(nueva), session["usuarioId"]))
            conexion.commit()
        cursor.close()
        conexion.close()

        if len(errores) == 0:
            flash("Contrasena actualizada.", "exito")
            return redirect("/")
    return render_template("clave.html", errores=errores)


# CONSULTAR: listado de empleados con el estado de su expediente
# MEJORA (Carlos Campos): busqueda por nombre, departamento o nombre de archivo
@app.route("/empleados")
def listarEmpleados():
    buscar = request.args.get("buscar", "").strip()
    conexion = conectar()
    expedientes = obtenerExpedientes(conexion)

    if buscar != "":
        # Los % son comodines de LIKE: buscan el texto en cualquier parte.
        # El texto del usuario va como parametro %s, nunca pegado al SQL.
        # LEFT JOIN: tambien aparecen empleados que todavia no tienen archivos.
        patron = "%" + buscar + "%"
        cursor = conexion.cursor(dictionary=True)
        cursor.execute(
            "SELECT DISTINCT e.id FROM empleados e "
            "JOIN departamentos dep ON dep.id = e.departamentoId "
            "LEFT JOIN documentos d ON d.empleadoId = e.id "
            "LEFT JOIN archivos a ON a.documentoId = d.id "
            "WHERE e.nombre LIKE %s OR dep.nombre LIKE %s OR a.nombreOriginal LIKE %s",
            (patron, patron, patron)
        )
        filas = cursor.fetchall()
        cursor.close()

        idsEncontrados = []
        for fila in filas:
            idsEncontrados.append(fila["id"])

        # Solo se dejan los expedientes de los empleados encontrados
        encontrados = []
        for expediente in expedientes:
            if expediente["id"] in idsEncontrados:
                encontrados.append(expediente)
        expedientes = encontrados

    conexion.close()
    return render_template("empleados.html", expedientes=expedientes, buscar=buscar)


# REGISTRAR: formulario para registrar un empleado (y, si se quiere, subir su DUI)
@app.route("/empleados/nuevo", methods=["GET", "POST"])
def registrarEmpleado():
    soloAdmin()
    conexion = conectar()
    perfiles = obtenerPerfiles(conexion)
    departamentos = obtenerDepartamentos(conexion)
    error = ""
    datos = {"nombre": "", "perfil": "", "departamentoId": "", "fechaIngreso": "", "venceDui": ""}

    if request.method == "POST":
        datos["nombre"] = request.form.get("nombre", "").strip()
        datos["perfil"] = request.form.get("perfil", "").strip().lower()
        datos["departamentoId"] = request.form.get("departamentoId", "").strip()
        datos["fechaIngreso"] = request.form.get("fechaIngreso", "").strip()
        datos["venceDui"] = request.form.get("venceDui", "").strip()
        archivoDui = request.files.get("archivoDui")

        # 1. Validar los datos del empleado
        error = validarEmpleado(datos, perfiles, departamentos)

        # 2. El DUI es opcional al registrar; si se eligio un archivo, se valida
        subirDui = archivoDui is not None and archivoDui.filename != ""
        if error == "" and subirDui:
            error, nombreDui, contenidoDui = validarArchivo(archivoDui)
            if error == "":
                error, fechaDui = validarVencimiento(datos["venceDui"], True)

        # 3. Si no hay error, guardar el empleado (padre) y despues su expediente (hijos)
        if error == "":
            cursor = conexion.cursor(dictionary=True)
            cursor.execute(
                "INSERT INTO empleados (nombre, perfil, departamentoId, fechaIngreso) VALUES (%s, %s, %s, %s)",
                (datos["nombre"], datos["perfil"], int(datos["departamentoId"]), datos["fechaIngreso"])
            )
            # id que MySQL le dio al empleado nuevo: es la llave foranea de sus documentos
            empleadoId = cursor.lastrowid

            cursor.execute("SELECT tipoDocumentoId FROM checklist WHERE perfil = %s ORDER BY id",
                           (datos["perfil"],))
            checklist = cursor.fetchall()
            for fila in checklist:
                cursor.execute("INSERT INTO documentos (empleadoId, tipoDocumentoId) VALUES (%s, %s)",
                               (empleadoId, fila["tipoDocumentoId"]))

            if subirDui:
                cursor.execute(
                    "SELECT d.id FROM documentos d JOIN tipos_documento t ON t.id = d.tipoDocumentoId "
                    "WHERE d.empleadoId = %s AND t.nombre = %s", (empleadoId, "DUI"))
                documentoDui = cursor.fetchone()
                if documentoDui is not None:
                    guardarArchivo(cursor, documentoDui["id"], nombreDui, contenidoDui, fechaDui)

            conexion.commit()
            cursor.close()
            conexion.close()
            flash("Empleado " + datos["nombre"] + " registrado correctamente.", "exito")
            return redirect("/empleados/" + str(empleadoId))

    conexion.close()
    return render_template("nuevo.html", error=error, datos=datos, perfiles=perfiles,
                           departamentos=departamentos, tamanoMaximo=TAMANO_MAXIMO_KB)


# CONSULTAR un expediente: documentos de un empleado con todas sus versiones
@app.route("/empleados/<int:empleadoId>")
def verExpediente(empleadoId):
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(SQL_EMPLEADOS + "WHERE e.id = %s", (empleadoId,))
    empleado = cursor.fetchone()
    cursor.close()
    if empleado is None:
        conexion.close()
        abort(404)

    documentos = obtenerDocumentos(conexion, empleadoId)
    conexion.close()

    vigentes = 0
    vencidos = 0
    for documento in documentos:
        if documento["estado"] == "vigente":
            vigentes = vigentes + 1
        elif documento["estado"] == "vencido":
            vencidos = vencidos + 1
    estado = evaluarEstado(vigentes, vigentes + vencidos, len(documentos))

    if len(documentos) > 0:
        avance = round(vigentes * 100 / len(documentos))
    else:
        avance = 0

    return render_template("expediente.html", empleado=empleado, documentos=documentos,
                           vigentes=vigentes, vencidos=vencidos, estado=estado, avance=avance)


# MODIFICAR: editar los datos de un empleado (el perfil no cambia porque define su checklist)
@app.route("/empleados/editar/<int:empleadoId>", methods=["GET", "POST"])
def editarEmpleado(empleadoId):
    soloAdmin()
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(SQL_EMPLEADOS + "WHERE e.id = %s", (empleadoId,))
    empleado = cursor.fetchone()
    if empleado is None:
        cursor.close()
        conexion.close()
        abort(404)

    departamentos = obtenerDepartamentos(conexion)
    error = ""
    datos = {"nombre": empleado["nombre"], "perfil": empleado["perfil"],
             "departamentoId": str(empleado["departamentoId"]), "fechaIngreso": str(empleado["fechaIngreso"])}

    if request.method == "POST":
        datos["nombre"] = request.form.get("nombre", "").strip()
        datos["departamentoId"] = request.form.get("departamentoId", "").strip()
        datos["fechaIngreso"] = request.form.get("fechaIngreso", "").strip()
        error = validarEmpleado(datos, [empleado["perfil"]], departamentos)
        if error == "":
            cursor.execute(
                "UPDATE empleados SET nombre = %s, departamentoId = %s, fechaIngreso = %s WHERE id = %s",
                (datos["nombre"], int(datos["departamentoId"]), datos["fechaIngreso"], empleadoId)
            )
            conexion.commit()
            cursor.close()
            conexion.close()
            flash("Datos de " + datos["nombre"] + " actualizados.", "exito")
            return redirect("/empleados/" + str(empleadoId))

    cursor.close()
    conexion.close()
    return render_template("editar_empleado.html", empleado=empleado, datos=datos, error=error,
                           departamentos=departamentos)


# SUBIR ARCHIVO: formulario con enctype multipart/form-data.
# Cada subida crea una version nueva; las anteriores se conservan.
@app.route("/empleados/<int:empleadoId>/subir", methods=["GET", "POST"])
def subirArchivo(empleadoId):
    soloAdmin()
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(SQL_EMPLEADOS + "WHERE e.id = %s", (empleadoId,))
    empleado = cursor.fetchone()
    cursor.close()
    if empleado is None:
        conexion.close()
        abort(404)

    documentos = obtenerDocumentos(conexion, empleadoId)
    error = ""
    documentoElegido = request.args.get("documento", "")
    fechaVencimiento = ""

    if request.method == "POST":
        documentoElegido = request.form.get("documentoId", "")
        fechaVencimiento = request.form.get("fechaVencimiento", "").strip()
        archivo = request.files.get("archivo")

        # 1. El tipo de documento debe ser uno del expediente de este empleado
        documento = None
        for opcion in documentos:
            if str(opcion["id"]) == documentoElegido:
                documento = opcion
        if documento is None:
            error = "Elija el tipo de documento que va a subir."

        # 2. Validar el archivo (elegido, extension, vacio y tamano)
        if error == "":
            error, nombreOriginal, contenido = validarArchivo(archivo)

        # 3. Validar la fecha de vencimiento (obligatoria para el DUI)
        if error == "":
            error, fecha = validarVencimiento(fechaVencimiento, documento["requiereVencimiento"])

        # 4. Solo si todo esta bien se guarda en MySQL
        if error == "":
            cursor = conexion.cursor(dictionary=True)
            try:
                version = guardarArchivo(cursor, documento["id"], nombreOriginal, contenido, fecha)
                conexion.commit()
            except mysql.connector.Error as errorMysql:
                # Error que se espera (guia 12): MySQL rechaza el archivo. La persona ve
                # el mensaje en la misma pagina en lugar de la pagina tecnica de Flask.
                version = 0
                error = ("MySQL no pudo guardar el archivo: " + str(errorMysql.msg) +
                         ". Revise que max_allowed_packet en my.ini de XAMPP sea mayor que el archivo.")
            cursor.close()
            if error == "":
                conexion.close()
                flash(documento["documento"] + ": se guardo la version " + str(version) +
                      " (" + nombreOriginal + ").", "exito")
                return redirect("/empleados/" + str(empleadoId))

    conexion.close()
    return render_template("subir.html", empleado=empleado, documentos=documentos, error=error,
                           documentoElegido=documentoElegido, fechaVencimiento=fechaVencimiento,
                           tamanoMaximo=TAMANO_MAXIMO_KB)


def buscarArchivo(archivoId):
    # Busca un archivo con su contenido; responde 404 si no existe.
    # Es la unica consulta (junto con el ZIP) que trae la columna contenido.
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT nombreOriginal, contenido FROM archivos WHERE id = %s", (archivoId,))
    archivo = cursor.fetchone()
    cursor.close()
    conexion.close()
    if archivo is None:
        abort(404)
    return archivo


# DESCARGA: devuelve el archivo con su nombre original
@app.route("/archivos/<int:archivoId>/descargar")
def descargarArchivo(archivoId):
    archivo = buscarArchivo(archivoId)
    return send_file(io.BytesIO(archivo["contenido"]), download_name=archivo["nombreOriginal"],
                     as_attachment=True)


# QUITAR DOCUMENTO: el administrador borra una version subida por error.
# Si era la version mas reciente, la anterior vuelve a ser la actual.
@app.route("/archivos/<int:archivoId>/eliminar", methods=["POST"])
def eliminarArchivo(archivoId):
    soloAdmin()
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT a.version, a.nombreOriginal, d.empleadoId, t.nombre AS documento "
                   "FROM archivos a JOIN documentos d ON d.id = a.documentoId "
                   "JOIN tipos_documento t ON t.id = d.tipoDocumentoId WHERE a.id = %s", (archivoId,))
    archivo = cursor.fetchone()
    if archivo is None:
        cursor.close()
        conexion.close()
        abort(404)
    cursor.execute("DELETE FROM archivos WHERE id = %s", (archivoId,))
    conexion.commit()
    cursor.close()
    conexion.close()
    flash(archivo["documento"] + ": se quito la version " + str(archivo["version"]) +
          " (" + archivo["nombreOriginal"] + ").", "exito")
    return redirect("/empleados/" + str(archivo["empleadoId"]))


# VER: igual que la descarga, pero el navegador lo muestra (PDF o imagen) en vez de bajarlo
@app.route("/archivos/<int:archivoId>/ver")
def verArchivo(archivoId):
    archivo = buscarArchivo(archivoId)
    return send_file(io.BytesIO(archivo["contenido"]), download_name=archivo["nombreOriginal"],
                     as_attachment=False)


# EXPEDIENTE CONSOLIDADO: todos los documentos del empleado en una sola pagina,
# con la version actual de cada uno a la vista (PDF e imagenes)
@app.route("/empleados/<int:empleadoId>/consolidado")
def expedienteConsolidado(empleadoId):
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(SQL_EMPLEADOS + "WHERE e.id = %s", (empleadoId,))
    empleado = cursor.fetchone()
    cursor.close()
    if empleado is None:
        conexion.close()
        abort(404)
    documentos = obtenerDocumentos(conexion, empleadoId)
    conexion.close()

    # Contadores del expediente
    vigentes = 0
    vencidos = 0
    pendientes = 0
    for documento in documentos:
        if documento["estado"] == "vigente":
            vigentes = vigentes + 1
        elif documento["estado"] == "vencido":
            vencidos = vencidos + 1
        else:
            pendientes = pendientes + 1
    estado = evaluarEstado(vigentes, vigentes + vencidos, len(documentos))

    return render_template("consolidado.html", empleado=empleado, documentos=documentos,
                           vigentes=vigentes, vencidos=vencidos, pendientes=pendientes,
                           estado=estado, hoy=date.today())


# ZIP: descarga juntos la version actual de todos los documentos del empleado
@app.route("/empleados/<int:empleadoId>/consolidado/zip")
def descargarConsolidado(empleadoId):
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(SQL_EMPLEADOS + "WHERE e.id = %s", (empleadoId,))
    empleado = cursor.fetchone()
    if empleado is None:
        cursor.close()
        conexion.close()
        abort(404)
    documentos = obtenerDocumentos(conexion, empleadoId)

    # El ZIP se arma en memoria; cada archivo lleva el nombre del documento y su version
    memoria = io.BytesIO()
    cantidad = 0
    with zipfile.ZipFile(memoria, "w") as zipArchivo:
        for documento in documentos:
            actual = documento["actual"]
            if actual is not None:
                cursor.execute("SELECT contenido FROM archivos WHERE id = %s", (actual["id"],))
                fila = cursor.fetchone()
                nombre = documento["documento"] + " - v" + str(actual["version"]) + " - " + actual["nombreOriginal"]
                zipArchivo.writestr(nombre, fila["contenido"])
                cantidad = cantidad + 1
    cursor.close()
    conexion.close()

    if cantidad == 0:
        flash("Este expediente todavia no tiene archivos para descargar.", "error")
        return redirect("/empleados/" + str(empleadoId) + "/consolidado")
    memoria.seek(0)
    return send_file(memoria, download_name="Expediente " + empleado["nombre"] + ".zip", as_attachment=True)


# LISTADO DE ARCHIVOS: todas las versiones subidas, de la mas reciente a la mas antigua
@app.route("/archivos")
def listarArchivos():
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(
        "SELECT a.id, a.documentoId, a.version, a.nombreOriginal, a.tamano, a.fechaVencimiento, "
        "a.fechaSubida, e.id AS empleadoId, e.nombre, t.nombre AS documento, u.nombre AS subidoPor "
        "FROM archivos a "
        "JOIN documentos d ON d.id = a.documentoId "
        "JOIN empleados e ON e.id = d.empleadoId "
        "JOIN tipos_documento t ON t.id = d.tipoDocumentoId "
        "LEFT JOIN usuarios u ON u.id = a.subidoPor "
        "ORDER BY e.nombre, d.id, a.version DESC"
    )
    filas = cursor.fetchall()
    cursor.close()
    conexion.close()

    # Version mas alta de cada documento
    maximas = {}
    for fila in filas:
        if fila["documentoId"] not in maximas or fila["version"] > maximas[fila["documentoId"]]:
            maximas[fila["documentoId"]] = fila["version"]

    # Estado de cada version y contadores
    vigentes = 0
    vencidos = 0
    anteriores = 0
    for fila in filas:
        fila["estado"] = estadoArchivo(fila, maximas[fila["documentoId"]])
        fila["tipo"] = tipoArchivo(fila["nombreOriginal"])
        if fila["estado"] == "vigente":
            vigentes = vigentes + 1
        elif fila["estado"] == "vencido":
            vencidos = vencidos + 1
        else:
            anteriores = anteriores + 1

    # MEJORA (Italo Vidaurre) adaptada a los archivos: filtro por estado del documento
    filtro = request.args.get("estado", "")
    if filtro not in ["vigente", "vencido", "version anterior"]:
        filtro = ""
    mostrados = []
    for fila in filas:
        if filtro == "" or fila["estado"] == filtro:
            mostrados.append(fila)

    return render_template("archivos.html", archivos=mostrados, total=len(filas), vigentes=vigentes,
                           vencidos=vencidos, anteriores=anteriores, filtro=filtro)


# CONSULTA CON JOIN: todos los empleados con cada uno de sus documentos y su estado
@app.route("/documentos")
def listarDocumentos():
    conexion = conectar()
    documentos = obtenerDocumentos(conexion)
    conexion.close()

    vigentes = 0
    vencidos = 0
    pendientes = 0
    for documento in documentos:
        if documento["estado"] == "vigente":
            vigentes = vigentes + 1
        elif documento["estado"] == "vencido":
            vencidos = vencidos + 1
        else:
            pendientes = pendientes + 1

    return render_template("documentos.html", documentos=documentos, vigentes=vigentes,
                           vencidos=vencidos, pendientes=pendientes)


# MEJORA (Majo Guirola): exportar a CSV el listado con JOIN, ahora con los datos del archivo
@app.route("/documentos/csv")
def exportarCsv():
    conexion = conectar()
    documentos = obtenerDocumentos(conexion)
    conexion.close()

    # Se escribe el CSV en memoria: primero los encabezados y luego una fila por documento
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(["Empleado", "Perfil", "Departamento", "Documento", "Estado", "Version actual",
                       "Archivo", "Fecha de vencimiento", "Fecha de subida", "Subido por"])
    for documento in documentos:
        actual = documento["actual"]
        if actual is None:
            archivo = ""
            vence = ""
            subida = ""
            subidoPor = ""
        else:
            archivo = actual["nombreOriginal"]
            vence = actual["fechaVencimiento"] or ""
            subida = actual["fechaSubida"]
            subidoPor = actual["subidoPor"] or "-"
        escritor.writerow([documento["nombre"], documento["perfil"], documento["departamento"],
                           documento["documento"], documento["estado"], documento["version"],
                           archivo, vence, subida, subidoPor])

    # utf-8-sig hace que Excel muestre bien las tildes
    return Response(salida.getvalue().encode("utf-8-sig"), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=expedientes.csv"})


# Ruta JSON de la Fase 1, ahora leyendo el expediente desde MySQL
@app.route("/api/expediente/<int:empleadoId>")
def expedienteJson(empleadoId):
    conexion = conectar()
    expedientes = obtenerExpedientes(conexion)
    conexion.close()
    for expediente in expedientes:
        if expediente["id"] == empleadoId:
            expediente["fechaIngreso"] = str(expediente["fechaIngreso"])
            return jsonify(expediente)
    return jsonify({"error": "empleado no encontrado"}), 404


# ELIMINAR: borra el empleado. Por el ON DELETE CASCADE se borran sus
# documentos y, en cadena, todos sus archivos: no quedan huerfanos.
@app.route("/empleados/eliminar/<int:empleadoId>", methods=["POST"])
def eliminarEmpleado(empleadoId):
    soloAdmin()
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM empleados WHERE id = %s", (empleadoId,))
    conexion.commit()
    cursor.close()
    conexion.close()
    flash("Empleado eliminado junto con su expediente y sus archivos.", "exito")
    return redirect("/empleados")


# RESUMEN: recorre todos los expedientes y cuenta cuantos hay de cada estado
@app.route("/resumen")
def resumen():
    conexion = conectar()
    expedientes = obtenerExpedientes(conexion)
    conexion.close()

    completos = 0
    incompletos = 0
    sinIniciar = 0
    conVencidos = 0

    for expediente in expedientes:
        if expediente["estado"] == "completo":
            completos = completos + 1
        elif expediente["estado"] == "incompleto":
            incompletos = incompletos + 1
        else:
            sinIniciar = sinIniciar + 1
        if expediente["documentosVencidos"] > 0:
            conVencidos = conVencidos + 1

    # MEJORA (Italo Vidaurre): filtro por clasificacion.
    # Los contadores siempre cuentan a todos; la tabla muestra solo la clasificacion elegida.
    filtro = request.args.get("estado", "")
    if filtro not in ["completo", "incompleto", "sin iniciar"]:
        filtro = ""

    mostrados = []
    for expediente in expedientes:
        if filtro == "" or expediente["estado"] == filtro:
            mostrados.append(expediente)

    return render_template("resumen.html", expedientes=mostrados, total=len(expedientes),
                           completos=completos, incompletos=incompletos, sinIniciar=sinIniciar,
                           conVencidos=conVencidos, filtro=filtro)


# DEPARTAMENTOS: lista de departamentos y formulario para agregar uno nuevo.
# Los departamentos agregados aparecen en el menu desplegable de los formularios.
@app.route("/departamentos", methods=["GET", "POST"])
def administrarDepartamentos():
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    error = ""
    nuevo = ""

    if request.method == "POST":
        soloAdmin()
        nuevo = request.form.get("nombre", "").strip()
        # Validaciones: no vacio, solo letras y espacios, largo maximo y sin repetir
        if nuevo == "":
            error = "Escriba el nombre del departamento."
        elif not nuevo.replace(" ", "").isalpha():
            error = "El nombre solo puede tener letras y espacios."
        elif len(nuevo) > 60:
            error = "El nombre puede tener maximo 60 caracteres."
        else:
            cursor.execute("SELECT id FROM departamentos WHERE nombre = %s", (nuevo,))
            if cursor.fetchone() is not None:
                error = "El departamento " + nuevo + " ya existe."

        if error == "":
            cursor.execute("INSERT INTO departamentos (nombre) VALUES (%s)", (nuevo,))
            conexion.commit()
            cursor.close()
            conexion.close()
            flash("Departamento " + nuevo + " agregado. Ya aparece en el menu de los formularios.", "exito")
            return redirect("/departamentos")

    # LEFT JOIN + COUNT: tambien aparecen los departamentos sin empleados (con 0)
    cursor.execute(
        "SELECT dep.id, dep.nombre, COUNT(e.id) AS empleados "
        "FROM departamentos dep LEFT JOIN empleados e ON e.departamentoId = dep.id "
        "GROUP BY dep.id, dep.nombre ORDER BY dep.nombre"
    )
    departamentos = cursor.fetchall()
    cursor.close()
    conexion.close()
    return render_template("departamentos.html", departamentos=departamentos, error=error, nuevo=nuevo)


# MEJORA (Diego Diaz): segundo reporte con contadores y acumuladores por departamento
@app.route("/reporte/departamentos")
def reporteDepartamentos():
    conexion = conectar()
    expedientes = obtenerExpedientes(conexion)
    conexion.close()

    departamentos = {}
    for expediente in expedientes:
        nombre = expediente["departamento"]
        # Si es la primera vez que aparece el departamento, se crean sus contadores en 0
        if nombre not in departamentos:
            departamentos[nombre] = {"departamento": nombre, "empleados": 0, "completos": 0,
                                     "incompletos": 0, "sinIniciar": 0,
                                     "vigentes": 0, "vencidos": 0, "requeridos": 0}
        datos = departamentos[nombre]

        # Contadores
        datos["empleados"] = datos["empleados"] + 1
        if expediente["estado"] == "completo":
            datos["completos"] = datos["completos"] + 1
        elif expediente["estado"] == "incompleto":
            datos["incompletos"] = datos["incompletos"] + 1
        else:
            datos["sinIniciar"] = datos["sinIniciar"] + 1

        # Acumuladores
        datos["vigentes"] = datos["vigentes"] + expediente["documentosVigentes"]
        datos["vencidos"] = datos["vencidos"] + expediente["documentosVencidos"]
        datos["requeridos"] = datos["requeridos"] + expediente["documentosRequeridos"]

    # Porcentaje de avance de cada departamento (solo cuentan los documentos vigentes)
    filas = []
    totalVigentes = 0
    totalRequeridos = 0
    for nombre in sorted(departamentos):
        datos = departamentos[nombre]
        if datos["requeridos"] > 0:
            datos["avance"] = round(datos["vigentes"] * 100 / datos["requeridos"])
        else:
            datos["avance"] = 0
        totalVigentes = totalVigentes + datos["vigentes"]
        totalRequeridos = totalRequeridos + datos["requeridos"]
        filas.append(datos)

    avanceGeneral = 0
    if totalRequeridos > 0:
        avanceGeneral = round(totalVigentes * 100 / totalRequeridos)

    return render_template("reporte_departamentos.html", filas=filas,
                           totalVigentes=totalVigentes, totalRequeridos=totalRequeridos,
                           avanceGeneral=avanceGeneral)


def diasRestantes(alerta):
    # Se usa para ordenar las alertas por los dias que les faltan
    return alerta["dias"]


# MEJORA EXTRA: alertas de vencimiento. Revisa la version actual de cada
# documento que tiene fecha de vencimiento y avisa cuales ya vencieron y
# cuales vencen en los proximos 30 dias.
@app.route("/vencimientos")
def alertasVencimiento():
    conexion = conectar()
    documentos = obtenerDocumentos(conexion)
    conexion.close()

    alertas = []
    vencidos = 0
    porVencer = 0
    alDia = 0
    for documento in documentos:
        actual = documento["actual"]
        if actual is not None and actual["fechaVencimiento"] is not None:
            dias = (actual["fechaVencimiento"] - date.today()).days
            if dias < 0:
                alerta = "vencido"
                vencidos = vencidos + 1
            elif dias <= DIAS_AVISO:
                alerta = "por vencer"
                porVencer = porVencer + 1
            else:
                alerta = "al dia"
                alDia = alDia + 1
            alertas.append({"empleadoId": documento["empleadoId"], "nombre": documento["nombre"],
                            "documentoId": documento["id"], "documento": documento["documento"],
                            "version": actual["version"], "fechaVencimiento": actual["fechaVencimiento"],
                            "dias": dias, "alerta": alerta})

    # Ordenar: primero los que vencen antes (menos dias restantes)
    alertas.sort(key=diasRestantes)

    return render_template("vencimientos.html", alertas=alertas, vencidos=vencidos,
                           porVencer=porVencer, alDia=alDia, diasAviso=DIAS_AVISO)


# USUARIOS: el administrador ve las cuentas, crea nuevas y elimina las que ya no sirven
@app.route("/usuarios", methods=["GET", "POST"])
def administrarUsuarios():
    soloAdmin()
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    error = ""
    datos = {"usuario": "", "nombre": "", "rol": "visualizador"}

    if request.method == "POST":
        datos["usuario"] = request.form.get("usuario", "").strip().lower()
        datos["nombre"] = request.form.get("nombre", "").strip()
        contrasena = request.form.get("contrasena", "")
        datos["rol"] = request.form.get("rol", "")

        # Validaciones
        if datos["usuario"] == "" or datos["nombre"] == "" or contrasena == "":
            error = "Escriba el usuario, el nombre y la contrasena."
        elif not datos["usuario"].isalnum():
            error = "El usuario solo puede tener letras y numeros, sin espacios."
        elif len(validarClave(contrasena, contrasena)) > 0:
            # Misma regla que /clave: 8 caracteres o mas, con letras y numeros
            error = " ".join(validarClave(contrasena, contrasena))
        elif datos["rol"] not in ROLES:
            error = "Elija un rol valido."
        else:
            cursor.execute("SELECT id FROM usuarios WHERE usuario = %s", (datos["usuario"],))
            if cursor.fetchone() is not None:
                error = "El usuario " + datos["usuario"] + " ya existe."

        if error == "":
            # La contrasena se guarda cifrada, nunca como texto
            cursor.execute("INSERT INTO usuarios (usuario, contrasena, nombre, rol) VALUES (%s, %s, %s, %s)",
                           (datos["usuario"], generate_password_hash(contrasena), datos["nombre"], datos["rol"]))
            conexion.commit()
            cursor.close()
            conexion.close()
            flash("Cuenta " + datos["usuario"] + " creada.", "exito")
            return redirect("/usuarios")

    cursor.execute("SELECT id, usuario, nombre, rol FROM usuarios ORDER BY rol, usuario")
    usuarios = cursor.fetchall()
    cursor.close()
    conexion.close()
    return render_template("usuarios.html", usuarios=usuarios, datos=datos, error=error)


@app.route("/usuarios/eliminar/<int:usuarioId>", methods=["POST"])
def eliminarUsuario(usuarioId):
    soloAdmin()
    # No se permite borrar la cuenta con la que se esta trabajando
    if usuarioId == session.get("usuarioId"):
        flash("No puede eliminar su propia cuenta.", "error")
        return redirect("/usuarios")
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id = %s", (usuarioId,))
    conexion.commit()
    cursor.close()
    conexion.close()
    flash("Cuenta eliminada.", "exito")
    return redirect("/usuarios")


# Pagina para cuando alguien entra a algo que su rol no permite
@app.errorhandler(403)
def prohibido(error):
    return render_template("403.html"), 403


# Pagina para cuando un empleado, un archivo o una direccion no existe
@app.errorhandler(404)
def noEncontrado(error):
    return render_template("404.html"), 404


# Errores de toda la app (guia 12): si MySQL esta apagado o rechaza algo en
# cualquier pagina, la persona ve un mensaje claro en lugar de la pagina tecnica
@app.errorhandler(mysql.connector.Error)
def errorDeBase(error):
    return render_template("error.html", codigo=500, titulo="No se pudo hablar con la base de datos",
                           mensaje="Revise que MySQL este encendido en XAMPP. Detalle: " + str(error.msg)), 500


@app.errorhandler(500)
def errorInterno(error):
    return render_template("error.html", codigo=500, titulo="Error del sistema",
                           mensaje="Algo fallo al procesar la pagina. Intente de nuevo."), 500


# El servidor se inicia al final, despues de definir TODAS las rutas
if __name__ == "__main__":
    app.run(debug=True)
