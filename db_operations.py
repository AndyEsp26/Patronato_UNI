import mysql.connector
from mysql.connector import Error
import pandas as pd
import json
from datetime import datetime, timedelta

def obtener_conexion():
    try:
        conexion = mysql.connector.connect(
            host="mysql-39cac5ae-proyectouni.e.aivencloud.com",
            port=19961,
            user="avnadmin",
            password="AVNS_HYexjZ5LFcjtpPi3uz5",
            database="defaultdb"
        )
        return conexion
    except Error as e:
        print(f"❌ Error al conectar a MySQL: {e}")
        return None

def preparar_base_de_datos():
    try:
        # 1. Conectamos directamente a la base de datos de Aiven
        conexion = mysql.connector.connect(
            host="mysql-39cac5ae-proyectouni.e.aivencloud.com",
            port=19961,
            user="avnadmin",
            password="AVNS_HYexjZ5LFcjtpPi3uz5",
            database="defaultdb"
        )
        cursor = conexion.cursor()

        # ========================================================
        # 1. TABLAS ORIGINALES (MANTENIMIENTO) - INTACTAS
        # ========================================================
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reportes_dinamicos (
                id_registro INT AUTO_INCREMENT PRIMARY KEY,
                modulo VARCHAR(50) NOT NULL,
                archivo_nombre VARCHAR(255),
                hoja_procesada VARCHAR(100),
                datos_excel JSON,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS facultades (
                id_facultad INT AUTO_INCREMENT PRIMARY KEY,
                nombre_facultad VARCHAR(150) UNIQUE NOT NULL
            );
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS carreras (
                id_carrera INT AUTO_INCREMENT PRIMARY KEY,
                nombre_carrera VARCHAR(150) UNIQUE NOT NULL,
                id_facultad INT,
                FOREIGN KEY (id_facultad) REFERENCES facultades(id_facultad) ON DELETE SET NULL
            );
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alumnos_er (
                id_alumno INT AUTO_INCREMENT PRIMARY KEY,
                dni VARCHAR(20) UNIQUE NOT NULL,
                nombres VARCHAR(150),
                apellidos VARCHAR(150),
                celular VARCHAR(50),
                codigo_uni VARCHAR(50),
                correo VARCHAR(150),
                grado VARCHAR(50),
                sugerencias TEXT,
                id_carrera INT,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (id_carrera) REFERENCES carreras(id_carrera) ON DELETE SET NULL
            );
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mentores_er (
                id_mentor INT AUTO_INCREMENT PRIMARY KEY,
                nombres VARCHAR(150),
                apellidos VARCHAR(150),
                dni VARCHAR(20) UNIQUE,
                carrera VARCHAR(150),
                disponibilidad VARCHAR(50),
                id_alumno INT,
                FOREIGN KEY (id_alumno) REFERENCES alumnos_er(id_alumno) ON DELETE CASCADE
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS asociados_er (
                id_asociado INT AUTO_INCREMENT PRIMARY KEY,
                dni VARCHAR(20) UNIQUE NOT NULL,
                nombres VARCHAR(150),
                apellidos VARCHAR(150),
                celular VARCHAR(50),
                correo VARCHAR(150),
                facultad VARCHAR(150),
                especialidad VARCHAR(150),
                status_pago VARCHAR(50),
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # ========================================================
        # 2. NUEVA ARQUITECTURA CRM PROUNI (REQUERIMIENTO DOCUMENTO)
        # ========================================================
        
        # 2.1 TABLA MAESTRA DE CONTACTOS (Campos comunes)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_contactos (
                id_contacto INT AUTO_INCREMENT PRIMARY KEY,
                grupo_crm ENUM('ASOCIADOS', 'ALIADOS', 'EGRESADOS', 'ESTUDIANTES') NOT NULL,
                nombres VARCHAR(150) NOT NULL,
                apellidos VARCHAR(150) NOT NULL,
                dni VARCHAR(20) UNIQUE NOT NULL,
                correo_principal VARCHAR(150),
                correo_secundario VARCHAR(150),
                celular VARCHAR(50),
                fecha_nacimiento DATE,
                genero VARCHAR(20),
                distrito_ciudad_pais VARCHAR(150),
                canal_ingreso VARCHAR(100),
                fecha_primer_contacto DATE,
                responsable_asignado VARCHAR(100),
                etapa_pipeline INT DEFAULT 1,
                nivel_compromiso ENUM('Alto', 'Medio', 'Bajo', 'Sin clasificar') DEFAULT 'Sin clasificar',
                notas_internas TEXT,
                origen_evento_nombre VARCHAR(150),
                origen_fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                origen_responsable_carga VARCHAR(100)
            );
        """)

        # 2.2 CAMPOS ADICIONALES: ASOCIADOS Y ALIADOS
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_detalles_asociados_aliados (
                id_detalle INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT UNIQUE NOT NULL,
                categoria_exacta ENUM(
                    'Fundadores', 'Honorarios', 'Patrocinadores', 'Colaboradores',
                    'Aliados Amigos', 'Aliados Estratégicos', 'Aliados Institucionales', 'Delegados de Promoción'
                ) NOT NULL,
                fecha_adhesion DATE,
                fecha_vencimiento DATE,
                cuota_anual DECIMAL(10,2),
                estado_pago ENUM('Al día', 'Recuperación Temprana', 'Recuperación Intensiva', 'Reactivación', 'Pendiente'),
                metodo_pago_preferido VARCHAR(50),
                embajador_mes BOOLEAN DEFAULT FALSE,
                mes_embajador VARCHAR(20),
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        # 2.3 CAMPOS ADICIONALES: ALIADOS INSTITUCIONALES (Empresas)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_detalles_empresas (
                id_empresa INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT UNIQUE NOT NULL,
                razon_social VARCHAR(200) NOT NULL,
                ruc VARCHAR(20) UNIQUE NOT NULL,
                sector_industria VARCHAR(150),
                cargo_contacto_principal VARCHAR(100),
                nombre_contacto_operativo VARCHAR(150),
                cargo_contacto_operativo VARCHAR(100),
                ruta_logo VARCHAR(255),
                descripcion_directorio VARCHAR(250),
                convenio_donacion BOOLEAN DEFAULT FALSE,
                ruta_convenio_adjunto VARCHAR(255),
                autoriza_uso_logo BOOLEAN DEFAULT FALSE,
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        # 2.4 CAMPOS ADICIONALES: EGRESADOS
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_detalles_egresados (
                id_egresado INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT UNIQUE NOT NULL,
                carrera_uni VARCHAR(150),
                anio_egreso INT,
                empresa_actual VARCHAR(150),
                cargo_actual VARCHAR(150),
                sector_empresa VARCHAR(150),
                anios_experiencia INT,
                linkedin_url VARCHAR(255),
                interes_asociarse ENUM('Sí', 'No', 'En evaluación'),
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        # 2.5 CAMPOS ADICIONALES: ESTUDIANTES
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_detalles_estudiantes (
                id_estudiante INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT UNIQUE NOT NULL,
                facultad VARCHAR(150),
                especialidad VARCHAR(150),
                anio_ingreso INT,
                ciclo_actual VARCHAR(20),
                promedio_ponderado DECIMAL(4,2),
                estado_practicas ENUM('Sin prácticas', 'Buscando', 'En prácticas'),
                empresa_practica VARCHAR(150),
                habilidades_destacadas TEXT,
                disponibilidad_practicas VARCHAR(100),
                interes_carrera VARCHAR(150),
                autoriza_compartir_perfil BOOLEAN DEFAULT FALSE,
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        # 2.6 SUB-TABLAS DE HISTORIALES MÚLTIPLES
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_historial_eventos (
                id_registro_evento INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT NOT NULL,
                nombre_evento VARCHAR(200) NOT NULL,
                tipo_evento ENUM('Conferencia', 'Taller', 'Feria', 'Networking', 'Cena Anual', 'Otro'),
                fecha_evento DATE,
                estado_asistencia ENUM('Inscrito', 'Asistió', 'No asistió', 'Justificó'),
                observaciones TEXT,
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_historial_pagos (
                id_pago INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT NOT NULL,
                fecha_pago DATE NOT NULL,
                monto DECIMAL(10,2) NOT NULL,
                metodo_pago VARCHAR(50),
                nro_comprobante VARCHAR(100),
                ruta_comprobante VARCHAR(255),
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_donaciones_adicionales (
                id_donacion INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT NOT NULL,
                fecha_donacion DATE NOT NULL,
                monto DECIMAL(10,2) NOT NULL,
                proyecto_asociado VARCHAR(200),
                estado_convenio ENUM('Firmado', 'En revisión', 'Pendiente'),
                ruta_convenio_adjunto VARCHAR(255),
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_historial_referidos (
                id_referido INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto_referidor INT NOT NULL,
                nombre_prospecto_referido VARCHAR(200) NOT NULL,
                fecha_referencia DATE NOT NULL,
                convirtio_asociado BOOLEAN DEFAULT FALSE,
                FOREIGN KEY (id_contacto_referidor) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_historial_renovaciones (
                id_renovacion INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT NOT NULL,
                fecha_renovacion DATE NOT NULL,
                categoria_anterior VARCHAR(100),
                categoria_nueva VARCHAR(100),
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_casos_tickets (
                id_caso INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT NOT NULL,
                tipo_caso ENUM('Consulta', 'Reclamo', 'Solicitud de beneficio', 'Error en pago', 'Otro'),
                area_asignada VARCHAR(100) DEFAULT 'Administración y Finanzas',
                estado ENUM('Abierto', 'En proceso', 'Resuelto', 'Cerrado') DEFAULT 'Abierto',
                fecha_apertura TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                sla_horas INT,
                notas_resolucion TEXT,
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        print("🚀 [ÉXITO] Base de datos de Mantenimiento y Suite CRM Relacional listas.")
        cursor.close()
        conexion.close()
    except Error as e:
        print(f"⚠️ Alerta al inicializar la base de datos: {e}")


# ========================================================
# FUNCIONES ETL Y LÓGICA (MANTENIMIENTO ORIGINAL)
# ========================================================
def editar_alumno_er_bd(id_alumno, dni, nombres, apellidos, celular, codigo_uni, correo, grado):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    sql = """
        UPDATE alumnos_er 
        SET dni=%s, nombres=%s, apellidos=%s, celular=%s, codigo_uni=%s, correo=%s, grado=%s
        WHERE id_alumno=%s
    """
    try:
        cursor.execute(sql, (dni, nombres, apellidos, celular, codigo_uni, correo, grado, id_alumno))
        conexion.commit()
        return True
    except Error as e:
        print(f"Error al editar alumno: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

def procesar_etl_alumnos(df):
    conexion = obtener_conexion()
    if not conexion: return 0
    cursor = conexion.cursor(dictionary=True)
    contador = 0
    for index, fila in df.iterrows():
        row_limpia = {str(k).replace(':', '').strip().upper(): str(v).strip() for k, v in fila.to_dict().items()}
        facultad = row_limpia.get("FACULTAD", "Sin Facultad Especificada")
        carrera = row_limpia.get("CARRERA", "Sin Carrera Especificada")
        dni = row_limpia.get("DNI", "")
        if not dni: continue
        
        cursor.execute("SELECT id_facultad FROM facultades WHERE nombre_facultad = %s", (facultad,))
        res_fac = cursor.fetchone()
        if res_fac: 
            id_fac = res_fac['id_facultad']
        else:
            cursor.execute("INSERT INTO facultades (nombre_facultad) VALUES (%s)", (facultad,))
            id_fac = cursor.lastrowid
        
        cursor.execute("SELECT id_carrera FROM carreras WHERE nombre_carrera = %s", (carrera,))
        res_car = cursor.fetchone()
        if res_car: 
            id_car = res_car['id_carrera']
        else:
            cursor.execute("INSERT INTO carreras (nombre_carrera, id_facultad) VALUES (%s, %s)", (carrera, id_fac))
            id_car = cursor.lastrowid
        
        nombres = row_limpia.get("NOMBRES", "")
        apellidos = row_limpia.get("APELLIDOS", "")
        cel = row_limpia.get("CELULAR", "")
        cod_uni = row_limpia.get("CÓDIGO UNI", "")
        correo = row_limpia.get("CORREO ELECTRÓNICO", "")
        grado = row_limpia.get("GRADO", "")
        sug = row_limpia.get("SUGERENCIAS", "")

        sql_alumno = """
            INSERT INTO alumnos_er (dni, nombres, apellidos, celular, codigo_uni, correo, grado, sugerencias, id_carrera)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE celular=VALUES(celular), correo=VALUES(correo)
        """
        cursor.execute(sql_alumno, (dni, nombres, apellidos, cel, cod_uni, correo, grado, sug, id_car))
        contador += 1
    conexion.commit()
    cursor.close()
    conexion.close()
    return contador

def procesar_etl_mentores(df):
    conexion = obtener_conexion()
    if not conexion: return 0
    cursor = conexion.cursor()
    for index, fila in df.iterrows():
        nombre = str(fila.get("Nombres:", ""))
        dni = str(fila.get("DNI:", ""))
        cursor.execute("""
            INSERT INTO mentores_er (nombres, dni, carrera) 
            VALUES (%s, %s, %s) 
            ON DUPLICATE KEY UPDATE nombres=VALUES(nombres)
        """, (nombre, dni, str(fila.get("Carrera:", ""))))
    conexion.commit()
    cursor.close()
    conexion.close()
    return len(df)

def procesar_etl_asociados(df):
    conexion = obtener_conexion()
    if not conexion: return 0
    cursor = conexion.cursor()
    contador = 0
    for index, fila in df.iterrows():
        dni = str(fila.get("DNI", ""))
        if not dni: continue
        cursor.execute("""
            INSERT INTO asociados_er (dni, nombres, apellidos, celular, correo, facultad, especialidad, status_pago)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
            nombres=VALUES(nombres), celular=VALUES(celular), status_pago=VALUES(status_pago)
        """, (dni, fila.get("NOMBRES", ""), fila.get("APELLIDOS", ""), 
              fila.get("cel 2", ""), fila.get("CORREO 1", ""), 
              fila.get("Facultad", ""), fila.get("Especialidad", ""), 
              fila.get("Status de Pago fórmula", "")))
        contador += 1
    conexion.commit()
    cursor.close()
    conexion.close()
    return contador

def procesar_etl_generico(df, modulo, archivo_nombre, hoja_principal):
    conexion = obtener_conexion()
    if not conexion: return 0
    cursor = conexion.cursor()
    for index, fila in df.iterrows():
        diccionario_fila = fila.to_dict()
        diccionario_limpio = {}
        for k, v in diccionario_fila.items():
            if pd.isna(v):  
                diccionario_limpio[str(k)] = ""
            elif isinstance(v, pd.Timestamp): 
                diccionario_limpio[str(k)] = str(v)
            else:
                diccionario_limpio[str(k)] = str(v).strip()
                
        json_datos = json.dumps(diccionario_limpio, ensure_ascii=False)
        sql = "INSERT INTO reportes_dinamicos (modulo, archivo_nombre, hoja_procesada, datos_excel) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (modulo.upper(), archivo_nombre, hoja_principal, json_datos))
    conexion.commit() 
    cursor.close()
    conexion.close()
    return len(df)

# ========================================================
# FUNCIONES DE OBTENCIÓN Y ELIMINACIÓN
# ========================================================
def get_alumnos_er():
    conexion = obtener_conexion()
    if not conexion: return []
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("""
        SELECT a.id_alumno, a.dni, a.nombres, a.apellidos, a.celular, c.nombre_carrera, f.nombre_facultad 
        FROM alumnos_er a
        LEFT JOIN carreras c ON a.id_carrera = c.id_carrera
        LEFT JOIN facultades f ON c.id_facultad = f.id_facultad
        ORDER BY a.id_alumno DESC
    """)
    resultados = cursor.fetchall()
    cursor.close()
    conexion.close()
    return resultados

def get_asociados_er():
    conexion = obtener_conexion()
    if not conexion: return []
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT * FROM asociados_er ORDER BY id_asociado DESC")
    resultados = cursor.fetchall()
    cursor.close()
    conexion.close()
    return resultados

def get_registros_genericos(modulo):
    conexion = obtener_conexion()
    if not conexion: return []
    cursor = conexion.cursor(dictionary=True)
    cursor.execute("SELECT id_registro, datos_excel FROM reportes_dinamicos WHERE modulo = %s ORDER BY id_registro DESC", (modulo.upper(),))
    resultados = cursor.fetchall()
    cursor.close()
    conexion.close()
    return resultados

def eliminar_alumno_bd(id_alumno):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM alumnos_er WHERE id_alumno = %s", (id_alumno,))
    conexion.commit()
    cursor.close()
    conexion.close()
    return True

def eliminar_registro_bd(id_registro):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    cursor.execute("DELETE FROM reportes_dinamicos WHERE id_registro = %s", (id_registro,))
    conexion.commit()
    cursor.close()
    conexion.close()
    return True

def editar_registro_bd(id_registro, json_str):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    cursor.execute("UPDATE reportes_dinamicos SET datos_excel = %s WHERE id_registro = %s", (json_str, id_registro))
    conexion.commit()
    cursor.close()
    conexion.close()
    return True


# ========================================================
# NUEVAS FUNCIONES EXCLUSIVAS PARA EL CRM PROUNI
# ========================================================

def registrar_lead_crm(datos_comunes, tipo_grupo, datos_especificos):
    """
    Simula la recepción de un Lead desde los Formularios (Sec 4)
    Ingresa al Pipeline en Etapa 1 automáticamente.
    """
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    
    try:
        # 1. Insertar en tabla maestra (Contacto Inicial - Pipeline Etapa 1)
        sql_master = """
            INSERT INTO crm_contactos (
                grupo_crm, nombres, apellidos, dni, correo_principal, celular, 
                canal_ingreso, etapa_pipeline, origen_evento_nombre, origen_responsable_carga
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, 1, %s, %s)
        """
        cursor.execute(sql_master, (
            tipo_grupo.upper(), datos_comunes.get('nombres'), datos_comunes.get('apellidos'),
            datos_comunes.get('dni'), datos_comunes.get('correo'), datos_comunes.get('celular'),
            datos_comunes.get('canal_ingreso'), datos_comunes.get('evento_oculto'), 
            datos_comunes.get('responsable_oculto')
        ))
        id_contacto_nuevo = cursor.lastrowid

        # 2. Insertar en la tabla hija correspondiente según el grupo
        if tipo_grupo.upper() == 'ESTUDIANTES':
            sql_hija = """
                INSERT INTO crm_detalles_estudiantes (
                    id_contacto, facultad, especialidad, ciclo_actual, autoriza_compartir_perfil
                ) VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(sql_hija, (
                id_contacto_nuevo, datos_especificos.get('facultad'), datos_especificos.get('especialidad'),
                datos_especificos.get('ciclo'), datos_especificos.get('autoriza_compartir')
            ))
            
        elif tipo_grupo.upper() == 'EGRESADOS':
            sql_hija = """
                INSERT INTO crm_detalles_egresados (
                    id_contacto, carrera_uni, anio_egreso, empresa_actual, cargo_actual, interes_asociarse
                ) VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql_hija, (
                id_contacto_nuevo, datos_especificos.get('carrera'), datos_especificos.get('anio_egreso'),
                datos_especificos.get('empresa'), datos_especificos.get('cargo'), datos_especificos.get('interes')
            ))
            
        # Nota: La lógica para 'ALIADOS' y 'ASOCIADOS' seguiría este mismo patrón.
        
        conexion.commit()
        print(f"✅ Lead registrado en CRM. ID Contacto: {id_contacto_nuevo}. Pipeline: Etapa 1.")
        return True
    except Error as e:
        conexion.rollback()
        print(f"❌ Error al registrar en CRM: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

def ejecutar_automatizaciones_diarias_crm():
    """
    Función que debe correrse diariamente (cron job) para cumplir la Sección 5.
    Calcula vencimientos de membresías y cumpleaños.
    """
    conexion = obtener_conexion()
    if not conexion: return
    cursor = conexion.cursor(dictionary=True)
    
    hoy = datetime.now().date()
    fecha_60_dias = hoy + timedelta(days=60)
    fecha_30_dias = hoy + timedelta(days=30)
    
    print("Iniciando revisión de automatizaciones CRM...")

    try:
        # 5.2 - Alertas de 60 días
        cursor.execute("""
            SELECT c.id_contacto, c.nombres, c.correo_principal 
            FROM crm_detalles_asociados_aliados d 
            JOIN crm_contactos c ON d.id_contacto = c.id_contacto 
            WHERE d.fecha_vencimiento = %s
        """, (fecha_60_dias,))
        para_60_dias = cursor.fetchall()
        for contacto in para_60_dias:
            print(f"📧 AUTOMATIZACIÓN: Enviando correo a {contacto['nombres']} ({contacto['correo_principal']}) - Vencimiento en 60 días.")

        # 5.2 - Alertas de 30 días
        cursor.execute("""
            SELECT c.id_contacto, c.nombres, c.correo_principal 
            FROM crm_detalles_asociados_aliados d 
            JOIN crm_contactos c ON d.id_contacto = c.id_contacto 
            WHERE d.fecha_vencimiento = %s
        """, (fecha_30_dias,))
        para_30_dias = cursor.fetchall()
        for contacto in para_30_dias:
            print(f"📧 AUTOMATIZACIÓN: Enviando correo a {contacto['nombres']} ({contacto['correo_principal']}) - Vencimiento en 30 días.")

        # 5.3 - Cumpleaños (Mapear mes y día)
        cursor.execute("""
            SELECT id_contacto, nombres, correo_principal 
            FROM crm_contactos 
            WHERE MONTH(fecha_nacimiento) = %s AND DAY(fecha_nacimiento) = %s
        """, (hoy.month, hoy.day))
        cumpleaneros = cursor.fetchall()
        for contacto in cumpleaneros:
            print(f"🎉 AUTOMATIZACIÓN: Feliz cumpleaños enviado a {contacto['nombres']}.")

    except Error as e:
        print(f"Error en automatizaciones: {e}")
    finally:
        cursor.close()
        conexion.close()
