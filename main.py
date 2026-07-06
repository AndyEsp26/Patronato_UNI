from fastapi import FastAPI, UploadFile, File, Form, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn
import pandas as pd
import io
import os
import json
import db_operations


app = FastAPI()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Lógica de Startup (antes del yield)
    print("Iniciando sistema y verificando base de datos...")
    db_operations.preparar_base_de_datos()
    
    yield  # Aquí es donde la aplicación de FastAPI se queda corriendo
    
    # Lógica de Shutdown (después del yield)
    print("Apagando el sistema de forma segura...")

# Inicializamos FastAPI pasándole el lifespan
app = FastAPI(lifespan=lifespan)


if not os.path.exists("static"):
    os.makedirs("static")
app.mount("/static", StaticFiles(directory="static"), name="static")


def procesar_alta_contacto(email_contacto: str, categoria: str):
    """
    Sección 5: Tarea en background para no congelar la app.
    Genera carnet, certificado y envía correo de bienvenida.
    """
    print(f"Generando carnet y certificado para {email_contacto} - {categoria}")
    print("Enviando correo de bienvenida...")
    pass

def generar_pantalla_sistema(contenido_central: str, alerta: str = "", menu_activo: str = "carga", solo_contenido: bool = False):
    
    html_interno = f"""
    <div class="w-full flex flex-col items-center animate-fade-in pb-10">
        {alerta}
        {contenido_central}
    </div>
    """
    if solo_contenido:
        return html_interno

    def clase_menu(nombre_menu):
        return "bg-white/10 text-white font-semibold border-l-4 border-[#a68a42]" if menu_activo == nombre_menu else "text-gray-400 hover:text-white hover:bg-white/5 border-l-4 border-transparent"

    def estado_acordeon(grupo):
        grupos = {
            "admin": ["usuarios"],
            "mantenimiento": ["carga", "tipos_aportantes", "aportantes", "especialidades", "alumnos", "centro_estudios"],
            "premiados": ["facultades", "articulos", "modalidades", "premiados_lista"],
            "subvencionados": ["instituciones", "tipos_subv", "alumnos_subv"],
            "becas": ["empresas", "becas", "compromiso_pago", "cuentas"],
            "reportes": ["rep_aportantes", "rep_postulantes", "rep_becados", "rep_montos"],
            "marketing": [
                "campanas", "plantillas_email", "listas_envio", 
                "asociados", "aliados", "egresados", "estudiantes_crm", 
                "embudo_ventas", "pagos_crm", "actividades", "casos"
            ]
        }
        if menu_activo in grupos.get(grupo, []):
            return "", "rotate-180" 
        return "hidden", "rotate-0" 

    ad_hidden, ad_flecha = estado_acordeon("admin")
    mt_hidden, mt_flecha = estado_acordeon("mantenimiento")
    pr_hidden, pr_flecha = estado_acordeon("premiados")
    sb_hidden, sb_flecha = estado_acordeon("subvencionados")
    bc_hidden, bc_flecha = estado_acordeon("becas")
    rp_hidden, rp_flecha = estado_acordeon("reportes")
    mk_hidden, mk_flecha = estado_acordeon("marketing")

    return f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>Sistema Patronato UNI</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <script>
            function procesarFormulario(event) {{
                event.preventDefault();
                const form = event.target;
                const btn = form.querySelector('button[type="submit"]');
                
                btn.innerHTML = "Procesando datos masivos... ⏳";
                btn.classList.add('opacity-50', 'cursor-not-allowed');
                btn.disabled = true;

                fetch(form.action, {{ method: 'POST', body: new FormData(form) }})
                .then(response => response.text())
                .then(htmlRecibido => {{ document.getElementById('area-central').innerHTML = htmlRecibido; }})
                .catch(error => {{
                    alert("Ocurrió un error técnico: " + error);
                    btn.innerHTML = "Procesar e Insertar Datos";
                    btn.disabled = false;
                    btn.classList.remove('opacity-50', 'cursor-not-allowed');
                }});
            }}

            function toggleMenu(id) {{
                const menu = document.getElementById('menu-' + id);
                const flecha = document.getElementById('flecha-' + id);
                if (menu.classList.contains('hidden')) {{
                    menu.classList.remove('hidden');
                    flecha.classList.replace('rotate-0', 'rotate-180');
                }} else {{
                    menu.classList.add('hidden');
                    flecha.classList.replace('rotate-180', 'rotate-0');
                }}
            }}
            
            function cerrarModal(id) {{ document.getElementById(id).classList.add('hidden'); }}

            /* ============================================== */
            /* FUNCIONES PARA REGISTROS GENÉRICOS (JSON)      */
            /* ============================================== */
            function eliminarRegistro(id) {{
                if(confirm("¿Estás seguro de que deseas eliminar permanentemente este registro?")) {{
                    fetch(`/api/eliminar/${{id}}`, {{ method: 'POST' }})
                    .then(response => response.json())
                    .then(data => {{ alert(data.message); location.reload(); }})
                    .catch(error => alert("Error al eliminar: " + error));
                }}
            }}

            function abrirModalEditar(id) {{
                const jsonStr = document.getElementById('json-dato-' + id).value;
                const data = JSON.parse(jsonStr);
                
                let htmlInputs = '';
                for (const [key, value] of Object.entries(data)) {{
                    htmlInputs += `
                        <div class="mb-3">
                            <label class="block text-xs text-gray-400 mb-1 font-bold">${{key.toUpperCase()}}</label>
                            <input type="text" name="${{key}}" value="${{value}}" class="w-full bg-[#141414] border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-[#a68a42]">
                        </div>
                    `;
                }}
                document.getElementById('contenedor-inputs-editar').innerHTML = htmlInputs;
                document.getElementById('formEditar').action = `/api/editar/${{id}}`;
                document.getElementById('modalEditarDinamico').classList.remove('hidden');
            }}

            /* ============================================== */
            /* FUNCIONES PARA MODELO E-R (ALUMNOS/ASOCIADOS)  */
            /* ============================================== */
            function eliminarAlumnoER(id) {{
                if(confirm("¿Estás seguro de eliminar este alumno de la Base de Datos Relacional?")) {{
                    fetch(`/api/eliminar_alumno/${{id}}`, {{ method: 'POST' }})
                    .then(response => response.json())
                    .then(data => {{ alert(data.message); location.reload(); }})
                    .catch(error => alert("Error al eliminar: " + error));
                }}
            }}

            function abrirModalEditarAlumno(id) {{
                const jsonStr = document.getElementById('json-dato-' + id).value;
                const data = JSON.parse(jsonStr);
                
                let htmlInputs = '';
                for (const [key, value] of Object.entries(data)) {{
                    htmlInputs += `
                        <div class="mb-3">
                            <label class="block text-xs text-gray-400 mb-1 font-bold">${{key.toUpperCase()}}</label>
                            <input type="text" name="${{key}}" value="${{value}}" class="w-full bg-[#141414] border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-[#a68a42]">
                        </div>
                    `;
                }}
                document.getElementById('contenedor-inputs-editar').innerHTML = htmlInputs;
                document.getElementById('formEditar').action = `/api/editar_alumno/${{id}}`;
                document.getElementById('modalEditarDinamico').classList.remove('hidden');
            }}

            /* ============================================== */
            /* FUNCIÓN GENERAL PARA GUARDAR EDICIÓN (MODAL)   */
            /* ============================================== */
            function guardarEdicion(event) {{
                event.preventDefault();
                const form = event.target;
                fetch(form.action, {{ method: 'POST', body: new FormData(form) }})
                .then(response => response.json())
                .then(data => {{ alert(data.message); location.reload(); }})
                .catch(error => alert("Error al guardar: " + error));
            }}
        </script>
        <style>
            .animate-fade-in {{ animation: fadeIn 0.4s ease-in-out; }}
            @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}
            ::-webkit-scrollbar {{ width: 6px; }}
            ::-webkit-scrollbar-track {{ background: transparent; }}
            ::-webkit-scrollbar-thumb {{ background: #555; border-radius: 4px; }}
            ::-webkit-scrollbar-thumb:hover {{ background: #777; }}
        </style>
    </head>
    <body class="bg-[#1a1a1a] text-white min-h-screen flex font-sans m-0 p-0 overflow-hidden">

        <div class="w-72 bg-[#7b1113] flex flex-col shadow-2xl h-screen z-10 relative shrink-0">
            <div class="p-5 border-b border-red-900/50 flex items-center gap-4 shrink-0">
                <img src="/static/logo.png" alt="Logo Patronato" class="h-10 w-10 object-contain bg-white rounded-full p-1 shadow-md" onerror="this.src='https://via.placeholder.com/150/ffffff/7b1113?text=P'">
                <h2 class="text-lg font-bold tracking-wide">PATRONATO UNI</h2>
            </div>
            
            <div class="flex-1 overflow-y-auto p-3 space-y-1">
                
                <div>
                    <button onclick="toggleMenu('admin')" class="w-full flex justify-between items-center text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-lg">🔒</span> <span>Administración</span></div>
                        <svg id="flecha-admin" class="w-4 h-4 transform transition-transform duration-200 {ad_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-admin" class="pl-11 pr-3 py-1 space-y-1 {ad_hidden}">
                        <a href="/modulo/usuarios" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('usuarios')}">Usuarios</a>
                    </div>
                </div>

                <div>
                    <button onclick="toggleMenu('mantenimiento')" class="w-full flex justify-between items-center text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-lg">⚙️</span> <span>Mantenimiento</span></div>
                        <svg id="flecha-mantenimiento" class="w-4 h-4 transform transition-transform duration-200 {mt_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-mantenimiento" class="pl-11 pr-3 py-1 space-y-1 {mt_hidden}">
                        <a href="/" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('carga')}">Carga Masiva (Excel)</a>
                        <a href="/modulo/tipos_aportantes" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('tipos_aportantes')}">Tipos de aportantes</a>
                        <a href="/modulo/aportantes" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('aportantes')}">Aportantes</a>
                        <a href="/modulo/especialidades" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('especialidades')}">Especialidades</a>
                        <a href="/modulo/alumnos" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('alumnos')}">Alumnos</a>
                        <a href="/modulo/centro_estudios" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('centro_estudios')}">Centro de estudios</a>
                    </div>
                </div>

                <div>
                    <button onclick="toggleMenu('premiados')" class="w-full flex justify-between items-center text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-lg">🏆</span> <span>Premiados</span></div>
                        <svg id="flecha-premiados" class="w-4 h-4 transform transition-transform duration-200 {pr_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-premiados" class="pl-11 pr-3 py-1 space-y-1 {pr_hidden}">
                        <a href="/modulo/facultades" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('facultades')}">Facultades</a>
                        <a href="/modulo/articulos" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('articulos')}">Artículos</a>
                        <a href="/modulo/modalidades" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('modalidades')}">Modalidades</a>
                        <a href="/modulo/premiados_lista" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('premiados_lista')}">Premiados</a>
                    </div>
                </div>

                <div>
                    <button onclick="toggleMenu('subvencionados')" class="w-full flex justify-between items-center text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-lg">🤝</span> <span>Subvencionados</span></div>
                        <svg id="flecha-subvencionados" class="w-4 h-4 transform transition-transform duration-200 {sb_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-subvencionados" class="pl-11 pr-3 py-1 space-y-1 {sb_hidden}">
                        <a href="/modulo/instituciones" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('instituciones')}">Instituciones</a>
                        <a href="/modulo/tipos_subv" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('tipos_subv')}">Tipos</a>
                        <a href="/modulo/alumnos_subv" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('alumnos_subv')}">Alumnos</a>
                    </div>
                </div>

                <div>
                    <button onclick="toggleMenu('becas')" class="w-full flex justify-between items-center text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-lg">🎓</span> <span>Becas</span></div>
                        <svg id="flecha-becas" class="w-4 h-4 transform transition-transform duration-200 {bc_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-becas" class="pl-11 pr-3 py-1 space-y-1 {bc_hidden}">
                        <a href="/modulo/empresas" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('empresas')}">Empresas</a>
                        <a href="/modulo/becas" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('becas')}">Becas</a>
                        <a href="/modulo/compromiso_pago" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('compromiso_pago')}">Compromiso de pago</a>
                        <a href="/modulo/cuentas" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('cuentas')}">Cuentas</a>
                    </div>
                </div>

                <div>
                    <button onclick="toggleMenu('reportes')" class="w-full flex justify-between items-center text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-lg">📊</span> <span>Reportes</span></div>
                        <svg id="flecha-reportes" class="w-4 h-4 transform transition-transform duration-200 {rp_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-reportes" class="pl-11 pr-3 py-1 space-y-1 {rp_hidden}">
                        <a href="/modulo/rep_aportantes" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('rep_aportantes')}">Aportantes por especialidad</a>
                        <a href="/modulo/rep_postulantes" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('rep_postulantes')}">Postulantes</a>
                        <a href="/modulo/rep_becados" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('rep_becados')}">Becados</a>
                        <a href="/modulo/rep_montos" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('rep_montos')}">Montos totales</a>
                    </div>
                </div>

                <div>
                    <button onclick="toggleMenu('marketing')" class="w-full flex justify-between items-center text-white font-bold p-3 rounded-lg bg-white/5 hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-xl">📢</span> <span class="text-base">Marketing (CRM)</span></div>
                        <svg id="flecha-marketing" class="w-5 h-5 transform transition-transform duration-200 {mk_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-marketing" class="pl-6 pr-2 py-2 space-y-1.5 {mk_hidden} bg-black/10 rounded-lg border border-red-900/20">
                        
                        <div class="px-3 py-1 text-[12px] font-extrabold tracking-wider text-gray-300 uppercase">Difusión</div>
                        <a href="/modulo/campanas" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('campanas')}">✉️ Campañas</a>
                        <a href="/modulo/plantillas_email" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('plantillas_email')}">📄 Plantillas de e-Mail</a>
                        <a href="/modulo/listas_envio" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('listas_envio')}">👥 Listas de envío</a>
                        
                        <div class="px-3 pt-3 py-1 text-[12px] font-extrabold tracking-wider text-gray-300 uppercase border-t border-red-900/30">Cuentas CRM (4 Grupos)</div>
                        <a href="/modulo/asociados" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('asociados')}">▪️ G1: Asociados</a>
                        <a href="/modulo/aliados" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('aliados')}">▪️ G2: Aliados</a>
                        <a href="/modulo/egresados" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('egresados')}">▪️ G3: Egresados</a>
                        <a href="/modulo/estudiantes_crm" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('estudiantes_crm')}">▪️ G4: Estudiantes</a>

                        <div class="px-3 pt-3 py-1 text-[12px] font-extrabold tracking-wider text-gray-300 uppercase border-t border-red-900/30">Seguimiento Comercial</div>
                        <a href="/modulo/embudo_ventas" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('embudo_ventas')}">📈 Pipeline (10 Etapas)</a>
                        <a href="/modulo/pagos_crm" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('pagos_crm')}">💳 Gestión de Pagos</a>
                        <a href="/modulo/actividades" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('actividades')}">🗓️ Eventos y Actividades</a>
                        <a href="/modulo/casos" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('casos')}">🚨 Casos y Tickets SLA</a>
                    </div>
                </div>

            </div> 
            
            <div class="p-4 border-t border-red-900/50 mt-auto">
                <a href="/modulo/configuracion" class="w-full flex items-center gap-3 text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors {clase_menu('configuracion')}">
                    <span class="text-lg">⚙️</span> <span>Configuración</span>
                </a>
            </div>
        </div>

        <div class="flex-1 flex flex-col h-screen overflow-hidden bg-[#242424]">
            <div class="bg-[#1f1f1f] h-16 flex items-center justify-between px-8 border-b border-gray-800 shrink-0 shadow-md">
                <h1 class="text-lg font-semibold text-gray-200">Panel Central</h1>
                <div class="flex items-center gap-3">
                    <span class="text-sm text-gray-400">Ingeniero Administrador</span>
                    <div class="w-8 h-8 rounded-full bg-gray-600 border-2 border-red-800"></div>
                </div>
            </div>

            <div id="area-central" class="p-8 flex-1 overflow-y-auto flex flex-col items-center">
                {html_interno}
            </div>
        </div>

        <div id="modalEditarDinamico" class="hidden fixed inset-0 bg-black/80 z-50 flex justify-center items-center backdrop-blur-sm transition-opacity">
            <div class="bg-[#242424] w-full max-w-2xl rounded-2xl shadow-2xl border border-gray-700 overflow-hidden max-h-[90vh] flex flex-col">
                <div class="bg-[#a68a42] px-6 py-4 flex justify-between items-center shrink-0">
                    <h3 class="text-lg font-bold text-black">Editar Registro</h3>
                    <button onclick="cerrarModal('modalEditarDinamico')" class="text-black hover:text-gray-800 text-2xl leading-none">&times;</button>
                </div>
                <form id="formEditar" onsubmit="guardarEdicion(event)" class="flex-1 flex flex-col overflow-hidden">
                    <div id="contenedor-inputs-editar" class="p-6 overflow-y-auto flex-1 grid grid-cols-2 gap-4">
                        </div>
                    <div class="bg-[#1f1f1f] px-6 py-4 flex justify-end gap-3 border-t border-gray-800 shrink-0">
                        <button type="button" onclick="cerrarModal('modalEditarDinamico')" class="bg-transparent hover:bg-gray-800 border border-gray-600 text-gray-300 px-5 py-2 rounded-lg font-semibold transition-colors">Cancelar</button>
                        <button type="submit" class="bg-[#7b1113] hover:bg-red-800 text-white px-5 py-2 rounded-lg font-bold transition-colors shadow-md">Guardar Cambios</button>
                    </div>
                </form>
            </div>
        </div>
        
    </body>
    </html>
    """

@app.get("/", response_class=HTMLResponse)
async def pagina_home():
    formulario_html = """
    <div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-xl border border-gray-800 mt-10">
        <h2 class="text-2xl font-bold mb-2">Importar Registros (Excel)</h2>
        <p class="text-gray-400 mb-6 text-sm">Sube reportes masivos para alimentar el sistema o la suite del CRM.</p>
        
        <form action="/api/importar-excel/" onsubmit="procesarFormulario(event)" method="post" enctype="multipart/form-data" class="space-y-5">
            <div>
                <label class="block text-sm font-medium text-gray-300 mb-1">¿A qué módulo pertenece este Excel?</label>
                <select name="modulo" required class="w-full bg-[#333] border border-gray-600 rounded px-3 py-2.5 text-white mb-2">
                    <optgroup label="SISTEMA ORIGINAL">
                        <option value="APORTANTES">Aportantes (Modo JSON)</option>
                        <option value="EMPRESAS">Empresas (Modo JSON)</option>
                        <option value="CENTRO_ESTUDIOS">Centro de estudios (Modo JSON)</option>
                        <option value="TIPOS_APORTANTES">Tipos de aportantes (Modo JSON)</option>
                        <option value="ESPECIALIDADES">Especialidades (Modo JSON)</option>
                        <option value="ALUMNOS">Alumnos de Mantenimiento (Modo E-R)</option>
                        <option value="FACULTADES">Facultades (Modo JSON)</option>
                        <option value="ARTICULOS">Artículos (Modo JSON)</option>
                        <option value="MODALIDADES">Modalidades (Modo JSON)</option>
                        <option value="PREMIADOS_LISTA">Premiados (Modo JSON)</option>
                    </optgroup>
                    <optgroup label="NUEVA SUITE MARKETING (CRM)">
                        <option value="ASOCIADOS" class="text-yellow-400 font-bold">CRM - G1: Asociados</option>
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
    return generar_pantalla_sistema(contenido_central=formulario_html, menu_activo="carga")


