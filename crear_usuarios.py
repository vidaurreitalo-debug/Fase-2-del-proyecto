# Asigna una contrasena cifrada a cada usuario de prueba (guia 12).
# Ejecutalo una sola vez, con MySQL encendido:   python crear_usuarios.py
# Una contrasena cifrada no se puede escribir a mano en SQL: la genera Python.
from werkzeug.security import generate_password_hash

from bd import ejecutar

claves = {
    "admin": "admin123",
    "direccion": "direccion123",
    "auditoria": "auditoria123",
}

for usuario, clave in claves.items():
    cifrada = generate_password_hash(clave)
    ejecutar("UPDATE usuarios SET contrasena = %s WHERE usuario = %s", (cifrada, usuario))
    print("Contrasena asignada a", usuario, "->", cifrada[:30] + "...")
