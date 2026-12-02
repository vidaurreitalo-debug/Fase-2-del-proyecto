-- =====================================================================
-- Semana 12: bitacora de quien sube cada documento.
-- Ejecutalo UNA vez en phpMyAdmin (base hospital, pestana SQL) sobre la
-- base de la Tarea 3: conserva tus empleados, documentos y archivos.
-- Si sale "#1060 - Duplicate column name 'subidoPor'", ya lo habias
-- ejecutado: no hace falta hacer nada mas.
-- =====================================================================
USE hospital;

-- subidoPor: id de la cuenta que subio el archivo. Es NULL en los archivos
-- subidos antes de hoy. ON DELETE SET NULL: si se elimina la cuenta, el
-- archivo se conserva y su bitacora queda en blanco.
ALTER TABLE archivos ADD COLUMN subidoPor INT NULL;
ALTER TABLE archivos ADD FOREIGN KEY (subidoPor) REFERENCES usuarios(id) ON DELETE SET NULL;
