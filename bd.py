# =====================================================================
# bd.py: conexion al servidor MySQL de XAMPP.
# Todo el sistema se conecta desde aqui. Si cambian los datos del
# servidor (otra contrasena, otro puerto), solo se cambia este archivo.
# =====================================================================
import mysql.connector

# Datos del servidor MySQL de XAMPP: usuario root y contrasena vacia
SERVIDOR = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "hospital",
}


def conectar():
    # Abre una conexion nueva con la base de datos hospital
    return mysql.connector.connect(**SERVIDOR)


def consultar(sql, parametros=()):
    # SELECT que devuelve varias filas (lista de diccionarios)
    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)
    cursor.execute(sql, parametros)
    filas = cursor.fetchall()
    cursor.close()
    conexion.close()
    return filas


def consultar_uno(sql, parametros=()):
    # SELECT que devuelve una sola fila (o None si no hay)
    filas = consultar(sql, parametros)
    if len(filas) == 0:
        return None
    return filas[0]


def ejecutar(sql, parametros=()):
    # INSERT, UPDATE o DELETE: guarda el cambio y devuelve el id nuevo (si hay)
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute(sql, parametros)
    conexion.commit()
    nuevoId = cursor.lastrowid
    cursor.close()
    conexion.close()
    return nuevoId


# Prueba rapida de la conexion:   python bd.py
if __name__ == "__main__":
    try:
        fila = consultar_uno("SELECT DATABASE() AS base, VERSION() AS version")
        total = consultar_uno("SELECT COUNT(*) AS empleados FROM empleados")
        print("Conectado al servidor MySQL", fila["version"])
        print("Base de datos:", fila["base"], "| empleados:", total["empleados"])
    except mysql.connector.Error as error:
        print("No se pudo conectar:", error.msg)
        print("Revise que MySQL este encendido en XAMPP y que se importo crear_bd.sql.")
