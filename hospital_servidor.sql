-- =====================================================================
-- Expedientes Digitales - Hospital de Diagnostico (Tarea 3)
-- Crea la base de datos, sus 7 tablas relacionadas y carga datos de ejemplo.
-- Version para el SERVIDOR (guia 13). Se importa desde la consola:
--   mysql -h mysql-CUENTA.alwaysdata.net -u CUENTA -p CUENTA_hospital < hospital_servidor.sql
-- =====================================================================

-- En el servidor la base ya existe (la creaste en el panel de alwaysdata),
-- por eso este archivo NO tiene CREATE DATABASE ni USE.

-- 1. Borrar las tablas si ya existian (primero las hijas, despues las padres)
DROP TABLE IF EXISTS archivos;
DROP TABLE IF EXISTS usuarios;
DROP TABLE IF EXISTS documentos;
DROP TABLE IF EXISTS empleados;
DROP TABLE IF EXISTS departamentos;
DROP TABLE IF EXISTS checklist;
DROP TABLE IF EXISTS tipos_documento;

-- 2. tipos_documento: catalogo UNICO de documentos.
--    Cada documento existe una sola vez (el DUI tiene un solo id para
--    administrativos y medicos). requiereVencimiento = 1 obliga a
--    escribir la fecha de vencimiento al subir el archivo.
CREATE TABLE tipos_documento (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(60) NOT NULL UNIQUE,
    requiereVencimiento TINYINT(1) NOT NULL DEFAULT 0
) ENGINE=InnoDB;

-- 3. checklist: que documentos exige cada perfil.
--    Solo guarda el perfil y el id del tipo de documento.
CREATE TABLE checklist (
    id INT AUTO_INCREMENT PRIMARY KEY,
    perfil VARCHAR(20) NOT NULL,
    tipoDocumentoId INT NOT NULL,
    UNIQUE (perfil, tipoDocumentoId),
    FOREIGN KEY (tipoDocumentoId) REFERENCES tipos_documento(id)
) ENGINE=InnoDB;

-- 4. departamentos: lista de departamentos del hospital.
--    Desde el sistema se pueden agregar mas (pagina /departamentos).
CREATE TABLE departamentos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(60) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 5. empleados: tabla principal. Cada empleado pertenece a un departamento.
CREATE TABLE empleados (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL,
    perfil VARCHAR(20) NOT NULL,
    departamentoId INT NOT NULL,
    fechaIngreso DATE NOT NULL,
    FOREIGN KEY (departamentoId) REFERENCES departamentos(id)
) ENGINE=InnoDB;

-- 6. documentos: el expediente de cada empleado (un registro por cada
--    documento de su checklist). Su estado ya no se escribe a mano:
--    se calcula con los archivos realmente subidos.
--    ON DELETE CASCADE: al eliminar un empleado se borran sus documentos.
CREATE TABLE documentos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    empleadoId INT NOT NULL,
    tipoDocumentoId INT NOT NULL,
    UNIQUE (empleadoId, tipoDocumentoId),
    FOREIGN KEY (empleadoId) REFERENCES empleados(id) ON DELETE CASCADE,
    FOREIGN KEY (tipoDocumentoId) REFERENCES tipos_documento(id)
) ENGINE=InnoDB;

-- 6b. usuarios: cuentas para entrar al sistema (login).
--     rol 'administrador' = Recursos Humanos: ve todo, registra, modifica,
--                            sube y quita documentos, y crea las cuentas.
--     rol 'visualizador'  = Direccion, jefaturas o auditoria: solo mira y
--                            descarga; no puede cambiar nada.
--     La contrasena NO se guarda en texto: se guarda cifrada (hash).
--     Se crea antes de archivos porque archivos.subidoPor apunta a
--     usuarios.id (bitacora de quien subio cada version, guia 12).
CREATE TABLE usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario VARCHAR(40) NOT NULL UNIQUE,
    contrasena VARCHAR(255) NOT NULL,
    nombre VARCHAR(80) NOT NULL,
    rol VARCHAR(20) NOT NULL
) ENGINE=InnoDB;

