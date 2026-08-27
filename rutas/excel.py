from fastapi import APIRouter, Depends, Request, UploadFile, File, Form
from fastapi.responses import HTMLResponse, RedirectResponse
import pandas as pd
import io
import db_operations

from utils import generar_pantalla_sistema
from rutas.auth import generar_pantalla_login 
from .auth import verificar_sesion

router = APIRouter()

# Usamos el portero aquí también para proteger la Carga Masiva
@router.get("/", response_class=HTMLResponse)
async def pagina_home(nombre_real: str = Depends(verificar_sesion)):

    formulario_html = """
    <div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-xl border border-gray-800 mt-10">
        <h2 class="text-2xl font-bold mb-2">Importar Registros (Excel)</h2>
        <p class="text-gray-400 mb-6 text-sm">Sube reportes masivos para alimentar el sistema.</p>
        
        <form action="/api/importar-excel/" onsubmit="procesarFormulario(event)" method="post" enctype="multipart/form-data" class="space-y-5">
            <div>
                <label class="block text-sm font-medium text-gray-300 mb-1">¿A qué módulo pertenece este Excel?</label>
                <select name="modulo" required class="w-full bg-[#333] border border-gray-600 rounded px-3 py-2.5 text-white mb-2">
                    <optgroup label="SISTEMA">
                        <option value="ASOCIADOS">Asociados</option>
                        <option value="ALUMNOS">Alumnos</option>
                        <option value="APORTANTES">Aportantes</option>
                        <option value="EMPRESAS">Empresas</option>
                        <option value="CENTRO_ESTUDIOS">Centro de estudios </option>
                        <option value="TIPOS_APORTANTES">Tipos de aportantes </option>
                        <option value="ESPECIALIDADES">Especialidades </option>
                        <option value="FACULTADES">Facultades </option>
                        <option value="ARTICULOS">Artículos </option>
                        <option value="MODALIDADES">Modalidades </option>
                        <option value="PREMIADOS_LISTA">Premiados</option>
                    </optgroup>
                    <optgroup label="SUITE CRM">
                        <option value="ASOCIADOS_CRM" class="text-yellow-400 font-bold">CRM - G1: Asociados</option>
                        <option value="ALIADOS" class="text-yellow-400 font-bold">CRM - G2: Aliados</option>
                        <option value="EGRESADOS" class="text-yellow-400 font-bold">CRM - G3: Egresados</option>
                        <option value="ESTUDIANTES_CRM" class="text-yellow-400 font-bold">CRM - G4: Estudiantes</option>
                        <option value="ACTIVIDADES" class="text-yellow-400 font-bold">CRM - Eventos e Inscripciones</option>
                    </optgroup>
                </select>
            </div>
            <div>
                <label class="block text-sm font-medium text-gray-300 mb-1">Archivo de datos (.xlsx)</label>
                <div class="border-2 border-dashed border-gray-700 rounded-lg p-4 bg-[#141414]">
                    <input type="file" name="archivo" required accept=".xls,.xlsx" class="w-full text-gray-400 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-[#7b1113] file:text-white cursor-pointer hover:file:bg-red-800 transition-colors">
                </div>
            </div>
            <button type="submit" class="w-full bg-[#7b1113] hover:bg-red-800 text-white font-bold py-3 px-4 rounded-lg transition duration-200 shadow-lg">
                Procesar e Insertar Datos
            </button>
        </form>
    </div>
    """
    return generar_pantalla_sistema(
        contenido_central=formulario_html, 
        menu_activo="carga",
        nombre_usuario=nombre_real # Le pasamos el nombre real
    )

