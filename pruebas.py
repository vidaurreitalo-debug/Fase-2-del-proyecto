# Pruebas de caja negra de las reglas del negocio (guia 12): casos validos,
# invalidos y de limite. No necesitan MySQL ni Flask:   python pruebas.py
from datetime import date

from reglas import (TAMANO_MAXIMO, validarNombreTamano, validarVencimiento, estadoArchivo,
                    evaluarEstado, permitido, validarClave)

total = 0
fallas = 0


def probar(descripcion, obtenido, esperado):
    global total, fallas
    total += 1
    if obtenido == esperado:
        print("OK    ", descripcion)
    else:
        fallas += 1
        print("FALLA ", descripcion, "| esperado:", esperado, "| obtenido:", obtenido)


hoy = date(2026, 12, 2)

# validarNombreTamano (devuelve "" si el archivo se acepta)
probar("PDF normal", validarNombreTamano("dui.pdf", 1500), "")
probar("Word con extension en mayusculas", validarNombreTamano("TITULO.DOCX", 1500), "")
probar("Foto JPG", validarNombreTamano("dui.jpg", 1500), "")
probar("Texto no permitido", validarNombreTamano("notas.txt", 1500) != "", True)
probar("Nombre disfrazado", validarNombreTamano("dui.pdf.exe", 1500) != "", True)
probar("Sin archivo", validarNombreTamano("", 0), "Elija un archivo para subir.")
probar("Archivo vacio", validarNombreTamano("dui.pdf", 0), "El archivo esta vacio (0 bytes).")
probar("Limite: exactamente 500 KB", validarNombreTamano("dui.pdf", TAMANO_MAXIMO), "")
probar("Limite: 500 KB y un byte", validarNombreTamano("dui.pdf", TAMANO_MAXIMO + 1) != "", True)

# validarVencimiento (devuelve error y fecha)
probar("DUI sin fecha", validarVencimiento("", True)[0],
       "La fecha de vencimiento es obligatoria para este documento.")
probar("Titulo sin fecha (no vence)", validarVencimiento("", False), ("", None))
probar("Fecha valida", validarVencimiento("2030-05-01", True), ("", date(2030, 5, 1)))
probar("Fecha con formato malo", validarVencimiento("01/05/2030", True)[0] != "", True)
probar("Fecha fuera de rango", validarVencimiento("1999-12-31", True)[0] != "", True)

# estadoArchivo
probar("Ultima version sin vencer", estadoArchivo({"version": 2, "fechaVencimiento": date(2030, 1, 1)}, 2, hoy),
       "vigente")
probar("Ultima version vencida", estadoArchivo({"version": 2, "fechaVencimiento": date(2026, 1, 1)}, 2, hoy),
       "vencido")
probar("Limite: vence hoy sigue vigente", estadoArchivo({"version": 1, "fechaVencimiento": hoy}, 1, hoy),
       "vigente")
probar("Version anterior", estadoArchivo({"version": 1, "fechaVencimiento": None}, 2, hoy),
       "version anterior")

# evaluarEstado (vigentes, subidos, requeridos)
probar("Expediente sin iniciar", evaluarEstado(0, 0, 5), "sin iniciar")
probar("Expediente incompleto", evaluarEstado(3, 3, 5), "incompleto")
probar("Vencido no cuenta como vigente", evaluarEstado(4, 5, 5), "incompleto")
probar("Expediente completo", evaluarEstado(5, 5, 5), "completo")

# permitido (guia 12)
probar("visualizador ve la lista de empleados", permitido("visualizador", "/empleados"), True)
probar("visualizador ve un expediente", permitido("visualizador", "/empleados/2"), True)
probar("visualizador descarga un archivo", permitido("visualizador", "/archivos/3/descargar"), True)
probar("visualizador no registra empleados", permitido("visualizador", "/empleados/nuevo"), False)
probar("visualizador no edita empleados", permitido("visualizador", "/empleados/editar/2"), False)
probar("visualizador no abre el formulario de subir", permitido("visualizador", "/empleados/2/subir"), False)
probar("visualizador no quita archivos (POST)", permitido("visualizador", "/archivos/3/eliminar", "POST"), False)
probar("visualizador no agrega departamentos (POST)", permitido("visualizador", "/departamentos", "POST"), False)
probar("visualizador ve departamentos (GET)", permitido("visualizador", "/departamentos"), True)
probar("visualizador no entra a usuarios", permitido("visualizador", "/usuarios"), False)
probar("visualizador cambia su contrasena (POST)", permitido("visualizador", "/clave", "POST"), True)
probar("administrador entra a todo", permitido("administrador", "/usuarios/eliminar/3", "POST"), True)
probar("Rol desconocido", permitido("visita", "/empleados"), False)
probar("Sin rol", permitido(None, "/empleados"), False)

# validarClave (practica independiente)
probar("Clave abc / abd: 3 errores", len(validarClave("abc", "abd")), 3)
probar("Clave valida", validarClave("Nueva2027x", "Nueva2027x"), [])
probar("Solo letras", validarClave("solamenteletras", "solamenteletras"),
       ["La contrasena nueva debe tener letras y numeros."])
probar("Limite: 7 caracteres", len(validarClave("abc1234", "abc1234")), 1)
probar("Limite: 8 caracteres", validarClave("abc12345", "abc12345"), [])

print()
print(total - fallas, "de", total, "pruebas correctas")
