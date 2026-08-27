import mysql.connector
from mysql.connector import Error
import pandas as pd
import json
from datetime import datetime, timedelta


def validar_usuario_mysql(username, password):
    try:
        conexion = mysql.connector.connect(
            host="localhost",
            user="root",
            password="@thenexthokage93xd",
            database="patronato_uni"    
        )
        cursor = conexion.cursor(dictionary=True, buffered=True)
        
        query = "SELECT * FROM usuarios WHERE username = %s AND password = %s"
        cursor.execute(query, (username, password))
        usuario = cursor.fetchone()
        
        return usuario
    except mysql.connector.Error as err:
        print(f"Error de BD en login: {err}")
        return None
    finally:
        if 'conexion' in locals() and conexion.is_connected():
            cursor.close()
            conexion.close()

def obtener_datos_persona_mysql(username: str):
    if not username:
        return "Invitado"
    try:
        conexion = mysql.connector.connect(
            host="localhost", 
            user="root", 
            password="@thenexthokage93xd", 
            database="patronato_uni"
        )
        cursor = conexion.cursor(dictionary=True, buffered=True)
        
        cursor.execute("SELECT nombres, apellidos FROM usuarios WHERE username = %s", (username,))
        usuario = cursor.fetchone()
        
        if usuario:
            return f"{usuario['nombres']} {usuario['apellidos']}"
        return "Usuario Desconocido"
    except mysql.connector.Error as err:
        print(f"Error obteniendo datos: {err}")
        return "Error de Conexión"
    finally:
        if 'conexion' in locals() and conexion.is_connected():
            cursor.close()
            conexion.close()

def obtener_conexion():
    try:
        conexion = mysql.connector.connect(
            host="localhost",
            user="root",
            password="@thenexthokage93xd",
            database="patronato_uni"
        )
        return conexion
    except Error as e:
        print(f"❌ Error al conectar a MySQL: {e}")
        return None

