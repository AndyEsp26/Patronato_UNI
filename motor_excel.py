import pandas as pd
from sqlalchemy import create_engine

def procesar_excel_masivo(archivo_excel, nombre_tabla_bd):
    """
    Función para leer un Excel y subir todos sus datos de golpe a la Base de Datos.
    """
    # 1. Configurar la conexión a tu nueva Base de Datos central (El "Cerebro")
    # (Aquí pondrías las credenciales reales de tu servidor SQL, PostgreSQL, etc.)
    conexion_bd = 'postgresql://usuario:contraseña@localhost:5432/patronato_uni'
    engine = create_engine(conexion_bd)

    try:
        # 2. Leer el archivo Excel mágicamente
        # Pandas lee todas las columnas y filas en una fracción de segundo
        print("Leyendo el archivo Excel...")
        dataframe = pd.read_excel(archivo_excel)

        # 3. Limpieza Automática (Opcional pero recomendada)
        # Quita las filas o columnas que estén completamente vacías para no ensuciar la BD
        dataframe = dataframe.dropna(how='all')
        
        # 4. LA MAGIA: Inserción Masiva (Bulk Insert)
        # 'to_sql' toma todo el Excel y lo inyecta en la tabla que le digas.
        # if_exists='append' cumple tu regla de oro: ¡Añade datos sin borrar lo anterior!
        print(f"Subiendo {len(dataframe)} registros a la base de datos...")
        dataframe.to_sql(name=nombre_tabla_bd, con=engine, if_exists='append', index=False)

        # 5. (Paso extra) Aquí llamarías a la API del CRM para avisarle de los nuevos datos
        # notificar_crm(dataframe)

        print(f"¡Éxito! Archivo procesado e ingresado al módulo '{nombre_tabla_bd}'.")
        return True

    except Exception as e:
        print(f"Error al procesar el archivo: {e}")
        # Aquí el sistema le avisaría al usuario en la pantalla: "Revisa tu Excel, hay un error"
        return False

# --- Así se usaría en la vida real ---
# Cuando el de Administración arrastre el reporte de nuevos becarios:
# procesar_excel_masivo('nuevos_becarios_2026.xlsx', 'tabla_becas_core')