@app.post("/api/importar-excel/", response_class=HTMLResponse)
async def procesar_archivo_excel(modulo: str = Form(...), archivo: UploadFile = File(...)):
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
        elif modulo == "ASOCIADOS":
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
        return HTMLResponse(content=generar_pantalla_sistema(contenido_central=boton_ir, alerta=alerta_exito, solo_contenido=True))
    
    except Exception as e:
        error_html = f'<div class="w-full max-w-4xl bg-red-900/40 border border-red-500 text-red-200 p-5 rounded-xl mb-4 shadow-lg"><h3 class="font-bold mb-1">Error</h3><p class="text-sm">{str(e)}</p></div>'
        return HTMLResponse(content=generar_pantalla_sistema(contenido_central="", alerta=error_html, solo_contenido=True))


@app.get("/modulo/{nombre_modulo}", response_class=HTMLResponse)
async def vista_crm_generica(nombre_modulo: str):
    titulo_limpio = nombre_modulo.replace("_", " ").title()
    filas_html = ""
    encabezados_html = ""
    
    if nombre_modulo.upper() == "ALUMNOS":
        alumnos = db_operations.get_alumnos_er()
        for al in alumnos:
            datos_alumno_json = json.dumps({
                "dni": al['dni'],
                "nombres": al['nombres'],
                "apellidos": al['apellidos'],
                "celular": al['celular'],
                "codigo_uni": al.get('codigo_uni', ''),
                "correo": al.get('correo', ''),
                "grado": al.get('grado', '')
            }, ensure_ascii=False).replace('"', '&quot;')
            filas_html += f"""
            <tr class="border-b border-gray-800 hover:bg-[#2a2a2a] transition-colors">
                <td class="p-3 text-sm text-gray-500">#{al['id_alumno']}</td>
                <td class="p-3 text-sm font-bold text-white">{al['dni']}</td>
                <td class="p-3 text-sm text-gray-300">{al['nombres']} {al['apellidos']}</td>
                <td class="p-3 text-sm text-blue-400">{al['nombre_facultad']}</td>
                <td class="p-3 text-sm text-gray-400">{al['nombre_carrera']}</td>
                <td class="p-3 text-sm text-gray-300">{al['celular']}</td>
                <td class="p-3 text-sm text-center flex justify-center gap-2">
                    <input type="hidden" id="json-dato-{al['id_alumno']}" value="{datos_alumno_json}">
                    <button onclick="abrirModalEditarAlumno({al['id_alumno']})" class="bg-blue-600/20 text-blue-400 border border-blue-500 hover:bg-blue-600 hover:text-white px-3 py-1 rounded text-xs transition">✏️ Editar</button>
                    <button onclick="eliminarAlumnoER({al['id_alumno']})" class="bg-red-600/20 text-red-400 hover:bg-red-600 hover:text-white px-3 py-1 rounded text-xs transition">🗑️ Eliminar</button>
                </td>
            </tr>"""
        encabezados_html = "<th>DNI</th><th>NOMBRES Y APELLIDOS</th><th>FACULTAD</th><th>CARRERA</th><th>CELULAR</th>"
        subtitulo = "Base de Datos Relacional conectada mediante Llaves Foráneas (JOIN)."
        
    elif nombre_modulo.upper() == "ASOCIADOS":
        asociados = db_operations.get_asociados_er()
        for row in asociados:
            datos_asociado_json = json.dumps({"dni": row['dni'], "nombres": row['nombres'], "apellidos": row['apellidos'], "facultad": row['facultad'], "status_pago": row['status_pago']}, ensure_ascii=False).replace('"', '&quot;')
            id_asoc = row.get('id_asociado', row.get('id_registro', 1))
            filas_html += f"""
            <tr class="border-b border-gray-800 hover:bg-[#2a2a2a]">
                <td class="p-3 text-sm text-gray-500">#{id_asoc}</td>
                <td class="p-3 text-sm">{row['dni']}</td>
                <td class="p-3 text-sm">{row['nombres']} {row['apellidos']}</td>
                <td class="p-3 text-sm text-yellow-400">{row['facultad']}</td>
                <td class="p-3 text-sm text-green-400">{row['status_pago']}</td>
                <td class="p-3 text-sm text-center flex justify-center gap-2">
                    <input type="hidden" id="json-dato-{id_asoc}" value="{datos_asociado_json}">
                    <button onclick="abrirModalEditar({id_asoc})" class="bg-blue-600/20 text-blue-400 border border-blue-500 hover:bg-blue-600 hover:text-white px-3 py-1 rounded text-xs transition">✏️ Editar</button>
                </td>
            </tr>"""
        encabezados_html = "<th>DNI</th><th>NOMBRES COMPLETOS</th><th>FACULTAD / EMPRESA</th><th>ESTADO DE PAGO</th>"
        subtitulo = "Grupo 1: Fundadores, Honorarios, Patrocinadores y Colaboradores estructurados."

    else:
        registros = db_operations.get_registros_genericos(nombre_modulo)
        try:
            if registros:
                datos_primer_registro = json.loads(registros[0]['datos_excel'])
                claves_todas = list(datos_primer_registro.keys())
                palabras_prioridad = ["NOMBRES", "APELLIDOS", "NOMBRE", "DNI", "CÓDIGO", "CELULAR", "CORREO", "FACULTAD", "CARRERA", "RUC", "EMPRESA"]
                claves_a_mostrar = []
                
                for prioridad in palabras_prioridad:
                    for clave in claves_todas:
                        if prioridad in clave.upper() and clave not in claves_a_mostrar:
                            claves_a_mostrar.append(clave)
                
                for clave in claves_todas:
                    if clave not in claves_a_mostrar and len(claves_a_mostrar) < 6:
                        claves_a_mostrar.append(clave)
                        
                claves_a_mostrar = claves_a_mostrar[:6]
                
                for clave in claves_a_mostrar:
                    encabezados_html += f'<th class="p-3 font-bold text-xs uppercase tracking-wider">{clave}</th>'
                
                for reg in registros:
                    datos = json.loads(reg['datos_excel'])
                    json_seguro = json.dumps(datos, ensure_ascii=False).replace("'", "&#39;").replace('"', '&quot;')
                    
                    filas_html += '<tr class="border-b border-gray-800 hover:bg-[#2a2a2a] transition-colors">'
                    filas_html += f'<td class="p-3 text-sm text-gray-500">#{reg["id_registro"]}</td>'
                    for clave in claves_a_mostrar:
                        valor = datos.get(clave, "")
                        filas_html += f'<td class="p-3 text-sm text-gray-200">{valor}</td>'
                    
                    filas_html += f"""
                    <td class="p-3 text-sm text-center flex justify-center gap-2">
                        <input type="hidden" id="json-dato-{reg['id_registro']}" value="{json_seguro}">
                        <button onclick="abrirModalEditar({reg['id_registro']})" class="bg-blue-600/20 text-blue-400 border border-blue-500 hover:bg-blue-600 px-3 py-1 rounded text-xs transition">✏️ Editar</button>
                        <button onclick="eliminarRegistro({reg['id_registro']})" class="bg-red-600/20 text-red-400 border border-red-500 hover:bg-red-600 px-3 py-1 rounded text-xs transition">🗑️ Eliminar</button>
                    </td>
                    </tr>"""
            else:
                filas_html = "<tr><td colspan='10' class='p-8 text-center text-gray-500'>No hay registros mapeados aquí.</td></tr>"
                
        except Exception as e:
            filas_html = f"<tr><td colspan='10' class='p-4 text-center text-red-500'>Error: {str(e)}</td></tr>"
        
        subtitulo = "Motor Dinámico Extensible (E-R / JSON)."

    html_crm = f"""
    <div class="w-full max-w-[95%] mb-6 mt-4 flex justify-between items-center">
        <div>
            <h2 class="text-2xl font-bold text-white uppercase tracking-wide">{titulo_limpio}</h2>
            <p class="text-gray-400 text-sm">{subtitulo}</p>
        </div>
        <a href="/" class="bg-[#7b1113] hover:bg-red-800 text-white px-5 py-2 rounded-lg text-sm font-bold shadow-md">📥 Cargar Datos</a>
    </div>

    <div class="w-full max-w-[95%] bg-[#1f1f1f] rounded-xl border border-gray-700 shadow-2xl overflow-hidden">
        <div class="overflow-x-auto">
            <table class="w-full text-left border-collapse whitespace-nowrap">
                <thead class="bg-[#a68a42] text-black">
                    <tr>
                        <th class="p-3 font-bold text-xs uppercase tracking-wider w-16">ID</th>
                        {encabezados_html}
                        <th class="p-3 font-bold text-xs uppercase tracking-wider text-center">Gestión</th>
                    </tr>
                </thead>
                <tbody>{filas_html}</tbody>
            </table>
        </div>
    </div>
    """
    return generar_pantalla_sistema(contenido_central=html_crm, menu_activo=nombre_modulo)