-- 7. archivos: cada version subida de un documento (PDF o Word).
--    Subir de nuevo NO reemplaza: se inserta una fila con version + 1.
--    ON DELETE CASCADE: al borrar el documento (o el empleado) se borran
--    sus archivos, asi no quedan archivos huerfanos.
CREATE TABLE archivos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    documentoId INT NOT NULL,
    version INT NOT NULL,
    nombreOriginal VARCHAR(255) NOT NULL,
    tamano INT NOT NULL,
    contenido LONGBLOB NOT NULL,
    fechaVencimiento DATE NULL,
    fechaSubida DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    subidoPor INT NULL,
    UNIQUE (documentoId, version),
    FOREIGN KEY (documentoId) REFERENCES documentos(id) ON DELETE CASCADE,
    FOREIGN KEY (subidoPor) REFERENCES usuarios(id) ON DELETE SET NULL
) ENGINE=InnoDB;
-- subidoPor (guia 12): cuenta que subio la version. ON DELETE SET NULL:
-- si se elimina la cuenta, el archivo se conserva con la bitacora en blanco.

-- 8. Catalogo de documentos (ids 1 a 8)
INSERT INTO tipos_documento (nombre, requiereVencimiento) VALUES
('DUI', 1),
('Titulo academico', 0),
('Titulo de medico', 0),
('Carnet de la Junta de Vigilancia', 0),
('Constancia de especialidad', 0),
('Antecedentes penales', 0),
('Solvencia de la PNC', 0),
('Certificado de salud', 0);

-- 9. Checklist: 5 documentos para administrativo y 7 para medico.
--    Los documentos comunes (DUI, antecedentes, solvencia y certificado)
--    usan el MISMO id en los dos perfiles.
INSERT INTO checklist (perfil, tipoDocumentoId) VALUES
('administrativo', 1),
('administrativo', 2),
('administrativo', 6),
('administrativo', 7),
('administrativo', 8),
('medico', 1),
('medico', 3),
('medico', 4),
('medico', 5),
('medico', 6),
('medico', 7),
('medico', 8);

-- 10. Lista basica de departamentos (ids 1 a 10)
INSERT INTO departamentos (nombre) VALUES
('Recursos Humanos'),
('Radiologia'),
('Facturacion'),
('Laboratorio clinico'),
('Ultrasonografia'),
('Admision'),
('Emergencia'),
('Enfermeria'),
('Farmacia'),
('Pediatria');

-- 11. Empleados de ejemplo (ids 1 a 6); el ultimo numero es su departamentoId
INSERT INTO empleados (nombre, perfil, departamentoId, fechaIngreso) VALUES
('Ana Lopez', 'administrativo', 1, '2024-02-12'),
('Luis Martinez', 'medico', 2, '2023-08-01'),
('Sofia Hernandez', 'administrativo', 3, '2025-01-20'),
('Carlos Ramirez', 'medico', 4, '2026-10-01'),
('Marta Rivas', 'medico', 5, '2022-05-16'),
('Pedro Alvarado', 'administrativo', 6, '2026-09-28');

-- 12. Expediente de cada empleado: un documento por cada fila del checklist
--     de su perfil (5 para administrativos y 7 para medicos = 36 documentos).
INSERT INTO documentos (empleadoId, tipoDocumentoId)
SELECT e.id, c.tipoDocumentoId
FROM empleados e JOIN checklist c ON c.perfil = e.perfil
ORDER BY e.id, c.id;

-- La tabla archivos empieza vacia: los archivos se suben desde el navegador.
-- (No se guardan archivos reales en este script.)

-- 13. Usuarios de ejemplo (las contrasenas estan cifradas con werkzeug):
--     admin     / admin123     -> administrador (Recursos Humanos)
--     direccion / direccion123 -> visualizador (Direccion Medica)
--     auditoria / auditoria123 -> visualizador (Auditoria Interna)
INSERT INTO usuarios (usuario, contrasena, nombre, rol) VALUES
('admin', 'pbkdf2:sha256:1000000$M4YW3RC19KttWlFp$6e78aa4e5664591ee261bc6bca7215fa0c9f6a2135c2cb8c2dce2a139ab60de4', 'Recursos Humanos', 'administrador'),
('direccion', 'pbkdf2:sha256:1000000$G9uvH3iB2XQMrmow$3b76613091f8baf07cb0ac218f22fb1acdc0faead178eb2fac3fa90826ceaf65', 'Direccion Medica', 'visualizador'),
('auditoria', 'pbkdf2:sha256:1000000$gkQcRokrBC2ahfVR$f79684c898df063817bf3dffa589fca0370110c9902b9133793c9ac3ad1649dc', 'Auditoria Interna', 'visualizador');