# Protegemos el POST del Excel con el portero
@router.post("/api/importar-excel/", response_class=HTMLResponse)
async def procesar_archivo_excel(modulo: str = Form(...), archivo: UploadFile = File(...), nombre_real: str = Depends(verificar_sesion)):

    try:
        contenido_bytes = await archivo.read()
        archivo_virtual = io.BytesIO(contenido_bytes)
        
        lector_excel = pd.ExcelFile(archivo_virtual)
        hoja_principal = lector_excel.sheet_names[0]
        df = pd.read_excel(archivo_virtual, sheet_name=hoja_principal)
        df = df.dropna(how='all').fillna("") 

        if modulo == "ALUMNOS":
            contador = db_operations.procesar_etl_alumnos(df)
            msj = f"Se cargaron <b>{contador} Alumnos</b> en las tablas relacionales."
            
        elif modulo == "ASOCIADOS_CRM":
            contador = db_operations.procesar_etl_asociados(df)
            msj = f"Se procesaron <b>{contador} Asociados (Grupo 1)</b> en la Suite CRM."
            
        else:
            contador = db_operations.procesar_etl_generico(df, modulo, archivo.filename, hoja_principal)
            msj = f"Se procesaron <b>{contador} registros</b> de forma dinámica para el módulo {modulo}."
        
        alerta_exito = f"""
        <div class="mb-6 w-full max-w-6xl bg-green-900/20 border border-green-500 text-green-200 p-5 rounded-xl shadow-lg flex items-center justify-between">
            <div><h3 class="font-bold text-lg mb-1">¡Carga Masiva Exitosa!</h3>
            <p class="text-sm">{msj}</p></div>
            <div class="text-4xl">✅</div>
        </div>
        """
        boton_ir = f'<a href="/modulo/{modulo.lower()}" class="mt-4 bg-[#a68a42] hover:bg-yellow-700 text-black px-6 py-3 rounded font-bold inline-block">Ir a gestionar {modulo.lower()} →</a>'
        return HTMLResponse(content=generar_pantalla_sistema(contenido_central=boton_ir, alerta=alerta_exito, solo_contenido=True, nombre_usuario=nombre_real))
    
    except Exception as e:
        error_html = f'<div class="w-full max-w-4xl bg-red-900/40 border border-red-500 text-red-200 p-5 rounded-xl mb-4 shadow-lg"><h3 class="font-bold mb-1">Error</h3><p class="text-sm">{str(e)}</p></div>'
        return HTMLResponse(content=generar_pantalla_sistema(contenido_central="", alerta=error_html, solo_contenido=True, nombre_usuario=nombre_real))


# Le agregamos el portero a la configuración
@router.get("/modulo/configuracion", response_class=HTMLResponse)
async def vista_configuracion(nombre_real: str = Depends(verificar_sesion)):

    html_configuracion = """
    <div class="max-w-4xl w-full bg-[#1f1f1f] rounded-xl shadow-lg border border-gray-800 p-8">
        <h2 class="text-2xl font-bold text-white mb-6 border-b border-gray-700 pb-4">Ajustes del Sistema</h2>
        
        <div class="space-y-8">
            <div>
                <h3 class="text-lg font-semibold text-[#a68a42] mb-4">Interfaz y Apariencia</h3>
                <div class="flex items-center justify-between bg-[#141414] p-4 rounded-lg border border-gray-800">
                    <div>
                        <p class="text-white font-medium">Modo Oscuro</p>
                        <p class="text-xs text-gray-400">Cambia la apariencia del sistema a colores oscuros.</p>
                    </div>
                    <label class="relative inline-flex items-center cursor-pointer">
                        <input type="checkbox" checked class="sr-only peer" id="toggle-tema">
                        <div class="w-11 h-6 bg-gray-600 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-[#7b1113]"></div>
                    </label>
                </div>
            </div>

            <div>
                <h3 class="text-lg font-semibold text-[#a68a42] mb-4">Notificaciones</h3>
                <div class="flex items-center justify-between bg-[#141414] p-4 rounded-lg border border-gray-800 mb-2">
                    <div>
                        <p class="text-white font-medium">Alertas por Correo Electrónico</p>
                        <p class="text-xs text-gray-400">Recibir avisos de nuevos alumnos registrados o pagos.</p>
                    </div>
                    <label class="relative inline-flex items-center cursor-pointer">
                        <input type="checkbox" checked class="sr-only peer">
                        <div class="w-11 h-6 bg-gray-600 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-[#7b1113]"></div>
                    </label>
                </div>
            </div>

            <div>
                <h3 class="text-lg font-semibold text-[#a68a42] mb-4">Seguridad de la Cuenta</h3>
                <div class="bg-[#141414] p-4 rounded-lg border border-gray-800 flex flex-col gap-3">
                    <button class="w-full text-left px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded transition">Cambiar Contraseña</button>
                    <button class="w-full text-left px-4 py-2 bg-gray-800 hover:bg-gray-700 text-white rounded transition">Configurar Autenticación en 2 Pasos</button>
                </div>
            </div>
            
            <div class="pt-4 flex justify-end">
                <button class="bg-[#7b1113] hover:bg-red-800 text-white px-6 py-2 rounded-lg font-bold transition-colors shadow-md">Guardar Preferencias</button>
            </div>
        </div>
    </div>
    """
    
    pantalla_completa = generar_pantalla_sistema(
        contenido_central=html_configuracion,
        menu_activo="configuracion",
        nombre_usuario=nombre_real # Ya usa el nombre de la BD
    )
    
    return HTMLResponse(content=pantalla_completa)