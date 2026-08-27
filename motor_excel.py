import gc
import ctypes
import io
import csv
import pandas as pd
from sqlalchemy import create_engine
from python_calamine import CalamineWorkbook
from openpyxl import load_workbook


def _liberar_memoria():
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:
        pass


def _insertar_bloque_copy(buffer_filas, encabezados, nombre_tabla_bd, conn_raw):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerows(buffer_filas)
    buf.seek(0)
    columnas = ",".join(f'"{c}"' for c in encabezados)
    with conn_raw.cursor() as cur:
        cur.copy_expert(
            f'COPY "{nombre_tabla_bd}" ({columnas}) FROM STDIN WITH (FORMAT CSV, NULL \'\')',
            buf
        )
    conn_raw.commit()


def diagnosticar_excel(archivo):
    wb = load_workbook(archivo, read_only=True)
    hoja = wb.active
    print(f"Dimensión declarada: {hoja.dimensions}")
    print(f"Máx fila declarada: {hoja.max_row}, Máx columna declarada: {hoja.max_column}")
    wb.close()


def procesar_archivo_masivo(archivo, nombre_tabla_bd, es_csv=False, tamano_bloque=500,
                             columnas_utiles=None, max_filas_vacias_seguidas=100):

    conexion_bd = 'postgresql://usuario:contraseña@localhost:5432/patronato_uni'
    engine = create_engine(conexion_bd)
    total_insertado = 0

    try:
        print("Iniciando lectura y procesamiento...")
        conn_raw = engine.raw_connection()

        try:
            # ==========================================
            # OPCIÓN A: CSV — streaming real con pandas
            # ==========================================
            if es_csv:
                bloques = pd.read_csv(archivo, chunksize=tamano_bloque, usecols=columnas_utiles)
                for i, bloque in enumerate(bloques, start=1):
                    bloque = bloque.dropna(how='all')
                    if not bloque.empty:
                        filas = [tuple(x) for x in bloque.to_numpy()]
                        _insertar_bloque_copy(filas, list(bloque.columns), nombre_tabla_bd, conn_raw)
                        total_insertado += len(filas)
                    print(f"  Bloque CSV #{i} insertado ({len(bloque)} filas, total: {total_insertado})")
                    del bloque
                    _liberar_memoria()

            # ==========================================
            # OPCIÓN B: EXCEL (.xlsx) — con corte de rango fantasma
            # ==========================================
            else:
                wb = CalamineWorkbook.from_path(archivo)
                hoja = wb.get_sheet_by_name(wb.sheet_names[0])
                filas_iter = iter(hoja.to_python())

                encabezados = list(next(filas_iter))
                indices_columnas = None
                if columnas_utiles:
                    indices_columnas = [encabezados.index(col) for col in columnas_utiles]
                    encabezados = columnas_utiles

                buffer_filas = []
                num_bloque = 0
                filas_vacias_seguidas = 0

                for fila in filas_iter:
                    if indices_columnas:
                        fila = tuple(fila[i] for i in indices_columnas)

                    # Saltar filas completamente vacías
                    if all(v is None or v == "" for v in fila):
                        filas_vacias_seguidas += 1
                        # CORTE DE SEGURIDAD: si hay demasiadas filas vacías seguidas,
                        # asumimos que llegamos al 'rango fantasma' y detenemos la lectura.
                        if filas_vacias_seguidas >= max_filas_vacias_seguidas:
                            print(f"  Se detectaron {filas_vacias_seguidas} filas vacías seguidas. "
                                  f"Corte de seguridad activado (probable rango fantasma en el Excel).")
                            break
                        continue

                    filas_vacias_seguidas = 0  # se reinicia porque encontramos datos
                    buffer_filas.append(fila)

                    if len(buffer_filas) >= tamano_bloque:
                        num_bloque += 1
                        _insertar_bloque_copy(buffer_filas, encabezados, nombre_tabla_bd, conn_raw)
                        total_insertado += len(buffer_filas)
                        print(f"  Bloque XLSX #{num_bloque} insertado ({len(buffer_filas)} filas, "
                              f"total acumulado: {total_insertado})")
                        buffer_filas = []
                        _liberar_memoria()

                if buffer_filas:
                    num_bloque += 1
                    _insertar_bloque_copy(buffer_filas, encabezados, nombre_tabla_bd, conn_raw)
                    total_insertado += len(buffer_filas)
                    print(f"  Bloque final XLSX #{num_bloque} insertado ({len(buffer_filas)} filas, "
                          f"total acumulado: {total_insertado})")
                    del buffer_filas
                    _liberar_memoria()

                del wb, hoja
                _liberar_memoria()

        finally:
            conn_raw.close()

        print(f"¡Éxito! Archivo procesado e ingresado al módulo '{nombre_tabla_bd}'. "
              f"Total de filas insertadas: {total_insertado}")
        return True

    except Exception as e:
        print(f"Error al procesar el archivo: {e}")
        return False

    finally:
        engine.dispose()
        _liberar_memoria()