@app.post("/api/eliminar_alumno/{id_alumno}")
async def eliminar_alumno_er(id_alumno: int):
    resultado = db_operations.eliminar_alumno_bd(id_alumno)
    if resultado:
        return {"status": "success", "message": "Alumno eliminado del modelo Entidad-Relación."}
    return {"status": "error", "message": "Error de BD."}

@app.post("/api/editar_alumno/{id_alumno}")
async def guardar_edicion_alumno(id_alumno: int, request: Request):
    form_data = await request.form()
    resultado = db_operations.editar_alumno_er_bd(
        id_alumno=id_alumno,
        dni=form_data.get("dni", ""),
        nombres=form_data.get("nombres", ""),
        apellidos=form_data.get("apellidos", ""),
        celular=form_data.get("celular", ""),
        codigo_uni=form_data.get("codigo_uni", ""),
        correo=form_data.get("correo", ""),
        grado=form_data.get("grado", "")
    )
    if resultado:
        return {"status": "success", "message": "¡Datos del alumno actualizados!"}
    return {"status": "error", "message": "No se pudo actualizar el alumno."}

@app.post("/api/eliminar/{id_registro}")
async def eliminar_registro(id_registro: int):
    resultado = db_operations.eliminar_registro_bd(id_registro)
    if resultado:
        return {"status": "success", "message": "Registro eliminado con éxito."}
    return {"status": "error", "message": "Error de base de datos."}

@app.post("/api/editar/{id_registro}")
async def guardar_edicion(id_registro: int, request: Request):
    form_data = await request.form()
    nuevos_datos = dict(form_data)
    json_str = json.dumps(nuevos_datos, ensure_ascii=False)
    
    resultado = db_operations.editar_registro_bd(id_registro, json_str)
    if resultado:
        return {"status": "success", "message": "¡Cambios dinámicos guardados!"}
    return {"status": "error", "message": "Error al conectar."}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)