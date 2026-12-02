# Comprueba que Python habla con MySQL usando bd.py (guia 13).
# En tu PC o en el servidor:   python prueba_bd.py
from bd import consultar, consultar_uno

departamentos = consultar("SELECT id, nombre FROM departamentos ORDER BY id LIMIT 3")
print(departamentos)

total = consultar_uno("SELECT COUNT(*) AS cantidad FROM empleados")
print(total["cantidad"], "empleados")

empleado = consultar_uno("SELECT nombre, fechaIngreso FROM empleados ORDER BY id LIMIT 1")
print(empleado)
print(empleado["nombre"], "entro el", empleado["fechaIngreso"])

cuentas = consultar("SELECT usuario, rol FROM usuarios ORDER BY id")
print(len(cuentas), "cuentas:", ", ".join(cuenta["usuario"] for cuenta in cuentas))
