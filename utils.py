def generar_pantalla_sistema(contenido_central: str, alerta: str = "", menu_activo: str = "carga", solo_contenido: bool = False, nombre_usuario: str = "Usuario Invitado"):
    """
    Estructura base del sistema con menú lateral y diseño completo.
    """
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
            "mantenimiento": ["carga", "asociados", "alumnos", "tipos_aportantes", "aportantes", "especialidades", "centro_estudios", "centros_estudiantiles"],
            "premiados": ["becados", "facultades", "articulos", "modalidades", "premiados_lista"],
            "subvencionados": ["instituciones", "tipos_subv", "alumnos_subv"],
            "becas": ["empresas", "becas", "compromiso_pago", "cuentas"],
            "reportes": ["rep_aportantes", "rep_postulantes", "rep_becados", "rep_montos"],
            "marketing": [
                "campanas", "whatsapp", "cumpleanos", "plantillas_email", "listas_envio",
                "asociados_crm", "aliados", "egresados", "estudiantes_crm",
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

            function eliminarRegistro(id) {{
                if(confirm("¿Estás seguro de que deseas eliminar permanentemente este registro?")) {{
                    fetch(`/api/eliminar/${{id}}`, {{ method: 'POST' }})
                    .then(response => response.json())
                    .then(data => {{ alert(data.message); location.reload(); }})
                    .catch(error => alert("Error al eliminar: " + error));
                }}
            }}

            function cambiarPestaña(modalId, tabPrefix, tabIndex) {{
                const modal = document.getElementById(modalId);
                const tabs = modal.querySelectorAll('.tab-content');
                const btns = modal.querySelectorAll('.tab-btn');
                
                tabs.forEach(t => t.classList.add('hidden'));
                btns.forEach(b => {{
                    b.classList.remove('border-[#a68a42]', 'text-white');
                    b.classList.add('border-transparent', 'text-gray-400');
                }});
                
                modal.querySelector(`#${{tabPrefix}}-${{tabIndex}}`).classList.remove('hidden');
                const activeBtn = modal.querySelector(`#btn-${{tabPrefix}}-${{tabIndex}}`);
                if(activeBtn) {{
                    activeBtn.classList.remove('border-transparent', 'text-gray-400');
                    activeBtn.classList.add('border-[#a68a42]', 'text-white');
                }}
            }}

            function abrirModalNuevo() {{
                let data = {{}};
                const primerInput = document.querySelector('input[id^="json-dato-"]');
                if (primerInput) {{
                    const primerRegistro = JSON.parse(primerInput.value);
                    for (let key in primerRegistro) {{
                        if (!key.includes('id_') && key !== 'ID') {{
                            data[key] = '';
                        }}
                    }}
                }} else {{
                    data = {{"dni":"", "nombres":"", "apellidos":"", "celular":"", "correo":""}};
                }}

                let htmlGeneral = '';
                let htmlAcademico = '';
                let htmlAsociado = '';

                const keysAcademico = ['codigo', 'grado', 'facultad', 'especialidad', 'centro', 'carrera', 'universidad'];
                const keysAsociado = ['tipo', 'asociado', 'estado', 'condicion', 'membresia'];

                for (const key of Object.keys(data)) {{
                    const keyL = key.toLowerCase();
                    const inputHtml = `
                        <div class="mb-3">
                            <label class="block text-xs text-gray-400 mb-1 font-bold">${{key.toUpperCase()}}</label>
                            <input type="text" name="${{key}}" value="" class="w-full bg-[#141414] border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-[#a68a42]">
                        </div>
                    `;
            
                    if (keysAcademico.some(k => keyL.includes(k))) {{
                        htmlAcademico += inputHtml;
                    }} else if (keysAsociado.some(k => keyL.includes(k))) {{
                        htmlAsociado += inputHtml;
                    }} else {{
                        htmlGeneral += inputHtml;
                    }}
                }}

                document.getElementById('nuevo-tab-1').innerHTML = htmlGeneral;
                document.getElementById('nuevo-tab-2').innerHTML = htmlAcademico;
                document.getElementById('nuevo-tab-3').innerHTML = htmlAsociado;

                document.getElementById('btn-nuevo-tab-2').classList.toggle('hidden', htmlAcademico === '');
                document.getElementById('btn-nuevo-tab-3').classList.toggle('hidden', htmlAsociado === '');
                    
                const partesUrl = window.location.pathname.split('/');
                const nombreModulo = partesUrl[partesUrl.length - 1];
                
                document.getElementById('formNuevo').action = `/api/nuevo/${{nombreModulo}}`; 
                document.getElementById('modalNuevoRegistro').classList.remove('hidden');
                cambiarPestaña('modalNuevoRegistro', 'nuevo-tab', 1);
            }}

            function abrirModalEditar(id) {{
                const jsonStr = document.getElementById('json-dato-' + id).value;
                const data = JSON.parse(jsonStr);

                let htmlGeneral = '';
                let htmlAcademico = '';
                let htmlAsociado = '';

                const keysAcademico = ['codigo', 'grado', 'facultad', 'especialidad', 'centro', 'carrera', 'universidad'];
                const keysAsociado = ['tipo', 'asociado', 'estado', 'condicion', 'membresia'];

                for (const [key, value] of Object.entries(data)) {{
                    const keyL = key.toLowerCase();
                    const inputHtml = `
                        <div class="mb-3">
                            <label class="block text-xs text-gray-400 mb-1 font-bold">${{key.toUpperCase()}}</label>
                            <input type="text" name="${{key}}" value="${{value || ''}}" class="w-full bg-[#141414] border border-gray-600 rounded px-3 py-2 text-white text-sm focus:outline-none focus:border-[#a68a42]">
                        </div>
                    `;
                    
                    if (keysAcademico.some(k => keyL.includes(k))) {{
                        htmlAcademico += inputHtml;
                    }} else if (keysAsociado.some(k => keyL.includes(k))) {{
                        htmlAsociado += inputHtml;
                    }} else {{
                        htmlGeneral += inputHtml; 
                    }}
                }}

                document.getElementById('edit-tab-1').innerHTML = htmlGeneral;
                document.getElementById('edit-tab-2').innerHTML = htmlAcademico;
                document.getElementById('edit-tab-3').innerHTML = htmlAsociado;

                document.getElementById('btn-edit-tab-2').classList.toggle('hidden', htmlAcademico === '');
                document.getElementById('btn-edit-tab-3').classList.toggle('hidden', htmlAsociado === '');
                
                document.getElementById('formEditar').action = `/api/editar/${{id}}`;
                document.getElementById('modalEditarDinamico').classList.remove('hidden');
                cambiarPestaña('modalEditarDinamico', 'edit-tab', 1);
            }}

            // === NUEVAS FUNCIONES DE VISTA PREVIA Y PAGINACIÓN ===
            
            function abrirModalDNI(dni_numero) {{
                document.getElementById('modalDetalle').classList.remove('hidden');
                
                document.getElementById('mod-nombre').innerText = 'Cargando...';
                document.getElementById('mod-dni').innerText = 'Cargando...';
                document.getElementById('mod-correo').innerText = 'Cargando...';
                document.getElementById('mod-telefono').innerText = 'Cargando...';

                fetch('/api/ver-dni/' + dni_numero)
                    .then(respuesta => respuesta.json())
                    .then(datos => {{
                        document.getElementById('mod-nombre').innerText = datos.nombres;
                        document.getElementById('mod-dni').innerText = datos.dni;
                        document.getElementById('mod-correo').innerText = datos.correo;
                        document.getElementById('mod-telefono').innerText = datos.celular;
                    }})
                    .catch(error => console.error("Error al cargar:", error));
            }}

            let paginaActualGlobal = 1;
            let filasPorPaginaGlobal = 25;
            let filasTablaGlobal = [];

            document.addEventListener("DOMContentLoaded", () => {{
                filasTablaGlobal = document.querySelectorAll('.fila-tabla-paginada');
                if (filasTablaGlobal.length > 0) {{
                    mostrarPaginaGlobal(1);
                }}
            }});

            function cambiarFilasPorPagina(valor) {{
                filasPorPaginaGlobal = (valor === 'todos') ? filasTablaGlobal.length : parseInt(valor, 10);
                if (!filasPorPaginaGlobal || filasPorPaginaGlobal < 1) filasPorPaginaGlobal = filasTablaGlobal.length || 1;
                mostrarPaginaGlobal(1);
            }}

            function mostrarPaginaGlobal(numero) {{
                const totalPaginas = Math.max(1, Math.ceil(filasTablaGlobal.length / filasPorPaginaGlobal));
                if (numero < 1) numero = 1;
                if (numero > totalPaginas) numero = totalPaginas;

                paginaActualGlobal = numero;
                let inicio = (numero - 1) * filasPorPaginaGlobal;
                let fin = inicio + filasPorPaginaGlobal;

                filasTablaGlobal.forEach((fila, index) => {{
                    if (index >= inicio && index < fin) {{
                        fila.style.display = ''; 
                    }} else {{
                        fila.style.display = 'none'; 
                    }}
                }});
                renderizarBotonesGlobal();
            }}

            function renderizarBotonesGlobal() {{
                const totalRegistros = filasTablaGlobal.length;
                const totalPaginas = Math.max(1, Math.ceil(totalRegistros / filasPorPaginaGlobal));
                const contenedor = document.getElementById('controles-paginacion');
                const contador = document.getElementById('contador-paginacion');
                if(!contenedor) return;

                contenedor.innerHTML = '';

                if (contador) {{
                    const inicio = totalRegistros === 0 ? 0 : (paginaActualGlobal - 1) * filasPorPaginaGlobal + 1;
                    const fin = Math.min(paginaActualGlobal * filasPorPaginaGlobal, totalRegistros);
                    contador.innerText = `Mostrando ${{inicio}}-${{fin}} de ${{totalRegistros}}`;
                }}

                if (totalPaginas <= 1) return;

                const crearBoton = (texto, pagina, {{ activo = false, disabled = false, ancho = false }} = {{}}) => {{
                    let btn = document.createElement('button');
                    btn.innerText = texto;
                    btn.disabled = disabled;
                    const base = "shrink-0 py-1.5 rounded-lg mx-0.5 text-sm font-medium transition-colors " + (ancho ? "px-3" : "px-3 min-w-[2.25rem]");
                    if (activo) {{
                        btn.className = base + " bg-[#a68a42] text-black font-bold shadow";
                    }} else if (disabled) {{
                        btn.className = base + " bg-[#1a1a1a] border border-gray-800 text-gray-600 cursor-not-allowed";
                    }} else {{
                        btn.className = base + " bg-[#1f1f1f] border border-gray-600 text-gray-300 hover:bg-gray-700 hover:border-gray-500";
                    }}
                    if (!disabled && !activo) btn.onclick = () => mostrarPaginaGlobal(pagina);
                    return btn;
                }};

                const crearPuntos = () => {{
                    let span = document.createElement('span');
                    span.innerText = '···';
                    span.className = "shrink-0 text-gray-600 px-1 select-none text-sm";
                    return span;
                }};

                contenedor.appendChild(crearBoton('« Primera', 1, {{ disabled: paginaActualGlobal === 1, ancho: true }}));
                contenedor.appendChild(crearBoton('‹ Ant', paginaActualGlobal - 1, {{ disabled: paginaActualGlobal === 1, ancho: true }}));

                const delta = 2;
                let rango = [];
                for (let i = 1; i <= totalPaginas; i++) {{
                    if (i === 1 || i === totalPaginas || (i >= paginaActualGlobal - delta && i <= paginaActualGlobal + delta)) {{
                        rango.push(i);
                    }}
                }}

                let anterior = null;
                rango.forEach(i => {{
                    if (anterior !== null && i - anterior > 1) {{
                        contenedor.appendChild(crearPuntos());
                    }}
                    contenedor.appendChild(crearBoton(i, i, {{ activo: i === paginaActualGlobal }}));
                    anterior = i;
                }});

                contenedor.appendChild(crearBoton('Sig ›', paginaActualGlobal + 1, {{ disabled: paginaActualGlobal === totalPaginas, ancho: true }}));
                contenedor.appendChild(crearBoton('Última »', totalPaginas, {{ disabled: paginaActualGlobal === totalPaginas, ancho: true }}));
            }}
            // ========================================================

            function guardarEdicion(event) {{
                event.preventDefault();
                const form = event.target;
                fetch(form.action, {{ method: 'POST', body: new FormData(form) }})
                .then(response => response.json())
                .then(data => {{ 
                    if (data.message) {{
                        alert(data.message); 
                    }} else if (data.detail) {{
                        alert("Error de Servidor: " + JSON.stringify(data.detail));
                    }} else {{
                        alert("Respuesta inesperada: " + JSON.stringify(data));
                    }}
                    location.reload(); 
                }})
                .catch(error => alert("Error crítico al comunicarse con el servidor: " + error));
            }}

            function eliminarAlumnoER(id) {{
                if(confirm("¿Estás seguro de eliminar este alumno de la Base de Datos Relacional?")) {{
                    fetch(`/api/eliminar_alumno/${{id}}`, {{ method: 'POST' }})
                    .then(response => response.json())
                    .then(data => {{ alert(data.message); location.reload(); }})
                    .catch(error => alert("Error al eliminar: " + error));
                }}
            }}
            
            function abrirModalEditarAlumno(id) {{
                abrirModalEditar(id);
                document.getElementById('formEditar').action = `/api/editar_alumno/${{id}}`;
            }}
        </script>
        <style>
            .animate-fade-in {{ animation: fadeIn 0.4s ease-in-out; }}
            @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: translateY(0); }} }}
            ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
            ::-webkit-scrollbar-track {{ background: transparent; }}
            ::-webkit-scrollbar-thumb {{ background: #555; border-radius: 4px; }}
            ::-webkit-scrollbar-thumb:hover {{ background: #777; }}
            #controles-paginacion {{ scrollbar-width: thin; scrollbar-color: #555 transparent; }}
        </style>
    </head>
    <body class="bg-[#1a1a1a] text-white min-h-screen flex font-sans m-0 p-0 overflow-hidden">
        
        <!-- =================== MENÚ LATERAL =================== -->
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
                        <a href="/modulo/asociados" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('asociados')}">Asociados</a>
                        <a href="/modulo/alumnos" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('alumnos')}">Alumnos</a>
                        <a href="/modulo/tipos_aportantes" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('tipos_aportantes')}">Tipos de aportantes</a>
                        <a href="/modulo/aportantes" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('aportantes')}">Aportantes</a>
                        <a href="/modulo/especialidades" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('especialidades')}">Especialidades</a>
                        <a href="/modulo/centro_estudios" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('centro_estudios')}">Centro de estudios</a>
                        <a href="/modulo/centros_estudiantiles" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('centros_estudiantiles')}">Centros estudiantiles</a>
                    </div>
                </div>

                <div>
                    <button onclick="toggleMenu('premiados')" class="w-full flex justify-between items-center text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-lg">🏆</span> <span>Premiados</span></div>
                        <svg id="flecha-premiados" class="w-4 h-4 transform transition-transform duration-200 {pr_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-premiados" class="pl-11 pr-3 py-1 space-y-1 {pr_hidden}">
                        <a href="/modulo/becados" class="block py-2 px-3 rounded-lg text-sm transition-colors {clase_menu('becados')}">Becados</a>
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
                    <button onclick="toggleMenu('marketing')" class="w-full flex justify-between items-center text-red-200 font-semibold p-3 rounded-lg hover:bg-red-900/50 transition-colors">
                        <div class="flex items-center gap-3"><span class="text-lg">📢</span> <span>Marketing (CRM)</span></div>
                        <svg id="flecha-marketing" class="w-4 h-4 transform transition-transform duration-200 {mk_flecha}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>
                    </button>
                    <div id="menu-marketing" class="pl-6 pr-2 py-2 space-y-1.5 {mk_hidden} bg-black/10 rounded-lg border border-red-900/20">
                        <div class="px-3 py-1 text-[12px] font-extrabold tracking-wider text-gray-300 uppercase">Difusión</div>
                        <a href="/modulo/campanas" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('campanas')}">✉️ Campañas e-Mail</a>
                        <a href="/modulo/whatsapp" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('whatsapp')}">📱 Campañas WhatsApp</a>
                        <a href="/modulo/cumpleanos" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('cumpleanos')}">🎂 Cumpleaños</a>                        
                        <a href="/modulo/plantillas_email" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('plantillas_email')}">📄 Plantillas de e-Mail</a>
                        <a href="/modulo/listas_envio" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('listas_envio')}">👥 Listas de envío</a>
                        
                        <div class="px-3 pt-3 py-1 text-[12px] font-extrabold tracking-wider text-gray-300 uppercase border-t border-red-900/30">Integraciones</div>
                        <a href="/docs" target="_blank" class="block py-2 px-3 rounded text-sm transition-colors text-gray-400 hover:text-white hover:bg-white/5">🔌 API y Webhooks</a>

                        <div class="px-3 pt-3 py-1 text-[12px] font-extrabold tracking-wider text-gray-300 uppercase border-t border-red-900/30">Cuentas CRM (4 Grupos)</div>
                        <a href="/modulo/asociados_crm" class="block py-2 px-3 rounded text-sm transition-colors {clase_menu('asociados_crm')}">▪️ G1: Asociados</a>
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
        
        <!-- =================== PANEL CENTRAL =================== -->
        <div class="flex-1 flex flex-col h-screen overflow-hidden bg-[#242424]">
            <div class="bg-[#1f1f1f] h-16 flex items-center justify-between px-8 border-b border-gray-800 shrink-0 shadow-md">
                <h1 class="text-lg font-semibold text-gray-200">Panel Central</h1>
                <div class="flex items-center gap-3">
                    <span class="text-sm text-gray-400">{nombre_usuario}</span>
                    <div class="w-8 h-8 rounded-full bg-gray-600 border-2 border-red-800 flex items-center justify-center font-bold text-xs uppercase">
                        {nombre_usuario[0]}
                    </div>
                </div>
            </div>
            
            <div id="area-central" class="p-8 flex-1 overflow-y-auto flex flex-col items-center">
                {html_interno}
            </div>
        </div>

        <!-- =================== MODAL VISTA PREVIA =================== -->
        <div id="modalDetalle" class="hidden fixed inset-0 bg-black/80 z-[60] flex justify-center items-center backdrop-blur-sm transition-opacity">
            <div class="bg-[#1f2937] w-full max-w-md rounded-2xl shadow-2xl border border-[#374151] p-6 relative">
                <button onclick="cerrarModal('modalDetalle')" class="absolute top-4 right-4 text-gray-400 hover:text-white text-2xl leading-none">&times;</button>
                <h3 class="text-xl font-bold text-[#ef4444] border-b border-gray-700 pb-3 mb-4 text-center">Detalles del Contacto</h3>
                
                <div class="space-y-4 text-sm">
                    <p class="flex justify-between border-b border-gray-700/50 pb-2"><strong class="text-gray-400">Nombres:</strong> <span id="mod-nombre" class="text-white">Cargando...</span></p>
                    <p class="flex justify-between border-b border-gray-700/50 pb-2"><strong class="text-gray-400">DNI:</strong> <span id="mod-dni" class="text-white">Cargando...</span></p>
                    <p class="flex justify-between border-b border-gray-700/50 pb-2"><strong class="text-gray-400">Correo:</strong> <span id="mod-correo" class="text-white">Cargando...</span></p>
                    <p class="flex justify-between border-b border-gray-700/50 pb-2"><strong class="text-gray-400">Teléfono:</strong> <span id="mod-telefono" class="text-white">Cargando...</span></p>
                </div>
                
                <button onclick="cerrarModal('modalDetalle')" class="mt-6 w-full bg-[#dc2626] hover:bg-red-800 text-white py-2 rounded-lg font-bold transition-colors">
                    Cerrar
                </button>
            </div>
        </div>

        <!-- =================== MODAL EDITAR DINÁMICO =================== -->
        <div id="modalEditarDinamico" class="hidden fixed inset-0 bg-black/80 z-50 flex justify-center items-center backdrop-blur-sm transition-opacity">
            <div class="bg-[#242424] w-full max-w-4xl rounded-2xl shadow-2xl border border-gray-700 overflow-hidden max-h-[90vh] flex flex-col">
                <div class="bg-[#a68a42] px-6 py-4 flex justify-between items-center shrink-0">
                    <h3 class="text-lg font-bold text-black">Editar Registro</h3>
                    <button onclick="cerrarModal('modalEditarDinamico')" class="text-black hover:text-gray-800 text-2xl leading-none">&times;</button>
                </div>
                
                <div class="flex border-b border-gray-700 px-6 pt-4 bg-[#1f1f1f]">
                    <button type="button" id="btn-edit-tab-1" onclick="cambiarPestaña('modalEditarDinamico', 'edit-tab', 1)" class="tab-btn pb-2 px-4 border-b-2 border-[#a68a42] text-white font-semibold transition-colors focus:outline-none">General</button>
                    <!-- Las pestañas 2 y 3 se ocultan solas si no hay datos -->
                    <button type="button" id="btn-edit-tab-2" onclick="cambiarPestaña('modalEditarDinamico', 'edit-tab', 2)" class="tab-btn pb-2 px-4 border-b-2 border-transparent text-gray-400 hover:text-gray-200 font-semibold transition-colors focus:outline-none">Datos Académicos/Laborales</button>
                    <button type="button" id="btn-edit-tab-3" onclick="cambiarPestaña('modalEditarDinamico', 'edit-tab', 3)" class="tab-btn pb-2 px-4 border-b-2 border-transparent text-gray-400 hover:text-gray-200 font-semibold transition-colors focus:outline-none">Tipo de Asociado</button>
                </div>

                <form id="formEditar" onsubmit="guardarEdicion(event)" class="flex-1 flex flex-col overflow-hidden">
                    <div class="p-6 overflow-y-auto flex-1 relative">
                        <div id="edit-tab-1" class="tab-content grid grid-cols-3 gap-4"></div>
                        <div id="edit-tab-2" class="tab-content hidden grid grid-cols-3 gap-4"></div>
                        <div id="edit-tab-3" class="tab-content hidden grid grid-cols-3 gap-4"></div>
                    </div>
                    
                    <div class="bg-[#1f1f1f] px-6 py-4 flex justify-end gap-3 border-t border-gray-800 shrink-0">
                        <button type="button" onclick="cerrarModal('modalEditarDinamico')" class="bg-transparent hover:bg-gray-800 border border-gray-600 text-gray-300 px-5 py-2 rounded-lg font-semibold transition-colors">Cancelar</button>
                        <button type="submit" class="bg-[#7b1113] hover:bg-red-800 text-white px-5 py-2 rounded-lg font-bold transition-colors shadow-md">Guardar Cambios</button>
                    </div>
                </form>
            </div>
        </div>

        <!-- =================== MODAL NUEVO REGISTRO =================== -->
        <div id="modalNuevoRegistro" class="hidden fixed inset-0 bg-black/80 z-50 flex justify-center items-center backdrop-blur-sm transition-opacity">
            <div class="bg-[#242424] w-full max-w-4xl rounded-2xl shadow-2xl border border-gray-700 overflow-hidden max-h-[90vh] flex flex-col">
                <div class="bg-[#1a5b3a] px-6 py-4 flex justify-between items-center shrink-0">
                    <h3 class="text-lg font-bold text-white">Nuevo Registro</h3>
                    <button onclick="cerrarModal('modalNuevoRegistro')" class="text-white hover:text-gray-300 text-2xl leading-none">&times;</button>
                </div>
                
                <!-- Botonera de pestañas -->
                <div class="flex border-b border-gray-700 px-6 pt-4 bg-[#1f1f1f]">
                    <button type="button" id="btn-nuevo-tab-1" onclick="cambiarPestaña('modalNuevoRegistro', 'nuevo-tab', 1)" class="tab-btn pb-2 px-4 border-b-2 border-[#a68a42] text-white font-semibold transition-colors focus:outline-none">General</button>
                    <button type="button" id="btn-nuevo-tab-2" onclick="cambiarPestaña('modalNuevoRegistro', 'nuevo-tab', 2)" class="tab-btn pb-2 px-4 border-b-2 border-transparent text-gray-400 hover:text-gray-200 font-semibold transition-colors focus:outline-none">Datos Académicos/Laborales</button>
                    <button type="button" id="btn-nuevo-tab-3" onclick="cambiarPestaña('modalNuevoRegistro', 'nuevo-tab', 3)" class="tab-btn pb-2 px-4 border-b-2 border-transparent text-gray-400 hover:text-gray-200 font-semibold transition-colors focus:outline-none">Tipo de Asociado</button>
                </div>

                <form id="formNuevo" onsubmit="guardarEdicion(event)" class="flex-1 flex flex-col overflow-hidden">
                    <div class="p-6 overflow-y-auto flex-1 relative">
                        <div id="nuevo-tab-1" class="tab-content grid grid-cols-3 gap-4"></div>
                        <div id="nuevo-tab-2" class="tab-content hidden grid grid-cols-3 gap-4"></div>
                        <div id="nuevo-tab-3" class="tab-content hidden grid grid-cols-3 gap-4"></div>
                    </div>
                    
                    <div class="bg-[#1f1f1f] px-6 py-4 flex justify-end gap-3 border-t border-gray-800 shrink-0">
                        <button type="button" onclick="cerrarModal('modalNuevoRegistro')" class="bg-transparent hover:bg-gray-800 border border-gray-600 text-gray-300 px-5 py-2 rounded-lg font-semibold transition-colors">Cancelar</button>
                        <button type="submit" class="bg-[#1a5b3a] hover:bg-green-700 text-white px-5 py-2 rounded-lg font-bold transition-colors shadow-md">Crear Registro</button>
                    </div>
                </form>
            </div>
        </div>
        
    </body>
    </html>
    """
