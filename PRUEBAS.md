# Plan de pruebas (para el PDF)

Importar `crear_bd.sql` antes de empezar. Archivos en `documentos_prueba/`. En cada captura debe verse la URL completa.

| No. | Qué se prueba | Datos de entrada | Resultado esperado |
|---|---|---|---|
| 1 | Subida válida de un PDF | Ana Lopez → DUI, `DUI_prueba_v1.pdf`, vence 01/01/2025 | Mensaje verde "se guardo la version 1"; DUI v1 en el expediente |
| 2 | Subida válida de un Word | Ana Lopez → Titulo academico, `titulo_academico_prueba.docx` | Se guarda la versión 1, estado vigente |
| 3 | Tipo de archivo no permitido | `imagen_no_permitida.txt` | Error "Tipo de archivo no permitido"; no se guarda nada |
| 4 | Archivo demasiado grande | `archivo_grande_prueba.pdf` (692 KB) | Error "pesa 692.0 KB y el maximo permitido es 500 KB" |
| 5 | Segunda subida crea la versión 2 | Ana Lopez → DUI, `DUI_prueba_v2.PDF`, vence 01/05/2030 | Aparecen v2 (vigente) y v1 (versión anterior) |
| 6 | Descarga del mismo archivo | Botón Descargar de la v2 (`/archivos/<id>/descargar`) | Se descarga `DUI_prueba_v2.PDF` y abre igual al original |
| 7 | Estados según la regla del reto | Luis Martinez → DUI, `DUI_prueba_v1.pdf`, vence 15/01/2026 | Luis: DUI **vencido**; Ana: v2 **vigente**, v1 **versión anterior** |
| 8 | Eliminar el empleado borra sus archivos | Eliminar a Ana Lopez | Desaparece; en phpMyAdmin `archivos` ya no tiene sus filas |
| 9 | Validación del DUI sin vencimiento | DUI con archivo válido y fecha vacía | Error "La fecha de vencimiento es obligatoria" |
| 10 | Archivo vacío / sin archivo | `archivo_vacio_prueba.pdf`, luego sin elegir archivo | Error "El archivo esta vacio" / "Elija un archivo para subir" |
| 11 | Descarga de un id que no existe | `/archivos/9999/descargar` | Página 404 |
| 12 | Resumen con archivos | `/resumen` después de las pruebas | Ana completo (5 vigentes); Luis incompleto con 1 vencido |
| 13 | Mejora Carlos: búsqueda | `/empleados?buscar=titulo_academico` | Aparece el empleado que subió ese archivo |
| 14 | Mejora Italo: filtro | `/archivos?estado=version anterior` y `/resumen?estado=completo` | Solo se ven los de ese estado |
| 15 | Mejora Majo: CSV | `/documentos/csv` | El CSV trae versión, archivo y vencimiento |
| 16 | Mejora Diego: reporte | `/reporte/departamentos` | Vigentes, vencidos y avance por departamento |
| 17 | Mejora extra: vencimientos | Subir un DUI que venza en menos de 30 días y abrir `/vencimientos` | Aparece como "por vencer" con los días restantes |
| 18 | Agregar departamento | En `/departamentos` escribir `Cardiologia`; luego `Radiologia` | Cardiologia aparece en la lista y en el menú de Registrar; Radiologia da error "ya existe" |
| 19 | Login correcto e incorrecto | `admin` / `admin123`; luego `admin` / `mala` | Entra al listado; con la contraseña mala sale "Usuario o contrasena incorrectos" |
| 20 | Visualizador solo lectura | Entrar como `direccion` y abrir el expediente de Ana | Se ven los documentos, Ver y Descargar, pero no Subir, Editar, Quitar ni Eliminar |
| 21 | Visualizador bloqueado | Como `direccion`, escribir `http://127.0.0.1:5000/empleados/nuevo` | Página 403 |
| 22 | Subida de imagen | Como `admin`, DUI + `DUI_foto_prueba.jpg`, vence 01/01/2030 | Se guarda la versión y se ve con el botón Ver |
| 23 | Quitar documento | Como `admin`, Quitar la versión 2 del DUI | Desaparece y la versión 1 vuelve a ser la actual |
| 24 | Expediente consolidado | Abrir Expediente consolidado de Ana | Todos los documentos con vista previa; el ZIP trae la versión actual de cada uno |
| 25 | Crear cuenta | Como `admin`, en Usuarios crear `jefatura` / `jefe123`, visualizador | La cuenta aparece y puede entrar en solo lectura |
| 26 | Bitácora | Como `admin`, subir un documento y abrir el expediente | La columna **Subido por** dice *Recursos Humanos* |
| 27 | Mi contraseña con errores | En `/clave`: actual `mala`, nueva `abc`, confirmación `abd` | 4 errores: actual incorrecta, menos de 8 caracteres, sin números, no coinciden |
| 28 | Mi contraseña correcta | Como `direccion`: actual `direccion123`, nueva `Nueva2027x` dos veces | "Contrasena actualizada"; con la vieja ya no entra y con la nueva sí |
| 29 | Dirección que no existe | `/empleados/99/esto-no-existe` | Página 404 con el menú |
| 30 | MySQL apagado | Detener MySQL en XAMPP y abrir `/empleados` | Página "No se pudo hablar con la base de datos"; al encenderlo vuelve a funcionar |
| 31 | Visualizador no puede enviar cambios | Como `direccion`, intentar agregar un departamento | Página 403 "Sin permiso" |
| 32 | Pruebas de caja negra | `python pruebas.py` | `41 de 41 pruebas correctas` |

Captura extra: phpMyAdmin con la tabla `archivos` mostrando varias versiones del mismo `documentoId`.
