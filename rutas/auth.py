from fastapi import APIRouter, Form, Request, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from utils import generar_pantalla_sistema  
from db_operations import validar_usuario_mysql, obtener_datos_persona_mysql

router = APIRouter()

def generar_pantalla_login(alerta: str = ""):
    return f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>Login - Patronato UNI</title>
        <script src="https://cdn.tailwindcss.com"></script>
    </head>
    <body class="bg-[#1a1a1a] flex items-center justify-center min-h-screen m-0 p-4 font-sans">
        
        <div class="flex w-full max-w-5xl rounded-2xl overflow-hidden bg-[#1f1f1f] shadow-2xl border border-gray-800">
            
            <div class="hidden md:flex md:w-1/2 bg-[#141414] p-10 items-center justify-center relative">
                <img src="/static/login_illustration.png" alt="Ilustración Sistema" class="w-full h-auto opacity-80" onerror="this.src='https://via.placeholder.com/500x400/1a1a1a/444444?text=Ilustración+Patronato'">
            </div>
            
            <div class="w-full md:w-1/2 p-10 lg:p-16 flex flex-col justify-center">
                <h2 class="text-3xl font-bold text-gray-100 mb-2">Bienvenido a ProUNI!</h2>
                <p class="text-gray-400 text-sm mb-8">Inicia sesión en tu cuenta</p>

                {alerta}

                <form action="/login" method="post" class="space-y-5">
                    <div>
                        <label class="block text-xs font-medium text-gray-300 mb-1">Usuario</label>
                        <input type="text" name="username" required class="w-full bg-transparent border border-gray-600 rounded px-3 py-2.5 text-white focus:outline-none focus:border-[#7b1113] transition-colors">
                    </div>
                    
                    <div>
                        <div class="flex justify-between items-center mb-1">
                            <label class="block text-xs font-medium text-gray-300">Contraseña</label>
                            <a href="#" class="text-[11px] text-red-500 hover:text-red-400 transition-colors">¿Olvidaste tu Contraseña?</a>
                        </div>
                        <div class="relative">
                           <input type="password" name="password" required class="w-full bg-transparent border border-gray-600 rounded px-3 py-2.5 text-white focus:outline-none focus:border-[#7b1113] transition-colors">
                        </div>
                    </div>
                    
                    <div class="flex items-center gap-2 pt-1 pb-2">
                        <input type="checkbox" id="recordarme" class="rounded bg-transparent border-gray-600 cursor-pointer">
                        <label for="recordarme" class="text-xs text-gray-400 cursor-pointer">Recordarme</label>
                    </div>
                    
                    <button type="submit" class="w-full bg-[#7b1113] hover:bg-red-800 text-white font-bold py-3 rounded-lg transition-colors shadow-lg">
                        Ingresar
                    </button>
                </form>
            </div>
        </div>
        
    </body>
    </html>
    """

def verificar_sesion(request: Request):
    usuario = request.cookies.get("usuario_logueado")
    if not usuario:
        raise HTTPException(status_code=status.HTTP_303_SEE_OTHER, headers={"Location": "/login"})
    return obtener_datos_persona_mysql(usuario)

@router.get("/login", response_class=HTMLResponse)
async def mostrar_login():
    """Muestra la pantalla de inicio de sesión (Petición GET)"""
    return HTMLResponse(content=generar_pantalla_login())

@router.post("/login")
async def procesar_login(username: str = Form(...), password: str = Form(...)):
    
    usuario_valido = validar_usuario_mysql(username, password)
    
    if usuario_valido:
        respuesta = RedirectResponse(url="/modulo/usuarios", status_code=303)
        respuesta.set_cookie(
            key="usuario_logueado", 
            value=username, 
            httponly=True, 
            path="/" 
        )
        return respuesta
    else:
        alerta_error = '<div class="bg-red-900/30 border border-red-500 text-red-300 text-sm p-3 rounded mb-4">Usuario o contraseña incorrectos.</div>'
        return HTMLResponse(content=generar_pantalla_login(alerta=alerta_error))

@router.get("/logout")
async def cerrar_sesion():
    """Borra la cookie y saca al usuario del sistema."""
    respuesta = RedirectResponse(url="/login", status_code=303)
    respuesta.delete_cookie("usuario_logueado", path="/") 
    return respuesta

@router.get("/modulo/usuarios", response_class=HTMLResponse)
async def vista_usuarios(nombre_real: str = Depends(verificar_sesion)):
    
    usuarios = [
        {"nombre": "Administrador SIB ProUNI", "correo": ""},
        {"nombre": "Andy Espinoza", "correo": "aespinoza.voluntario@patronatouni.org.pe"},
        {"nombre": "César Pongo Huamán", "correo": "cpongo@patronatouni.org.pe"}
    ]
    
    filas_html = ""
    for idx, user in enumerate(usuarios):
        nombre_js = user['nombre'].replace("'", "\\'")
        correo_js = user['correo'].replace("'", "\\'") if user['correo'] else "Sin correo"

        filas_html += f"""
        <tr class="border-b border-gray-800 hover:bg-white/5 transition-colors">
            <td class="px-3 py-3 text-sm text-gray-200">{user['nombre']}</td>
            <td class="px-3 py-3 text-sm text-gray-200">{user['correo']}</td>
            <td class="px-3 py-3 flex justify-end items-center gap-3 text-gray-400">
                <button title="Reenviar credenciales" onclick="reenviarCredenciales('{correo_js}')" class="hover:text-white transition-colors">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"></path></svg>
                </button>
                <button title="Permitir/Bloquear acceso" onclick="toggleAcceso(this)" class="text-[#2ecd71] hover:opacity-75 transition-opacity">
                    <svg class="w-5 h-5" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"></path></svg>
                </button>
                <button title="Vista previa" onclick="abrirModalVistaPrevia('{nombre_js}', '{correo_js}')" class="hover:text-white transition-colors">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>
                </button>
                <button title="Editar" onclick="abrirModalFormulario('EDITAR', '{nombre_js}', '{correo_js}')" class="hover:text-white transition-colors">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z"></path></svg>
                </button>
                <button title="Eliminar" onclick="confirmarEliminar('{nombre_js}')" class="hover:text-red-500 transition-colors">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M6 18L18 6M6 6l12 12"></path></svg>
                </button>
            </td>
        </tr>
        """

    tabla_completa = f"""
    <div class="w-full font-sans p-2">
        <div class="flex justify-between items-center border-t border-b border-gray-700 py-4 mb-6 mt-4">
            <h2 class="text-sm font-semibold text-gray-300 tracking-wide uppercase">ADMINISTRADORES</h2>
            <button title="Nuevo" onclick="abrirModalFormulario('NUEVO USUARIO', '', '')" class="text-gray-400 hover:text-white border border-gray-500 rounded p-0.5 transition-colors">
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 6v6m0 0v6m0-6h6m-6 0H6"></path></svg>
            </button>
        </div>
        <div class="mb-6 max-w-xs">
            <input type="text" placeholder="NOMBRE" class="w-full bg-[#333] border border-gray-700 px-3 py-1.5 text-sm text-gray-200 focus:outline-none focus:border-gray-500">
        </div>
        <div class="w-full overflow-hidden mb-10">
            <table class="w-full text-left border-collapse">
                <thead>
                    <tr class="bg-[#9c8038] text-white text-sm">
                        <th class="px-3 py-2.5 font-normal w-1/3 border-r border-[#b5984b]">Nombre</th>
                        <th class="px-3 py-2.5 font-normal w-1/3 border-r border-[#b5984b]">Correo</th>
                        <th class="px-3 py-2.5 font-normal w-1/3"></th>
                    </tr>
                </thead>
                <tbody>
                    {filas_html}
                </tbody>
            </table>
        </div>

        <div id="modalFormulario" class="fixed inset-0 bg-black bg-opacity-70 hidden items-center justify-center z-50">
            <div class="bg-white w-full max-w-xl shadow-2xl relative border border-gray-200 rounded-sm">
                <button onclick="cerrarModal('modalFormulario')" class="absolute top-3 right-3 text-gray-400 hover:text-gray-700">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M6 18L18 6M6 6l12 12"></path></svg>
                </button>
                <div class="p-8">
                    <h2 id="modalTitulo" class="text-center text-gray-800 tracking-widest text-sm mb-6 uppercase font-bold">EDITAR</h2>
                    <form class="space-y-5 text-sm text-gray-700">
                        <div>
                            <div class="bg-[#d4b97a] text-white px-3 py-1 mb-3 font-medium uppercase text-xs tracking-wider">Identificación</div>
                            <div class="px-2 space-y-3">
                                <div>
                                    <label class="block text-xs mb-1">NOMBRES Y APELLIDOS:</label>
                                    <input type="text" id="inputNombre" class="w-full border border-gray-300 px-2 py-1.5 focus:outline-none focus:border-gray-400">
                                </div>
                            </div>
                        </div>
                        <div>
                            <div class="bg-[#d4b97a] text-white px-3 py-1 mb-3 font-medium uppercase text-xs tracking-wider">Contacto</div>
                            <div class="px-2 space-y-3">
                                <div>
                                    <label class="block text-xs mb-1">CORREO:</label>
                                    <input type="email" id="inputCorreo" class="w-full border border-gray-300 px-2 py-1.5 focus:outline-none focus:border-gray-400">
                                </div>
                            </div>
                        </div>
                        <div>
                            <div class="bg-[#d4b97a] text-white px-3 py-1 mb-3 font-medium uppercase text-xs tracking-wider">Habilitado</div>
                            <div class="px-2 flex items-center gap-10">
                                <label class="text-xs uppercase">Inicio de sesión:</label>
                                <input type="checkbox" checked class="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500 cursor-pointer">
                            </div>
                        </div>
                    </form>
                </div>
                <div class="absolute -right-6 bottom-4 flex flex-col gap-3">
                    <button type="button" onclick="cerrarModal('modalFormulario'); alert('Cambios guardados con éxito');" class="w-12 h-12 bg-[#7b1113] rounded-full flex items-center justify-center text-white border-2 border-white shadow hover:bg-red-900 transition-colors" title="Guardar">
                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M5 13l4 4L19 7"></path></svg>
                    </button>
                    <button type="button" onclick="cerrarModal('modalFormulario')" class="w-12 h-12 bg-[#7b1113] rounded-full flex items-center justify-center text-white border-2 border-white shadow hover:bg-red-900 transition-colors" title="Cancelar">
                        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M6 18L18 6M6 6l12 12"></path></svg>
                    </button>
                </div>
            </div>
        </div>

        <div id="modalVistaPrevia" class="fixed inset-0 bg-black bg-opacity-70 hidden items-center justify-center z-50">
            <div class="bg-[#1f1f1f] border border-gray-600 w-full max-w-md shadow-2xl relative rounded-lg">
                <button onclick="cerrarModal('modalVistaPrevia')" class="absolute top-3 right-3 text-gray-400 hover:text-white">
                    <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M6 18L18 6M6 6l12 12"></path></svg>
                </button>
                <div class="p-8 text-gray-200">
                    <h2 class="text-center text-[#c8aa67] tracking-widest text-sm mb-6 uppercase font-bold">Detalle de Usuario</h2>
                    <div class="space-y-4">
                        <p><span class="text-gray-500 text-xs block">Nombre:</span> <span id="vpNombre" class="font-medium"></span></p>
                        <p><span class="text-gray-500 text-xs block">Correo:</span> <span id="vpCorreo" class="font-medium"></span></p>
                        <p><span class="text-gray-500 text-xs block">Estado:</span> <span class="text-green-500">Activo</span></p>
                    </div>
                </div>
            </div>
        </div>

        <script>
            function abrirModalFormulario(titulo, nombre, correo) {{
                document.getElementById('modalTitulo').innerText = titulo;
                document.getElementById('inputNombre').value = nombre;
                document.getElementById('inputCorreo').value = correo;
                const modal = document.getElementById('modalFormulario');
                modal.classList.remove('hidden');
                modal.classList.add('flex');
            }}
            
            function abrirModalVistaPrevia(nombre, correo) {{
                document.getElementById('vpNombre').innerText = nombre;
                document.getElementById('vpCorreo').innerText = correo;
                const modal = document.getElementById('modalVistaPrevia');
                modal.classList.remove('hidden');
                modal.classList.add('flex');
            }}

            function cerrarModal(idModal) {{
                const modal = document.getElementById(idModal);
                modal.classList.add('hidden');
                modal.classList.remove('flex');
            }}

            function reenviarCredenciales(correo) {{
                if(correo && correo !== 'Sin correo') {{
                    alert("Se han reenviado las credenciales exitosamente a: " + correo);
                }} else {{
                    alert("Este usuario no tiene un correo registrado.");
                }}
            }}

            function toggleAcceso(boton) {{
                if(boton.classList.contains('text-[#2ecd71]')) {{
                    boton.classList.remove('text-[#2ecd71]');
                    boton.classList.add('text-gray-600');
                    alert("Acceso revocado para este usuario.");
                }} else {{
                    boton.classList.remove('text-gray-600');
                    boton.classList.add('text-[#2ecd71]');
                    alert("Acceso permitido para este usuario.");
                }}
            }}

            function confirmarEliminar(nombre) {{
                if(confirm("¿Estás seguro de que deseas eliminar permanentemente al usuario: " + nombre + "?")) {{
                    alert("Usuario " + nombre + " eliminado correctamente.");
                }}
            }}
        </script>
    </div>
    """
    
    return HTMLResponse(content=generar_pantalla_sistema(
        contenido_central=tabla_completa, 
        menu_activo="usuarios",
        nombre_usuario=nombre_real 
    ))