def preparar_base_de_datos():
    try:
        conexion = mysql.connector.connect(
            host="localhost",
            user="root",
            password="@thenexthokage93xd"
        )
        cursor = conexion.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS patronato_uni;")
        cursor.execute("USE patronato_uni;")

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
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS plantillas_email (
                id_plantilla INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(150) NOT NULL,
                tipo_etiqueta VARCHAR(50) NOT NULL,
                asunto VARCHAR(255) NOT NULL,
                contenido_html TEXT NOT NULL,
                fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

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

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crm_historial_envios_cumpleanos (
                id_envio INT AUTO_INCREMENT PRIMARY KEY,
                id_contacto INT NOT NULL,
                fecha_envio DATE NOT NULL,
                UNIQUE KEY unico_envio_dia (id_contacto, fecha_envio),
                FOREIGN KEY (id_contacto) REFERENCES crm_contactos(id_contacto) ON DELETE CASCADE
            );
        """)

        print("🚀 [ÉXITO] Base de datos de Mantenimiento y Suite CRM Relacional listas.")
        cursor.close()
        conexion.close()
    except Error as e:
        print(f"⚠️ Alerta al inicializar la base de datos: {e}")


def editar_alumno_er_bd(id_alumno, dni, nombres, apellidos, celular, codigo_uni, correo, grado):
    conexion = obtener_conexion()
    if not conexion:
        return False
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
        conexion.rollback()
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
    try:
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
    except Error as e:
        conexion.rollback()
        print(f"Error en ETL de alumnos: {e}")
    finally:
        cursor.close()
        conexion.close()
    return contador

def procesar_etl_mentores(df):
    conexion = obtener_conexion()
    if not conexion: return 0
    cursor = conexion.cursor()
    try:
        for index, fila in df.iterrows():
            nombre = str(fila.get("Nombres:", ""))
            dni = str(fila.get("DNI:", ""))
            cursor.execute("""
                INSERT INTO mentores_er (nombres, dni, carrera)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE nombres=VALUES(nombres)
            """, (nombre, dni, str(fila.get("Carrera:", ""))))
        conexion.commit()
    except Error as e:
        conexion.rollback()
        print(f"Error en ETL de mentores: {e}")
    finally:
        cursor.close()
        conexion.close()
    return len(df)

def procesar_etl_asociados(df):
    conexion = obtener_conexion()
    if not conexion: return 0
    contador = 0
    
    try:
        for index, fila in df.iterrows():
            dni = str(fila.get("DNI", "")).strip()
            if not dni or dni.lower() == "nan": 
                continue

            datos_comunes = {
                "nombres": str(fila.get("NOMBRES", "")),
                "apellidos": str(fila.get("APELLIDOS", "")),
                "dni": dni,
                "correo_principal": str(fila.get("CORREO 1", "")),
                "celular": str(fila.get("cel 2", "")),
                "canal_ingreso": "Carga Masiva Excel",
                "responsable_asignado": "Administrador CRM",
                "notas_internas": f"Facultad original: {fila.get('Facultad', '')} | Especialidad: {fila.get('Especialidad', '')}"
            }

            estado_pago_excel = str(fila.get("Status de Pago fórmula", ""))
            estado_pago_crm = "Pendiente"
            etapa_crm = 1 # Por defecto Contacto Inicial

            if "Al día" in estado_pago_excel:
                estado_pago_crm = "Al día"
                etapa_crm = 5 # Activo - Al día
            elif "1" in estado_pago_excel:
                estado_pago_crm = "Recuperación Temprana"
                etapa_crm = 7
            elif "2" in estado_pago_excel:
                estado_pago_crm = "Recuperación Intensiva"
                etapa_crm = 8
            elif estado_pago_excel != "":
                estado_pago_crm = "Reactivación"
                etapa_crm = 9

            datos_especificos = {
                "categoria_exacta": "Colaboradores", # Asumimos colaboradores si el excel no lo dice
                "estado_pago": estado_pago_crm,
                "fecha_adhesion": datetime.now().date(),
                "cuota_anual": 120.00
            }

            id_contacto = registrar_contacto_crm(datos_comunes, "ASOCIADOS", datos_especificos)
            
            if id_contacto:
                # 4. Lo movemos a la etapa correcta del pipeline según su pago
                actualizar_etapa_pipeline(id_contacto, etapa_crm)
                contador += 1
                
    except Error as e:
        print(f"Error en ETL de asociados (CRM): {e}")
        
    return contador

def procesar_etl_generico(df, modulo, archivo_nombre, hoja_principal):
    conexion = obtener_conexion()
    if not conexion: return 0
    cursor = conexion.cursor()
    try:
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
    except Error as e:
        conexion.rollback()
        print(f"Error en ETL genérico: {e}")
    finally:
        cursor.close()
        conexion.close()
    return len(df)

def get_alumnos_er():
    conexion = obtener_conexion()
    if not conexion: return []
    cursor = conexion.cursor(dictionary=True)
    # ¡AQUÍ ESTÁ LA CORRECCIÓN! Agregamos a.correo, a.codigo_uni y a.grado
    cursor.execute("""
        SELECT a.id_alumno, a.dni, a.nombres, a.apellidos, a.celular, 
               a.correo, a.codigo_uni, a.grado,
               c.nombre_carrera, f.nombre_facultad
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
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute("SELECT datos_excel FROM reportes_dinamicos WHERE id_registro = %s", (id_registro,))
        registro = cursor.fetchone()
        
        if registro and registro['datos_excel']:
            datos_viejos = json.loads(registro['datos_excel'])
            datos_nuevos = json.loads(json_str)
            datos_viejos.update(datos_nuevos)
            
            json_final = json.dumps(datos_viejos, ensure_ascii=False)
        else:
            json_final = json_str

        cursor.execute("UPDATE reportes_dinamicos SET datos_excel = %s WHERE id_registro = %s", (json_final, id_registro))
        conexion.commit()
        return True
    except Error as e:
        conexion.rollback()
        print(f"Error al editar registro genérico: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

def registrar_contacto_crm(datos_comunes: dict, grupo_crm: str, datos_especificos: dict):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    try:
        sql_master = """
            INSERT INTO crm_contactos (
                grupo_crm, nombres, apellidos, dni, correo_principal, correo_secundario, celular,
                fecha_nacimiento, genero, distrito_ciudad_pais, canal_ingreso, fecha_primer_contacto,
                responsable_asignado, etapa_pipeline, nivel_compromiso, notas_internas
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1, %s, %s)
        """
        cursor.execute(sql_master, (
            grupo_crm.upper(), datos_comunes.get('nombres'), datos_comunes.get('apellidos'),
            datos_comunes.get('dni'), datos_comunes.get('correo_principal'), datos_comunes.get('correo_secundario'),
            datos_comunes.get('celular'), datos_comunes.get('fecha_nacimiento'), datos_comunes.get('genero'),
            datos_comunes.get('distrito_ciudad_pais'), datos_comunes.get('canal_ingreso'), 
            datetime.now().date(), datos_comunes.get('responsable_asignado'), 
            datos_comunes.get('nivel_compromiso', 'Sin clasificar'), datos_comunes.get('notas_internas')
        ))
        id_contacto = cursor.lastrowid

        if grupo_crm.upper() == 'ESTUDIANTES':
            sql_hija = """
                INSERT INTO crm_detalles_estudiantes (
                    id_contacto, facultad, especialidad, anio_ingreso, ciclo_actual, promedio_ponderado,
                    estado_practicas, empresa_practica, habilidades_destacadas, disponibilidad_practicas,
                    interes_carrera, autoriza_compartir_perfil
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql_hija, (
                id_contacto, datos_especificos.get('facultad'), datos_especificos.get('especialidad'),
                datos_especificos.get('anio_ingreso'), datos_especificos.get('ciclo_actual'),
                datos_especificos.get('promedio_ponderado'), datos_especificos.get('estado_practicas'),
                datos_especificos.get('empresa_practica'), datos_especificos.get('habilidades_destacadas'),
                datos_especificos.get('disponibilidad_practicas'), datos_especificos.get('interes_carrera'),
                datos_especificos.get('autoriza_compartir_perfil', False)
            ))
            
        elif grupo_crm.upper() == 'EGRESADOS':
            sql_hija = """
                INSERT INTO crm_detalles_egresados (
                    id_contacto, carrera_uni, anio_egreso, empresa_actual, cargo_actual,
                    sector_empresa, anios_experiencia, linkedin_url, interes_asociarse
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql_hija, (
                id_contacto, datos_especificos.get('carrera_uni'), datos_especificos.get('anio_egreso'),
                datos_especificos.get('empresa_actual'), datos_especificos.get('cargo_actual'),
                datos_especificos.get('sector_empresa'), datos_especificos.get('anios_experiencia'),
                datos_especificos.get('linkedin_url'), datos_especificos.get('interes_asociarse')
            ))
            
        elif grupo_crm.upper() in ['ASOCIADOS', 'ALIADOS']:
            sql_hija = """
                INSERT INTO crm_detalles_asociados_aliados (
                    id_contacto, categoria_exacta, fecha_adhesion, fecha_vencimiento, cuota_anual,
                    estado_pago, metodo_pago_preferido, embajador_mes
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql_hija, (
                id_contacto, datos_especificos.get('categoria_exacta'), datos_especificos.get('fecha_adhesion'),
                datos_especificos.get('fecha_vencimiento'), datos_especificos.get('cuota_anual'),
                datos_especificos.get('estado_pago'), datos_especificos.get('metodo_pago_preferido'),
                datos_especificos.get('embajador_mes', False)
            ))

            if datos_especificos.get('categoria_exacta') == 'Aliados Institucionales':
                sql_empresa = """
                    INSERT INTO crm_detalles_empresas (
                        id_contacto, razon_social, ruc, sector_industria, cargo_contacto_principal,
                        nombre_contacto_operativo, cargo_contacto_operativo, descripcion_directorio, convenio_donacion
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """
                cursor.execute(sql_empresa, (
                    id_contacto, datos_especificos.get('razon_social'), datos_especificos.get('ruc'),
                    datos_especificos.get('sector_industria'), datos_especificos.get('cargo_contacto_principal'),
                    datos_especificos.get('nombre_contacto_operativo'), datos_especificos.get('cargo_contacto_operativo'),
                    datos_especificos.get('descripcion_directorio'), datos_especificos.get('convenio_donacion', False)
                ))

        conexion.commit()
        return id_contacto
    except Error as e:
        conexion.rollback()
        print(f"❌ Error al registrar en CRM: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

def actualizar_etapa_pipeline(id_contacto: int, nueva_etapa: int):
    conexion = obtener_conexion()
    if not conexion: return False
    try:
        cursor = conexion.cursor()
        cursor.execute("UPDATE crm_contactos SET etapa_pipeline = %s WHERE id_contacto = %s", (nueva_etapa, id_contacto))
        conexion.commit()
        return True
    except Error as e:
        print(f"Error actualizando pipeline: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()


def obtener_cumpleaneros_hoy():
    conexion = obtener_conexion()
    if not conexion: return []
    cursor = conexion.cursor(dictionary=True)
    query = """
        SELECT id_contacto, nombres, apellidos, correo_principal AS correo
        FROM crm_contactos
        WHERE MONTH(fecha_nacimiento) = MONTH(CURDATE())
          AND DAY(fecha_nacimiento) = DAY(CURDATE())
          AND correo_principal IS NOT NULL
          AND correo_principal != ''
          AND id_contacto NOT IN (
              SELECT id_contacto FROM crm_historial_envios_cumpleanos WHERE fecha_envio = CURDATE()
          )
    """
    cursor.execute(query)
    resultados = cursor.fetchall()
    cursor.close()
    conexion.close()
    return resultados

def registrar_envio_cumpleanos(cumpleaneros):
    conexion = obtener_conexion()
    if not conexion: return
    cursor = conexion.cursor()
    hoy = datetime.now().date()
    try:
        for c in cumpleaneros:
            try:
                cursor.execute(
                    "INSERT IGNORE INTO crm_historial_envios_cumpleanos (id_contacto, fecha_envio) VALUES (%s, %s)",
                    (c.get("id_contacto"), hoy)
                )
            except Error as e:
                print(f"Error registrando envío para {c.get('correo')}: {e}")
        conexion.commit()
    finally:
        cursor.close()
        conexion.close()

def procesar_cumpleanos_diarios():
    try:
        import sib_api_v3_sdk
    except ImportError:
        print("❌ Falta instalar el SDK de Brevo: pip install sib-api-v3-sdk")
        return "No se pudo enviar: falta el paquete sib-api-v3-sdk."

    cumpleaneros = obtener_cumpleaneros_hoy()
    if not cumpleaneros:
        return "No hay cumpleañeros hoy."

    configuration = sib_api_v3_sdk.Configuration()
    configuration.api_key['api-key'] = 'TU_API_KEY_AQUI'
    api_instance = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(configuration))

    contador = 0
    enviados_ok = []
    for contacto in cumpleaneros:
        html_content = f"<h1>¡Feliz Cumpleaños {contacto['nombres']}!</h1>"
        send_smtp_email = sib_api_v3_sdk.SendSmtpEmail(
            to=[{"email": contacto['correo'], "name": contacto['nombres']}],
            sender={"name": "Patronato UNI", "email": "contacto@prouni.org.pe"},
            subject="¡Feliz Cumpleaños!",
            html_content=html_content
        )
        try:
            api_instance.send_transac_email(send_smtp_email)
            contador += 1
            enviados_ok.append(contacto)
        except Exception as e:
            print(f"Error enviando correo a {contacto['correo']}: {e}")

    if enviados_ok:
        registrar_envio_cumpleanos(enviados_ok)

    return f"Se enviaron {contador} correos de cumpleaños."

def ejecutar_automatizaciones_diarias_crm():
    conexion = obtener_conexion()
    if not conexion: return
    cursor = conexion.cursor(dictionary=True)
    hoy = datetime.now().date()
    fecha_60_dias = hoy + timedelta(days=60)
    fecha_30_dias = hoy + timedelta(days=30)

    print("Iniciando revisión de automatizaciones CRM...")
    try:
        cursor.execute("""
            SELECT c.id_contacto, c.nombres, c.correo_principal
            FROM crm_detalles_asociados_aliados d
            JOIN crm_contactos c ON d.id_contacto = c.id_contacto
            WHERE d.fecha_vencimiento = %s
        """, (fecha_60_dias,))
        para_60_dias = cursor.fetchall()
        for contacto in para_60_dias:
            print(f"📧 AUTOMATIZACIÓN: Enviando correo a {contacto['nombres']} ({contacto['correo_principal']}) - Vencimiento en 60 días.")

        cursor.execute("""
            SELECT c.id_contacto, c.nombres, c.correo_principal
            FROM crm_detalles_asociados_aliados d
            JOIN crm_contactos c ON d.id_contacto = c.id_contacto
            WHERE d.fecha_vencimiento = %s
        """, (fecha_30_dias,))
        para_30_dias = cursor.fetchall()
        for contacto in para_30_dias:
            print(f"📧 AUTOMATIZACIÓN: Enviando correo a {contacto['nombres']} ({contacto['correo_principal']}) - Vencimiento en 30 días.")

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

def guardar_plantilla(nombre: str, tipo_etiqueta: str, asunto: str, contenido_html: str):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        sql = "INSERT INTO plantillas_email (nombre, tipo_etiqueta, asunto, contenido_html) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (nombre, tipo_etiqueta, asunto, contenido_html))
        conexion.commit()
        return True
    except Exception as e:
        print(f"Error al guardar plantilla: {e}")
        return False
    finally:
        conexion.close()

def obtener_todas_las_plantillas():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT id_plantilla, nombre, tipo_etiqueta, asunto FROM plantillas_email ORDER BY id_plantilla DESC")
        return cursor.fetchall()
    except Exception as e:
        return []
    finally:
        conexion.close()

def obtener_plantilla_por_id(id_plantilla: int):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT asunto, contenido_html FROM plantillas_email WHERE id_plantilla = %s", (id_plantilla,))
        return cursor.fetchone()
    except Exception as e:
        return None
    finally:
        conexion.close()

def obtener_plantilla_cumpleanos():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT asunto, contenido_html FROM plantillas_email WHERE tipo_etiqueta = 'cumpleanos' ORDER BY id_plantilla DESC LIMIT 1")
        return cursor.fetchone()
    except Exception as e:
        return None
    finally:
        conexion.close()


def editar_contacto_crm_bd(id_contacto, nombres, apellidos, dni, celular, correo_principal):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    
    sql = """
        UPDATE crm_contactos 
        SET nombres=%s, apellidos=%s, dni=%s, celular=%s, correo_principal=%s
        WHERE id_contacto=%s
    """
    try:
        cursor.execute(sql, (nombres, apellidos, dni, celular, correo_principal, id_contacto))
        conexion.commit()
        return True
    except Error as e:
        conexion.rollback()
        print(f"Error al editar contacto en el CRM: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

def insertar_alumno_bd(dni, nombres, apellidos, celular, codigo_uni, correo, grado):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    sql = """
        INSERT INTO alumnos_er (dni, nombres, apellidos, celular, codigo_uni, correo, grado)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(sql, (dni, nombres, apellidos, celular, codigo_uni, correo, grado))
        conexion.commit()
        return True
    except Error as e:
        conexion.rollback()
        print(f"Error al insertar alumno: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

def insertar_registro_generico_bd(modulo, json_str):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    sql = "INSERT INTO reportes_dinamicos (modulo, archivo_nombre, hoja_procesada, datos_excel) VALUES (%s, %s, %s, %s)"
    try:
        # Le ponemos "Registro Manual UI" para diferenciarlo de los que subes por Excel
        cursor.execute(sql, (modulo, "Registro Manual UI", "Manual", json_str))
        conexion.commit()
        return True
    except Error as e:
        conexion.rollback()
        print(f"Error al insertar registro genérico: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

def insertar_registro_generico_bd(modulo, json_str):
    conexion = obtener_conexion()
    if not conexion: return False
    cursor = conexion.cursor()
    sql = "INSERT INTO reportes_dinamicos (modulo, archivo_nombre, hoja_procesada, datos_excel) VALUES (%s, %s, %s, %s)"
    try:
        # Le ponemos "Registro Manual UI" para diferenciarlo de los que subes por Excel
        cursor.execute(sql, (modulo, "Registro Manual UI", "Manual", json_str))
        conexion.commit()
        return True
    except Error as e:
        conexion.rollback()
        print(f"Error al insertar registro genérico: {e}")
        return False
    finally:
        cursor.close()
        conexion.close()

# === PEGAR AL FINAL DE db_operations.py ===
def obtener_datos_dni(dni_numero):
    # NOTA: Debes adaptar el "cursor.execute" según cómo manejes la conexión arriba en este archivo.
    # Aquí te dejo la lógica de cómo debe retornar los datos.
    
    # query = "SELECT nombres, apellidos, dni, correo, celular FROM alumnos WHERE dni = %s"
    # cursor.execute(query, (dni_numero,))
    # persona = cursor.fetchone()
    
    # Este es un dato de prueba (mock) para que veas si funciona la conexión a la pantalla.
    # Luego reemplazas esto con los datos reales de la variable "persona".
    return {
        "nombres": "Jairo Manuel Zumarán Cáceres", 
        "dni": dni_numero,
        "correo": "jzumaranc@uni.edu.pe", 
        "celular": "953149435" 
    }