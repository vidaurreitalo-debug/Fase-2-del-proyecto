# =====================================================================
# Reglas del negocio del sistema de expedientes (guia 12).
# Este archivo NO usa Flask ni MySQL: solo recibe datos y responde.
# Por eso se puede probar solo con pruebas.py, sin abrir el navegador.
# =====================================================================
from datetime import date, datetime

# ---------------------------------------------------------------------
# Archivos que se pueden subir
# ---------------------------------------------------------------------
EXTENSIONES_PERMITIDAS = (".pdf", ".doc", ".docx", ".jpg", ".jpeg", ".png")
# El MySQL de XAMPP trae max_allowed_packet = 1M. Con 500 KB el archivo
# siempre cabe en la sentencia INSERT sin cortar la conexion.
TAMANO_MAXIMO_KB = 500
TAMANO_MAXIMO = TAMANO_MAXIMO_KB * 1024


def validarNombreTamano(nombre, tamano):
    # Revisa el nombre y el tamano (en bytes) de un archivo.
    # Devuelve el mensaje de error, o "" si el archivo se acepta.
    if nombre == "":
        return "Elija un archivo para subir."
    if len(nombre) > 255:
        return "El nombre del archivo es demasiado largo (maximo 255 caracteres)."
    # La extension se compara en minusculas: .PDF y .pdf son validas
    if not nombre.lower().endswith(EXTENSIONES_PERMITIDAS):
        return ("Tipo de archivo no permitido. Solo se aceptan PDF, Word o imagen "
                "(.pdf, .doc, .docx, .jpg, .jpeg, .png).")
    if tamano == 0:
        return "El archivo esta vacio (0 bytes)."
    if tamano > TAMANO_MAXIMO:
        return ("El archivo pesa " + str(round(tamano / 1024, 1)) + " KB y el maximo permitido es "
                + str(TAMANO_MAXIMO_KB) + " KB.")
    return ""


def validarVencimiento(texto, requiereVencimiento):
    # Devuelve (error, fecha). La fecha es None si el documento no la necesita.
    if texto == "":
        if requiereVencimiento:
            return "La fecha de vencimiento es obligatoria para este documento.", None
        return "", None
    try:
        fecha = datetime.strptime(texto, "%Y-%m-%d").date()
    except ValueError:
        return "La fecha de vencimiento no es valida (formato AAAA-MM-DD).", None
    if fecha.year < 2000 or fecha.year > 2100:
        return "La fecha de vencimiento esta fuera de rango.", None
    return "", fecha


# ---------------------------------------------------------------------
# Estados de los archivos y de los expedientes
# ---------------------------------------------------------------------
def estadoArchivo(archivo, versionMaxima, hoy=None):
    # Regla del reto: cada version es vigente, vencida o version anterior
    if hoy is None:
        hoy = date.today()
    if archivo["version"] < versionMaxima:
        return "version anterior"
    elif archivo["fechaVencimiento"] is not None and archivo["fechaVencimiento"] < hoy:
        return "vencido"
    else:
        return "vigente"


def evaluarEstado(vigentes, subidos, requeridos):
    # Clasificacion del expediente con los archivos realmente subidos
    if subidos == 0:
        return "sin iniciar"
    elif vigentes < requeridos:
        return "incompleto"
    elif vigentes == requeridos:
        return "completo"
    else:
        return "error: documentos exceden el checklist"


# ---------------------------------------------------------------------
# Permisos por rol (guia 12)
#   administrador = Recursos Humanos: puede todo.
#   visualizador  = Direccion, jefaturas o auditoria: solo consulta y descarga.
# ---------------------------------------------------------------------
# Paginas que solo abre el administrador (aunque sea solo para ver el formulario)
SOLO_ADMIN = ("/empleados/nuevo", "/empleados/editar/", "/empleados/eliminar/", "/usuarios")
# Paginas que cualquier rol puede enviar con POST (su propia contrasena)
POST_LIBRE = ("/clave",)


def permitido(rol, ruta, metodo="GET"):
    """Regla del negocio: el administrador puede todo; el visualizador
    solo consulta. Recibe el rol, la direccion y el metodo (GET o POST)."""
    if rol == "administrador":
        return True
    if rol == "visualizador":
        # Un POST cambia algo en la base de datos: no se permite (salvo su contrasena)
        if metodo == "POST" and ruta not in POST_LIBRE:
            return False
        # Paginas de formularios que solo usa el administrador
        if ruta.startswith(SOLO_ADMIN):
            return False
        # Formulario para subir archivos: /empleados/<id>/subir
        if ruta.endswith("/subir"):
            return False
        return True
    # Un rol que no existe no puede entrar a nada
    return False


# ---------------------------------------------------------------------
# Contrasenas (practica independiente de la guia 12)
# ---------------------------------------------------------------------
def validarClave(nueva, confirmacion):
    # Devuelve la lista de errores de una contrasena nueva (vacia si esta bien)
    errores = []
    if len(nueva) < 8:
        errores.append("La contrasena nueva debe tener al menos 8 caracteres.")
    tieneLetra = False
    tieneNumero = False
    for caracter in nueva:
        if caracter.isalpha():
            tieneLetra = True
        elif caracter.isdigit():
            tieneNumero = True
    if not tieneLetra or not tieneNumero:
        errores.append("La contrasena nueva debe tener letras y numeros.")
    if nueva != confirmacion:
        errores.append("La contrasena nueva y su confirmacion no coinciden.")
    return errores
