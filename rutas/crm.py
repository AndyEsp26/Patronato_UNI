import json
import os
import datetime
import smtplib
import urllib.request
import urllib.error
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from fastapi import APIRouter, Depends, Form, Request, Cookie
from fastapi.responses import HTMLResponse, JSONResponse

import db_operations
from utils import generar_pantalla_sistema
from rutas.auth import generar_pantalla_login
from .auth import verificar_sesion
from db_operations import obtener_datos_dni  # Importas la función que acabamos de pegar

router = APIRouter()

# 1. Configuración de Correo (Nativo SMTP)
SMTP_SERVER = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
REMITENTE_PROUNI_NOMBRE = "Patronato UNI"

# 2. Configuración WhatsApp (Meta Oficial, sin intermediarios)
META_ACCESS_TOKEN = os.environ.get("META_ACCESS_TOKEN", "")
META_PHONE_ID = os.environ.get("META_PHONE_ID", "")

# 3. URL de tu Webhook Interno (A dónde avisará el sistema cuando envíe un correo)
WEBHOOK_NOTIFY_URL = os.environ.get("WEBHOOK_NOTIFY_URL", "")  # Ej: https://tu-otro-sistema.com/webhook


# =====================================================================
# ZONA DE PRUEBAS (SANDBOX) - SOLO PARA EL DESARROLLADOR
# =====================================================================
@router.get("/modulo/testing", response_class=HTMLResponse)
async def vista_testing_envios(nombre_real: str = Depends(verificar_sesion)):
    """Pantalla oculta para probar correos y WhatsApp individualmente."""
    formulario = f"""
    <div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-3xl border border-gray-800 mt-5">
        <h2 class="text-2xl font-bold mb-2 text-yellow-500">🧪 Laboratorio de Pruebas (Sandbox)</h2>
        <p class="text-gray-400 mb-6 text-sm">Prueba la conexión de tu servidor de correos y la API de Meta enviándote un mensaje a ti mismo.</p>

        <div class="grid grid-cols-2 gap-8">
            <!-- PRUEBA DE CORREO -->
            <form action="/api/test/correo" method="post" class="bg-[#141414] p-5 border border-gray-700 rounded-lg space-y-4">
                <h3 class="font-bold text-white mb-2">Prueba de Correo (SMTP)</h3>
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase mb-1">Tu correo personal</label>
                    <input type="email" name="email_prueba" placeholder="ejemplo@gmail.com" required class="w-full bg-[#1f1f1f] border border-gray-600 rounded px-3 py-2 text-white outline-none focus:border-yellow-500">
                </div>
                <button type="submit" class="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 rounded transition-colors">
                    ✉️ Enviar Correo de Prueba
                </button>
            </form>

            <!-- PRUEBA DE WHATSAPP -->
            <form action="/api/test/whatsapp" method="post" class="bg-[#141414] p-5 border border-gray-700 rounded-lg space-y-4">
                <h3 class="font-bold text-white mb-2">Prueba de WhatsApp (Meta)</h3>
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase mb-1">Tu número de celular</label>
                    <input type="text" name="celular_prueba" placeholder="999888777" required class="w-full bg-[#1f1f1f] border border-gray-600 rounded px-3 py-2 text-white outline-none focus:border-yellow-500">
                    <p class="text-[10px] text-gray-500 mt-1">Debe estar registrado en Meta si la app es de prueba.</p>
                </div>
                <button type="submit" class="w-full bg-green-600 hover:bg-green-700 text-white font-bold py-2 rounded transition-colors">
                    📱 Enviar WhatsApp de Prueba
                </button>
            </form>
        </div>
    </div>
    """
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=formulario, menu_activo="testing", nombre_usuario=nombre_real))


@router.post("/api/test/correo", response_class=HTMLResponse)
async def ejecutar_prueba_correo(email_prueba: str = Form(...), nombre_real: str = Depends(verificar_sesion)):
    asunto = "🧪 Prueba exitosa de CRM Patronato UNI"
    html = f"<h1>¡Funciona!</h1><p>Si estás leyendo esto, tu configuración SMTP en Python está perfecta. Este mensaje fue enviado a <b>{email_prueba}</b>.</p>"

    exito, detalle = _enviar_correo_smtp(destinatario=email_prueba, asunto=asunto, contenido_html=html)

    if exito:
        mensaje = f"✅ ¡ÉXITO! Revisa la bandeja de entrada de {email_prueba} (revisa también el Spam por si acaso)."
    else:
        mensaje = f"❌ ERROR SMTP: {detalle}<br><br><span class='text-sm text-gray-400'>Tip: Revisa tu contraseña de aplicación y el puerto (usualmente 587 o 465).</span>"

    contenido = f'<div class="bg-[#1f1f1f] p-8 rounded border border-gray-800 mt-5 text-center"><p class="text-lg text-white">{mensaje}</p><br><a href="/modulo/testing" class="bg-yellow-500 text-black px-4 py-2 rounded font-bold">Volver</a></div>'
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=contenido, menu_activo="testing", nombre_usuario=nombre_real))


@router.post("/api/test/whatsapp", response_class=HTMLResponse)
async def ejecutar_prueba_wsp(celular_prueba: str = Form(...), nombre_real: str = Depends(verificar_sesion)):
    # Meta siempre aprueba una plantilla llamada "hello_world" por defecto para que pruebes
    exito, detalle = _enviar_whatsapp_meta(numero_destino=celular_prueba, template_name="hello_world")

    if exito:
        mensaje = f"✅ ¡ÉXITO! Revisa el WhatsApp del número {celular_prueba}."
    else:
        mensaje = f"❌ ERROR META API: {detalle}<br><br><span class='text-sm text-gray-400'>Tip: Verifica que tu Token no haya expirado y que el número esté registrado en tu panel de Meta.</span>"

    contenido = f'<div class="bg-[#1f1f1f] p-8 rounded border border-gray-800 mt-5 text-center"><p class="text-lg text-white">{mensaje}</p><br><a href="/modulo/testing" class="bg-yellow-500 text-black px-4 py-2 rounded font-bold">Volver</a></div>'
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=contenido, menu_activo="testing", nombre_usuario=nombre_real))


GRUPOS_CRM = {
    "asociados":   {"emoji": "🤝", "label": "Asociados", "detalle": "Fundadores, Honorarios, Patrocinadores, Colaboradores"},
    "aliados":     {"emoji": "🏢", "label": "Aliados", "detalle": "Amigos, Estratégicos, Institucionales, Delegados de Promoción"},
    "egresados":   {"emoji": "🎓", "label": "Egresados", "detalle": "Prospectos con grado UNI, aún no asociados/aliados"},
    "estudiantes": {"emoji": "📚", "label": "Estudiantes", "detalle": "Base de talento activo, registro voluntario"},
}

PLANTILLAS_LOCALES = {
    "1": {"nombre": "Invitación Evento Anual", "asunto_sugerido": "¡Te invitamos al Evento Anual de ProUNI!"},
    "2": {"nombre": "Boletín Informativo Mensual", "asunto_sugerido": "Novedades y logros del mes - ProUNI"},
    "3": {"nombre": "Aviso de Renovación", "asunto_sugerido": "Importante: Renovación de Membresía"},
}

def _reemplazar_variables(texto: str, datos: dict) -> str:
    """Reemplaza {{clave}} por el valor real de cada destinatario."""
    if not texto: return ""
    resultado = texto
    for clave, valor in datos.items():
        resultado = resultado.replace("{{" + clave + "}}", str(valor) if valor else "")
    return resultado

def _disparar_webhook(evento: str, email: str, tags: list = []):
    """3) Webhooks: El sistema notifica a una URL externa que un evento ocurrió."""
    if not WEBHOOK_NOTIFY_URL:
        return

    payload = {
        "event": evento,
        "email": email,
        "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tags": tags
    }

    try:
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(WEBHOOK_NOTIFY_URL, data=data, headers={'Content-Type': 'application/json'}, method='POST')
        urllib.request.urlopen(req)
    except Exception as e:
        print(f"Error disparando webhook: {e}")

def _enviar_correo_smtp(destinatario, asunto, contenido_html, remitente_nombre=REMITENTE_PROUNI_NOMBRE, remitente_correo=None):
    """1) Send a transactional email (Vía Python SMTP Nativo)"""
    remitente_correo = remitente_correo or SMTP_USER
    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = asunto
        msg["From"] = f"{remitente_nombre} <{remitente_correo}>"
        msg["To"] = destinatario
        msg.attach(MIMEText(contenido_html, "html"))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_USER, destinatario, msg.as_string())

        _disparar_webhook("delivered", destinatario, tags=["crm_envio_masivo"])

        return True, "ok"
    except Exception as e:
        _disparar_webhook("error", destinatario, tags=["error_smtp"])
        return False, str(e)

def _enviar_whatsapp_meta(numero_destino, template_name="hello_world", variables=[]):
    """2) WhatsApp messages (Vía Meta API Directo usando urllib nativo)"""
    url = f"https://graph.facebook.com/v18.0/{META_PHONE_ID}/messages"

    numero_limpio = ''.join(filter(str.isdigit, str(numero_destino)))
    if len(numero_limpio) == 9:
        numero_limpio = f"51{numero_limpio}"

    payload_dict = {
        "messaging_product": "whatsapp",
        "to": numero_limpio,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": "en_US"}
        }
    }

    if variables:
        payload_dict["template"]["components"] = [{
            "type": "body",
            "parameters": [{"type": "text", "text": str(v)} for v in variables]
        }]

    data = json.dumps(payload_dict).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    req.add_header('Authorization', f'Bearer {META_ACCESS_TOKEN}')
    req.add_header('Content-Type', 'application/json')

    try:
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                _disparar_webhook("whatsapp_sent", numero_limpio)
                return True, "ok"
            return False, "Error desconocido en Meta"
    except urllib.error.HTTPError as e:
        error_info = e.read().decode()
        return False, f"HTTP {e.code}: {error_info}"
    except Exception as e:
        return False, str(e)

def _obtener_estadisticas_whatsapp(dias=30):
    """Get WhatsApp activity (Leemos directo de nuestra base de datos local)"""
    try:
        stats = [{"event": "sent", "date": "2024-01-01"}]
        return True, stats
    except Exception as e:
        return False, str(e)

@router.get("/modulo/plantillas_email", response_class=HTMLResponse)
async def vista_gestor_plantillas(nombre_real: str = Depends(verificar_sesion)):
    """
    Vista especializada para crear plantillas con Editor Visual (GrapesJS)
    y carga de archivos HTML locales.
    """
    formulario_creacion = f"""
    <link href="https://unpkg.com/grapesjs/dist/css/grapes.min.css" rel="stylesheet">
    <script src="https://unpkg.com/grapesjs"></script>
    <script src="https://unpkg.com/grapesjs-preset-newsletter"></script>

    <div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-6xl border border-gray-800 mt-5">
        <div class="flex justify-between items-center mb-6">
            <div>
                <h2 class="text-2xl font-bold text-white flex items-center gap-2">🎨 Creador Visual de Plantillas</h2>
                <p class="text-gray-400 text-sm">Arrastra elementos al lienzo o sube un archivo HTML existente.</p>
            </div>

            <div class="flex items-center gap-3">
                <label class="bg-gray-700 hover:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg shadow cursor-pointer flex items-center gap-2 transition-colors border border-gray-500">
                    📂 Subir Plantilla HTML
                    <input type="file" accept=".html" class="hidden" onchange="cargarArchivoHTML(event)">
                </label>

                <button type="button" onclick="guardarPlantillaVisual()" class="bg-[#7b1113] hover:bg-red-800 text-white font-bold py-3 px-8 rounded-lg shadow-lg flex items-center gap-2 transition-colors">
                    💾 Guardar Plantilla
                </button>
            </div>
        </div>

        <form id="form-plantilla" action="/api/plantillas/guardar" method="post" class="space-y-6">
            <div class="grid grid-cols-3 gap-4 bg-[#141414] p-4 rounded border border-gray-700">
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">Nombre Interno</label>
                    <input type="text" id="nombre_input" name="nombre" placeholder="Ej: Feliz Cumpleaños Asociados" required class="w-full bg-[#1f1f1f] border border-gray-600 rounded px-3 py-2 text-white outline-none focus:border-[#a68a42]">
                </div>
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">Tipo / Etiqueta</label>
                    <select id="tipo_input" name="tipo_etiqueta" class="w-full bg-[#1f1f1f] border border-gray-600 rounded px-3 py-2 text-white outline-none focus:border-[#a68a42]">
                        <option value="general">Campaña General</option>
                        <option value="cumpleanos">Cumpleaños Automático</option>
                        <option value="festividad">Festividad (Navidad, etc)</option>
                    </select>
                </div>
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">Asunto Predeterminado</label>
                    <input type="text" id="asunto_input" name="asunto" placeholder="¡Feliz Cumpleaños {{{{nombres}}}}!" required class="w-full bg-[#1f1f1f] border border-gray-600 rounded px-3 py-2 text-white outline-none focus:border-[#a68a42]">
                </div>
            </div>

            <textarea id="html_oculto" name="contenido_html" class="hidden"></textarea>
        </form>

        <div class="mt-6 border-2 border-gray-700 rounded-lg overflow-hidden" style="height: 600px;">
            <div id="gjs"></div>
        </div>
    </div>

    <style>
        .gjs-cv-canvas {{ background-color: #242424; }}
        .gjs-block {{ box-shadow: none; border: 1px solid #444; }}
    </style>

    <script>
        const editor = grapesjs.init({{
            container: '#gjs',
            height: '100%',
            fromElement: true,
            storageManager: false,
            plugins: ['gjs-preset-newsletter'],
            pluginsOpts: {{
                'gjs-preset-newsletter': {{
                    modalTitleImport: 'Pegar código HTML'
                }}
            }}
        }});

        function cargarArchivoHTML(event) {{
            const archivo = event.target.files[0];
            if (!archivo) return;

            const lector = new FileReader();
            lector.onload = function(e) {{
                const contenidoHTML = e.target.result;
                editor.setComponents(contenidoHTML);
                alert("¡Plantilla cargada correctamente! Ahora puedes editarla visualmente.");
            }};
            lector.readAsText(archivo);
        }}

        function guardarPlantillaVisual() {{
            const nombre = document.getElementById('nombre_input').value;
            const asunto = document.getElementById('asunto_input').value;

            if(!nombre || !asunto) {{
                alert("Por favor, llena el Nombre Interno y el Asunto antes de guardar.");
                return;
            }}

            const htmlLimpio = editor.runCommand('gjs-get-inlined-html');
            document.getElementById('html_oculto').value = htmlLimpio;
            document.getElementById('form-plantilla').submit();
        }}
    </script>
    """
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=formulario_creacion, menu_activo="plantillas_email", nombre_usuario=nombre_real))


@router.post("/api/contacts")
async def crear_actualizar_contacto_crm(request: Request):
    """
    Simula el endpoint POST /v3/contacts de Brevo.
    """
    try:
        payload = await request.json()
        email = payload.get("email")
        attributes = payload.get("attributes", {})
        update_enabled = payload.get("updateEnabled", False)

        if not email:
            return JSONResponse(status_code=400, content={"error": "El campo 'email' es obligatorio."})

        celular = attributes.get("SMS", "")
        nombres = attributes.get("FNAME", attributes.get("NOMBRES", ""))
        apellidos = attributes.get("LNAME", attributes.get("APELLIDOS", ""))

        return JSONResponse(status_code=201, content={"id": 1, "message": "Contacto guardado en el CRM local."})

    except Exception as e:
        return JSONResponse(status_code=400, content={"error": f"Error procesando el payload: {str(e)}"})

@router.get("/modulo/campanas", response_class=HTMLResponse)
async def vista_crear_campana(nombre_real: str = Depends(verificar_sesion)):
    plantillas_db = db_operations.obtener_todas_las_plantillas()
    opciones_plantillas = ""
    if plantillas_db:
        opciones_plantillas = "".join(
            f'<option value="{p["id_plantilla"]}">{p["nombre"]}</option>'
            for p in plantillas_db
        )

    grupos_html = "".join(f'<label class="cursor-pointer"><input type="radio" name="grupo_objetivo" value="{clave}" class="peer sr-only" {"required" if i == 0 else ""}><div class="p-4 bg-[#141414] border border-gray-600 rounded-lg peer-checked:border-[#a68a42] peer-checked:bg-[#a68a42]/10 transition-all text-center hover:bg-gray-800 h-full"><div class="text-2xl mb-1">{g["emoji"]}</div><div class="font-bold text-gray-200">{g["label"]}</div><div class="text-xs text-gray-500">{g["detalle"]}</div></div></label>' for i, (clave, g) in enumerate(GRUPOS_CRM.items()))

    formulario = f"""
    <div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-4xl border border-gray-800 mt-5">
        <h2 class="text-2xl font-bold mb-2 text-white">Lanzador de Campañas Email (SMTP Nativo)</h2>
        <p class="text-gray-400 mb-6 text-sm">
            Envío directo por tu servidor de correos.
            Usa <code>{{{{nombres}}}}</code> para personalizar.
        </p>

        <form action="/modulo/campanas/enviar" method="post" class="space-y-6">

            <div class="grid grid-cols-3 gap-4 bg-[#141414] p-4 rounded border border-gray-700">
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">De: (Nombre)</label>
                    <input type="text" name="remitente_nombre" value="{REMITENTE_PROUNI_NOMBRE}" required class="w-full bg-[#1f1f1f] border border-gray-600 rounded px-3 py-2 text-white outline-none">
                </div>
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">De: (Correo)</label>
                    <input type="email" name="remitente_correo" value="{SMTP_USER}" required class="w-full bg-[#1f1f1f] border border-gray-600 rounded px-3 py-2 text-white outline-none">
                </div>
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">Asunto</label>
                    <input type="text" name="asunto" placeholder="¡Hola {{{{nombres}}}}!" required class="w-full bg-[#1f1f1f] border border-gray-600 rounded px-3 py-2 text-white outline-none">
                </div>
            </div>

            <div>
                <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">Público Objetivo</label>
                <div class="grid grid-cols-4 gap-3">
                    {grupos_html}
                </div>
            </div>

            <div>
                <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">Plantilla (opcional)</label>
                <select name="plantilla_id" class="w-full bg-[#141414] border border-gray-600 rounded px-3 py-2 text-white">
                    <option value="">-- Redactar desde cero --</option>
                    {opciones_plantillas}
                </select>
            </div>

            <div>
                <label class="block text-xs font-bold text-[#a68a42] uppercase tracking-wide mb-2">Contenido HTML</label>
                <textarea name="contenido_html" rows="8" required class="w-full bg-[#141414] border border-[#a68a42] rounded px-3 py-2 text-white outline-none font-mono text-sm" placeholder="<h1>Hola {{{{nombres}}}}</h1>"></textarea>
            </div>

            <div class="pt-4 border-t border-gray-800 flex justify-between items-center gap-3">
                <a href="/modulo/whatsapp" class="bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-lg font-semibold transition-colors">📱 Ir a WhatsApp</a>
                <div class="flex gap-3">
                    <button type="submit" class="bg-[#7b1113] hover:bg-red-800 text-white font-bold py-3 px-8 rounded-lg shadow-lg flex items-center gap-2">🚀 Disparar Email</button>
                </div>
            </div>
        </form>
    </div>
    """
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=formulario, menu_activo="campanas", nombre_usuario=nombre_real))


@router.post("/modulo/campanas/enviar", response_class=HTMLResponse)
async def procesar_envio_campana_local(
    remitente_nombre: str = Form(...), remitente_correo: str = Form(...), asunto: str = Form(...),
    grupo_objetivo: str = Form(...), contenido_html: str = Form(""), plantilla_id: str = Form(""),
    nombre_real: str = Depends(verificar_sesion)
):
    destinatarios = db_operations.get_correos_por_grupo(grupo_objetivo)
    if not destinatarios:
        return HTMLResponse("❌ No hay destinatarios.")

    if not contenido_html.strip() and plantilla_id:
        plantilla = db_operations.obtener_plantilla_por_id(plantilla_id)
        if plantilla:
            contenido_html = plantilla["contenido_html"]
            asunto = plantilla.get("asunto", asunto)

    enviados_ok = 0
    errores = []
    for dest in destinatarios:
        asunto_final = _reemplazar_variables(asunto, dest)
        html_final = _reemplazar_variables(contenido_html, dest)
        exito, detalle = _enviar_correo_smtp(dest["correo"], asunto_final, html_final, remitente_nombre, remitente_correo)
        if exito:
            enviados_ok += 1
        else:
            errores.append(f"{dest['correo']}: {detalle}")

    mensaje = f"✅ Campaña enviada a {enviados_ok}/{len(destinatarios)} destinatarios." if enviados_ok > 0 else f"❌ Ningún correo se envió. Errores: {errores[:3]}"

    contenido = f'<div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-2xl border border-gray-800 mt-5 text-center"><p class="text-lg text-white">{mensaje}</p><a href="/modulo/campanas" class="inline-block mt-6 bg-[#a68a42] text-black px-6 py-2 rounded-lg font-bold">Volver</a></div>'
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=contenido, menu_activo="campanas", nombre_usuario=nombre_real))


@router.get("/modulo/whatsapp", response_class=HTMLResponse)
async def vista_crear_campana_whatsapp(nombre_real: str = Depends(verificar_sesion)):
    grupos_html = "".join(f'<label class="cursor-pointer"><input type="radio" name="grupo_objetivo" value="{clave}" class="peer sr-only" {"required" if i == 0 else ""}><div class="p-4 bg-[#141414] border border-gray-600 rounded-lg peer-checked:border-green-500 peer-checked:bg-green-500/10 transition-all text-center hover:bg-gray-800 h-full"><div class="text-2xl mb-1">{g["emoji"]}</div><div class="font-bold text-gray-200">{g["label"]}</div></div></label>' for i, (clave, g) in enumerate(GRUPOS_CRM.items()))

    formulario = f"""
    <div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-4xl border border-gray-800 mt-5">
        <h2 class="text-2xl font-bold mb-2 text-green-500">Campañas WhatsApp (Nativo Meta)</h2>
        <p class="text-gray-400 mb-6 text-sm">Usa el nombre de tu plantilla aprobada en Facebook y las variables separadas por comas.</p>

        <form action="/modulo/whatsapp/enviar" method="post" class="space-y-6">
            <div><label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">Público Objetivo</label><div class="grid grid-cols-4 gap-3">{grupos_html}</div></div>
            <div class="grid grid-cols-2 gap-4">
                <div>
                    <label class="block text-xs font-bold text-gray-400 uppercase tracking-wide mb-2">Nombre de Plantilla en Meta</label>
                    <input type="text" name="template_name" placeholder="Ej: recordatorio_pago_v1" required class="w-full bg-[#141414] border border-gray-600 rounded px-3 py-2 text-white outline-none">
                </div>
            </div>
            <div>
                 <label class="block text-xs font-bold text-green-500 uppercase tracking-wide mb-2">Variables Dinámicas (Opcional, separadas por coma)</label>
                 <input type="text" name="variables_input" placeholder="nombres, status_pago" class="w-full bg-[#141414] border border-green-500 rounded px-3 py-2 text-white outline-none">
                 <p class="text-xs text-gray-500 mt-1">Escribe los nombres de las columnas de tu BD, ej: nombres, correo, dni.</p>
            </div>
            <div class="pt-4 border-t border-gray-800 flex justify-end gap-3">
                <button type="submit" class="bg-green-600 hover:bg-green-700 text-white font-bold py-3 px-8 rounded-lg shadow-lg">📱 Disparar WhatsApp</button>
            </div>
        </form>
    </div>
    """
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=formulario, menu_activo="whatsapp", nombre_usuario=nombre_real))

@router.post("/modulo/whatsapp/enviar", response_class=HTMLResponse)
async def procesar_envio_whatsapp(grupo_objetivo: str = Form(...), template_name: str = Form(...), variables_input: str = Form(""), nombre_real: str = Depends(verificar_sesion)):
    destinatarios = db_operations.get_correos_por_grupo(grupo_objetivo)
    enviados_ok = 0
    errores = []

    lista_vars = [v.strip() for v in variables_input.split(',')] if variables_input else []

    for dest in destinatarios:
        celular = dest.get("celular") or dest.get("telefono")
        if not celular:
            continue

        variables_reales = [str(dest.get(var, "")) for var in lista_vars]

        exito, detalle = _enviar_whatsapp_meta(celular, template_name, variables_reales)
        if exito:
            enviados_ok += 1
        else:
            errores.append(f"{celular}: {detalle}")

    mensaje = f"✅ WhatsApp enviado a {enviados_ok} personas." if enviados_ok > 0 else f"❌ Ningún mensaje enviado. Errores: {errores[:3]}"
    contenido = f'<div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-2xl border border-gray-800 mt-5 text-center"><p class="text-lg text-white">{mensaje}</p><a href="/modulo/whatsapp" class="inline-block mt-6 bg-green-600 text-white px-6 py-2 rounded-lg font-bold">Volver</a></div>'
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=contenido, menu_activo="whatsapp", nombre_usuario=nombre_real))


@router.get("/modulo/cumpleanos", response_class=HTMLResponse)
async def vista_cumpleanos_hoy(nombre_real: str = Depends(verificar_sesion)):
    cumpleaneros = db_operations.obtener_cumpleaneros_hoy()

    if cumpleaneros:
        filas = "".join(
            f"""<tr class="border-b border-gray-800">
                    <td class="p-3 text-sm text-white">{c['nombres']}</td>
                    <td class="p-3 text-sm text-gray-400">{c['correo']}</td>
                </tr>"""
            for c in cumpleaneros
        )
    else:
        filas = "<tr><td colspan='2' class='p-6 text-center text-gray-500'>Nadie cumple años hoy.</td></tr>"

    contenido = f"""
    <div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-2xl border border-gray-800 mt-5">
        <h2 class="text-2xl font-bold mb-1 text-white">🎂 Cumpleaños de Hoy</h2>
        <p class="text-gray-400 mb-6 text-sm">{len(cumpleaneros)} asociado(s) cumplen años hoy ({datetime.date.today().strftime('%d/%m/%Y')}).</p>
        <table class="w-full text-left mb-6">
            <thead><tr class="text-xs uppercase text-gray-500"><th class="p-3">Nombre</th><th class="p-3">Correo</th></tr></thead>
            <tbody>{filas}</tbody>
        </table>
        <form action="/modulo/cumpleanos/disparar" method="post">
            <button type="submit" {"disabled" if not cumpleaneros else ""}
                class="w-full bg-[#7b1113] hover:bg-red-800 disabled:opacity-40 disabled:cursor-not-allowed text-white font-bold py-3 rounded-lg transition-colors">
                🚀 Enviar saludos ahora ({len(cumpleaneros)})
            </button>
        </form>
    </div>
    """
    return HTMLResponse(content=generar_pantalla_sistema(
        contenido_central=contenido, menu_activo="cumpleanos", nombre_usuario=nombre_real
    ))


@router.post("/modulo/cumpleanos/disparar")
async def disparar_cumpleanos_manual():
    resultado = automatizar_cumpleanos_asociados()
    return JSONResponse(content=resultado)

def automatizar_cumpleanos_asociados():
    cumpleaneros = db_operations.obtener_cumpleaneros_hoy()

    if not cumpleaneros:
        return {
            "status": "ok",
            "enviados": 0,
            "message": "Nadie cumple años hoy."
        }

    plantilla_oficial = db_operations.obtener_plantilla_cumpleanos()

    enviados_ok = 0
    errores = []

    for c in cumpleaneros:
        if plantilla_oficial:
            html_base = plantilla_oficial["contenido_html"]
            asunto = plantilla_oficial["asunto"]
        else:
            html_base = """
            <html>
            <body style="background-color:#1a1a1a;color:#fff;font-family:sans-serif;text-align:center;padding:40px;">
                <div style="max-width:600px;margin:auto;background-color:#1f1f1f;border:1px solid #a68a42;border-radius:15px;padding:30px;">
                    <h1 style="color:#a68a42;">¡Feliz Cumpleaños, {{nombres}}!</h1>
                    <p style="color:#ccc;font-size:16px;line-height:1.6;">
                        En este día tan especial, el <b>Patronato UNI</b> te envía un afectuoso saludo y agradece
                        enormemente tu constante apoyo como Asociado.
                        ¡Que pases un excelente día!
                    </p>
                    <br>
                    <span style="color:#7b1113;font-weight:bold;font-size:18px;">
                        ProUNI
                    </span>
                </div>
            </body>
            </html>
            """
            asunto = "¡Feliz Cumpleaños! Te desea el Patronato UNI"

        html_final = _reemplazar_variables(html_base, c)

        exito, detalle = _enviar_correo_smtp(
            c["correo"],
            asunto,
            html_final
        )

        if exito:
            enviados_ok += 1
        else:
            errores.append(f"{c['correo']}: {detalle}")

    if enviados_ok > 0:
        db_operations.registrar_envio_cumpleanos(cumpleaneros)

        return {
            "status": "success",
            "enviados": enviados_ok,
            "message": f"{enviados_ok} saludo(s) de cumpleaños enviados con éxito."
            + (f" {len(errores)} fallaron." if errores else "")
        }

    return {
        "status": "error",
        "enviados": 0,
        "message": f"Ningún envío exitoso. Errores: {errores[:3]}"
    }

@router.post("/api/plantillas/guardar", response_class=HTMLResponse)
async def guardar_plantilla_api(
    nombre: str = Form(...),
    tipo_etiqueta: str = Form(...),
    asunto: str = Form(...),
    contenido_html: str = Form(...)
):
    exito = db_operations.guardar_plantilla(nombre, tipo_etiqueta, asunto, contenido_html)

    if exito:
        mensaje = f"✅ Plantilla '{nombre}' guardada con éxito."
    else:
        mensaje = "❌ Hubo un error al guardar la plantilla en la base de datos."

    contenido = f"""
    <div class="bg-[#1f1f1f] p-8 rounded-2xl shadow-xl w-full max-w-2xl border border-gray-800 mt-5 text-center">
        <p class="text-lg text-white">{mensaje}</p>
        <a href="/modulo/plantillas_email" class="inline-block mt-6 bg-[#a68a42] text-black px-6 py-2 rounded-lg font-bold">Volver a Plantillas</a>
    </div>
    """
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=contenido, menu_activo="plantillas_email"))


@router.get("/modulo/embudo_ventas", response_class=HTMLResponse)
async def vista_pipeline_crm(nombre_real: str = Depends(verificar_sesion)):

    etapas = [
        "1. Contacto inicial", "2. Propuesta enviada", "3. Negociación / Eval.",
        "4. Cierre / Adhesión", "5. Activo - Al día", "6. En riesgo",
        "7. Rec. Temprana", "8. Rec. Intensiva", "9. Reactivación", "10. Baja definitiva"
    ]

    contactos = []

    columnas_html = ""
    for i, nombre_etapa in enumerate(etapas, start=1):
        tarjetas_html = ""
        contactos_etapa = [c for c in contactos if c.get("etapa_pipeline") == i]

        for c in contactos_etapa:
            grupo_color = "text-blue-400" if c['grupo'] == 'ESTUDIANTES' else "text-yellow-400"
            tarjetas_html += f"""
            <div class="bg-[#242424] p-3 rounded-lg border border-gray-700 shadow-sm cursor-grab active:cursor-grabbing mb-3 hover:border-[#a68a42] transition-colors"
                 draggable="true" ondragstart="drag(event, {c['id_contacto']})">
                <div class="text-xs font-bold {grupo_color} mb-1">{c['grupo']}</div>
                <div class="text-sm text-white font-semibold truncate">{c['nombres']} {c['apellidos']}</div>
                <div class="text-xs text-gray-500 mt-2 flex justify-between">
                    <span>{c['responsable_asignado']}</span>
                    <span>{c.get('nivel_compromiso', '')}</span>
                </div>
            </div>
            """

        columnas_html += f"""
        <div class="flex flex-col flex-shrink-0 w-72 bg-[#141414] rounded-xl border border-gray-800 overflow-hidden h-[75vh]">
            <div class="bg-[#1f1f1f] p-3 border-b border-gray-800 flex justify-between items-center shrink-0">
                <h3 class="text-xs font-bold text-gray-300 uppercase tracking-wider">{nombre_etapa}</h3>
                <span class="bg-[#333] text-gray-400 text-xs px-2 py-0.5 rounded-full">{len(contactos_etapa)}</span>
            </div>
            <div class="p-3 flex-1 overflow-y-auto" ondrop="drop(event, {i})" ondragover="allowDrop(event)">
                {tarjetas_html}
            </div>
        </div>
        """

    html_kanban = f"""
    <div class="w-full h-full flex flex-col mt-2">
        <div class="mb-4 flex justify-between items-center w-full px-2">
            <div>
                <h2 class="text-2xl font-bold text-white uppercase tracking-wide">Embudo de Ventas (Pipeline)</h2>
                <p class="text-gray-400 text-sm">Arrastra los contactos para cambiar su etapa en el CRM.</p>
            </div>
        </div>
        <div class="flex gap-4 overflow-x-auto pb-4 w-full flex-1 items-start snap-x">
            {columnas_html}
        </div>
    </div>

    <script>
        function allowDrop(ev) {{ ev.preventDefault(); }}
        function drag(ev, idContacto) {{ ev.dataTransfer.setData("id_contacto", idContacto); }}
        function drop(ev, nuevaEtapa) {{
            ev.preventDefault();
            var idContacto = ev.dataTransfer.getData("id_contacto");

            fetch(`/api/pipeline/mover/${{idContacto}}`, {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ "nueva_etapa": nuevaEtapa }})
            }})
            .then(res => res.json())
            .then(data => {{ if(data.status === 'success') location.reload(); else alert("Error al mover."); }});
        }}
    </script>
    """
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=html_kanban, menu_activo="embudo_ventas", nombre_usuario=nombre_real))


@router.get("/modulo/{nombre_modulo}", response_class=HTMLResponse)
async def vista_crm_generica(nombre_modulo: str, nombre_real: str = Depends(verificar_sesion)):

    titulo_limpio = nombre_modulo.replace("_", " ").title()
    filas_html = ""
    encabezados_html = ""
    subtitulo = ""

    modulo_limpio = nombre_modulo.upper()

    if modulo_limpio in ["ASOCIADOS_CRM", "ALIADOS", "EGRESADOS", "ESTUDIANTES_CRM"]:

        map_grupos = {
            "ASOCIADOS_CRM": "ASOCIADOS",
            "ALIADOS": "ALIADOS",
            "EGRESADOS": "EGRESADOS",
            "ESTUDIANTES_CRM": "ESTUDIANTES"
        }
        grupo_bd = map_grupos[modulo_limpio]

        conexion = db_operations.obtener_conexion()
        if conexion:
            cursor = conexion.cursor(dictionary=True)
            cursor.execute(f"SELECT * FROM crm_contactos WHERE grupo_crm = '{grupo_bd}' ORDER BY id_contacto DESC")
            contactos = cursor.fetchall()

            encabezados_html = "<th>DNI</th><th>NOMBRES COMPLETOS</th><th>CORREO PRINCIPAL</th><th>CELULAR</th><th>PIPELINE</th>"
            subtitulo = f"Base de datos relacional de {titulo_limpio}"

            for c in contactos:
                id_cont = c['id_contacto']
                datos_json = json.dumps(c, default=str, ensure_ascii=False).replace('"', '&quot;')
                etapa = c.get('etapa_pipeline', 1)

                filas_html += f"""
                <tr class="fila-tabla-paginada border-b border-gray-700 hover:bg-gray-700 transition-colors">
                    <td class="p-3 text-sm text-gray-500">#{id_cont}</td>
                    <td class="p-3 text-sm font-bold text-white">{c.get('dni', '')}</td>
                    <td class="p-3 text-sm text-gray-300">{c.get('nombres', '')} {c.get('apellidos', '')}</td>
                    <td class="p-3 text-sm text-blue-400">{c.get('correo_principal', '')}</td>
                    <td class="p-3 text-sm text-gray-400">{c.get('celular', '')}</td>
                    <td class="p-3 text-sm text-yellow-500 font-bold">Fase {etapa}</td>
                    <td class="p-3 text-sm text-center flex justify-center gap-2">
                        <input type="hidden" id="json-dato-{id_cont}" value="{datos_json}">
                        <button onclick="abrirModalDNI('{c.get('dni', '')}')" class="bg-gray-600 hover:bg-gray-500 px-3 py-1 rounded text-white" title="Vista Previa">🔍</button>
                        <button onclick="abrirModalEditar({id_cont})" class="bg-blue-600/20 text-blue-400 border border-blue-500 hover:bg-blue-600 hover:text-white px-3 py-1 rounded text-xs transition">✏️ Perfil Completo</button>
                    </td>
                </tr>"""

            cursor.close()
            conexion.close()


    elif modulo_limpio == "ALUMNOS":
        alumnos = db_operations.get_alumnos_er()
        encabezados_html = "<th>DNI</th><th>NOMBRES Y APELLIDOS</th><th>FACULTAD</th><th>CARRERA</th><th>CELULAR</th>"
        for al in alumnos:
            datos_alumno_json = json.dumps({
                "dni": al['dni'], "nombres": al['nombres'], "apellidos": al['apellidos'],
                "celular": al['celular'], "codigo_uni": al.get('codigo_uni', ''),
                "correo": al.get('correo', ''), "grado": al.get('grado', '')
            }, ensure_ascii=False).replace('"', '&quot;')
            filas_html += f"""
            <tr class="fila-tabla-paginada border-b border-gray-700 hover:bg-gray-700 transition-colors">
                <td class="p-3 text-sm text-gray-500">#{al['id_alumno']}</td>
                <td class="p-3 text-sm font-bold text-white">{al['dni']}</td>
                <td class="p-3 text-sm text-gray-300">{al['nombres']} {al['apellidos']}</td>
                <td class="p-3 text-sm text-blue-400">{al['nombre_facultad']}</td>
                <td class="p-3 text-sm text-gray-400">{al['nombre_carrera']}</td>
                <td class="p-3 text-sm text-gray-300">{al['celular']}</td>
                <td class="p-3 text-sm text-center flex justify-center gap-2">
                    <input type="hidden" id="json-dato-{al['id_alumno']}" value="{datos_alumno_json}">
                    <button onclick="abrirModalDNI('{al['dni']}')" class="bg-gray-600 hover:bg-gray-500 px-3 py-1 rounded text-white" title="Vista Previa">🔍</button>
                    <button onclick="abrirModalEditarAlumno({al['id_alumno']})" class="bg-blue-600/20 text-blue-400 border border-blue-500 hover:bg-blue-600 hover:text-white px-3 py-1 rounded text-xs transition">✏️ Editar</button>
                    <button onclick="eliminarAlumnoER({al['id_alumno']})" class="bg-red-600/20 text-red-400 hover:bg-red-600 hover:text-white px-3 py-1 rounded text-xs transition">🗑️ Eliminar</button>
                </td>
            </tr>"""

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

                # Detecta cuál de las claves del registro corresponde al DNI, para poder ofrecer la vista previa
                clave_dni = next((c for c in claves_todas if "DNI" in c.upper()), None)

                for reg in registros:
                    datos = json.loads(reg['datos_excel'])
                    json_seguro = json.dumps(datos, ensure_ascii=False).replace("'", "&#39;").replace('"', '&quot;')
                    dni_valor = datos.get(clave_dni, "") if clave_dni else ""

                    filas_html += '<tr class="fila-tabla-paginada border-b border-gray-700 hover:bg-gray-700 transition-colors">'
                    filas_html += f'<td class="p-3 text-sm text-gray-500">#{reg["id_registro"]}</td>'
                    for clave in claves_a_mostrar:
                        valor = datos.get(clave, "")
                        filas_html += f'<td class="p-3 text-sm text-gray-200">{valor}</td>'

                    boton_lupa = f'<button onclick="abrirModalDNI(\'{dni_valor}\')" class="bg-gray-600 hover:bg-gray-500 px-3 py-1 rounded text-white" title="Vista Previa">🔍</button>' if dni_valor else ""

                    filas_html += f"""
                    <td class="p-3 text-sm text-center flex justify-center gap-2">
                        <input type="hidden" id="json-dato-{reg['id_registro']}" value="{json_seguro}">
                        {boton_lupa}
                        <button onclick="abrirModalEditar({reg['id_registro']})" class="bg-blue-600/20 text-blue-400 border border-blue-500 hover:bg-blue-600 px-3 py-1 rounded text-xs transition">✏️ Editar</button>
                        <button onclick="eliminarRegistro({reg['id_registro']})" class="bg-red-600/20 text-red-400 border border-red-500 hover:bg-red-600 px-3 py-1 rounded text-xs transition">🗑️ Eliminar</button>
                    </td>
                    </tr>"""
            else:
                filas_html = "<tr><td colspan='10' class='p-8 text-center text-gray-500'>No hay registros mapeados aquí.</td></tr>"
        except Exception as e:
            filas_html = f"<tr><td colspan='10' class='p-4 text-center text-red-500'>Error: {str(e)}</td></tr>"


    html_crm = f"""
    <div class="w-full max-w-[95%] mb-6 mt-4 flex justify-between items-center gap-6">
        <div class="flex-shrink-0">
            <h2 class="text-2xl font-bold text-white uppercase tracking-wide">{titulo_limpio}</h2>
            <p class="text-gray-400 text-sm">{subtitulo}</p>
        </div>

        <!-- EL NUEVO BUSCADOR -->
        <div class="flex-1 max-w-md relative">
            <div class="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none">
                <span>🔍</span>
            </div>
            <input type="text" id="buscadorTabla" onkeyup="filtrarRegistros()" class="w-full bg-[#141414] border border-gray-600 rounded-lg pl-10 pr-3 py-2 text-white text-sm focus:outline-none focus:border-[#a68a42]" placeholder="Buscar por DNI, Nombres, Apellidos...">
        </div>

        <!-- FILAS POR PÁGINA -->
        <div class="flex items-center gap-2 shrink-0">
            <label class="text-xs text-gray-400 font-bold uppercase whitespace-nowrap">Filas</label>
            <select onchange="cambiarFilasPorPagina(this.value)" class="bg-[#141414] border border-gray-600 rounded-lg px-2 py-2 text-white text-sm focus:outline-none focus:border-[#a68a42]">
                <option value="25" selected>25</option>
                <option value="50">50</option>
                <option value="100">100</option>
                <option value="todos">Todas</option>
            </select>
        </div>

        <!-- BOTONES SEPARADOS -->
        <div class="flex gap-3">
            <a href="/" class="bg-gray-700 hover:bg-gray-600 text-white px-4 py-2 rounded-lg text-sm font-bold shadow-md transition">📥 Importar Excel</a>
            <button onclick="abrirModalNuevo()" class="bg-[#7b1113] hover:bg-red-800 text-white px-4 py-2 rounded-lg text-sm font-bold shadow-md transition">➕ Nuevo Registro</button>
        </div>
    </div>

    <div class="w-full max-w-[95%] bg-[#1f1f1f] rounded-xl border border-gray-700 shadow-2xl overflow-hidden">
        <div class="overflow-x-auto max-h-[65vh]">
            <table id="tablaRegistros" class="w-full text-left border-collapse whitespace-nowrap relative">
                <thead class="bg-[#a68a42] text-black sticky top-0 z-10 shadow">
                    <tr>
                        <th class="p-3 font-bold text-xs uppercase tracking-wider w-16">ID</th>
                        {encabezados_html}
                        <th class="p-3 font-bold text-xs uppercase tracking-wider text-center bg-[#a68a42] sticky right-0">Gestión</th>
                    </tr>
                </thead>
                <tbody>{filas_html if filas_html else "<tr><td colspan='10' class='p-8 text-center text-gray-500'>No hay registros.</td></tr>"}</tbody>
            </table>
        </div>
        <div class="flex flex-col sm:flex-row justify-between items-center gap-3 px-4 py-3 border-t border-gray-800">
            <span id="contador-paginacion" class="text-xs text-gray-500 shrink-0"></span>
            <div id="controles-paginacion" class="flex items-center gap-0.5 overflow-x-auto flex-nowrap max-w-full py-1 px-1"></div>
        </div>
    </div>

    <!-- LÓGICA DEL BUSCADOR EN TIEMPO REAL -->
    <script>
        function filtrarRegistros() {{
            let input = document.getElementById("buscadorTabla");
            let filtro = input.value.toLowerCase();
            let tabla = document.getElementById("tablaRegistros");
            let filas = tabla.getElementsByTagName("tr");

            for (let i = 1; i < filas.length; i++) {{
                let celdas = filas[i].getElementsByTagName("td");
                let coincide = false;

                for (let j = 0; j < celdas.length; j++) {{
                    if (celdas[j]) {{
                        let textoCelda = celdas[j].textContent || celdas[j].innerText;
                        if (textoCelda.toLowerCase().indexOf(filtro) > -1) {{
                            coincide = true;
                            break;
                        }}
                    }}
                }}

                filas[i].style.display = coincide ? "" : "none";
            }}
        }}
    </script>
    """
    return HTMLResponse(content=generar_pantalla_sistema(contenido_central=html_crm, menu_activo=nombre_modulo, nombre_usuario=nombre_real))

@router.post("/api/eliminar_alumno/{id_alumno}")
async def eliminar_alumno_er(id_alumno: int):
    resultado = db_operations.eliminar_alumno_bd(id_alumno)
    if resultado:
        return {"status": "success", "message": "Alumno eliminado del modelo Entidad-Relación."}
    return {"status": "error", "message": "Error de BD."}


@router.post("/api/editar_alumno/{id_alumno}")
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


@router.post("/api/eliminar/{id_registro}")
async def eliminar_registro(id_registro: int):
    resultado = db_operations.eliminar_registro_bd(id_registro)
    if resultado:
        return {"status": "success", "message": "Registro eliminado con éxito."}
    return {"status": "error", "message": "Error de base de datos."}


@router.post("/api/editar/{id_registro}")
async def guardar_edicion(id_registro: int, request: Request):
    form_data = await request.form()
    nuevos_datos = dict(form_data)
    json_str = json.dumps(nuevos_datos, ensure_ascii=False)

    resultado = db_operations.editar_registro_bd(id_registro, json_str)
    if resultado:
        return {"status": "success", "message": "¡Cambios dinámicos guardados!"}
    return {"status": "error", "message": "Error al conectar."}

@router.post("/api/nuevo/{nombre_modulo}")
async def guardar_nuevo_registro(nombre_modulo: str, request: Request):
    form_data = await request.form()
    datos_nuevos = dict(form_data)
    modulo_limpio = nombre_modulo.upper()

    resultado = False

    if modulo_limpio == "ALUMNOS":
        resultado = db_operations.insertar_alumno_bd(
            dni=datos_nuevos.get("dni", ""),
            nombres=datos_nuevos.get("nombres", ""),
            apellidos=datos_nuevos.get("apellidos", ""),
            celular=datos_nuevos.get("celular", ""),
            codigo_uni=datos_nuevos.get("codigo_uni", ""),
            correo=datos_nuevos.get("correo", ""),
            grado=datos_nuevos.get("grado", "")
        )

    elif modulo_limpio in ["ASOCIADOS_CRM", "ALIADOS", "EGRESADOS", "ESTUDIANTES_CRM"]:
        map_grupos = {"ASOCIADOS_CRM": "ASOCIADOS", "ALIADOS": "ALIADOS", "EGRESADOS": "EGRESADOS", "ESTUDIANTES_CRM": "ESTUDIANTES"}
        grupo_bd = map_grupos[modulo_limpio]

        datos_comunes = {
            "nombres": datos_nuevos.get("nombres", ""),
            "apellidos": datos_nuevos.get("apellidos", ""),
            "dni": datos_nuevos.get("dni", ""),
            "correo_principal": datos_nuevos.get("correo", ""),
            "celular": datos_nuevos.get("celular", ""),
            "canal_ingreso": "Registro Manual",
            "responsable_asignado": "Administrador"
        }
        id_creado = db_operations.registrar_contacto_crm(datos_comunes, grupo_bd, datos_nuevos)
        if id_creado:
            resultado = True

    else:
        json_str = json.dumps(datos_nuevos, ensure_ascii=False)
        resultado = db_operations.insertar_registro_generico_bd(modulo_limpio, json_str)

    if resultado:
        return {"status": "success", "message": f"¡Nuevo registro agregado a {nombre_modulo.replace('_', ' ').title()}!"}
    else:
        return {"status": "error", "message": "Ocurrió un error al guardar en la base de datos."}


def iniciar_scheduler_cumpleanos(hora=7, minuto=0):
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger

    scheduler = BackgroundScheduler(timezone="America/Lima")
    scheduler.add_job(
        automatizar_cumpleanos_asociados,
        trigger=CronTrigger(hour=hora, minute=minuto),
        id="envio_cumpleanos_diario",
        replace_existing=True,
    )
    scheduler.start()
    return scheduler

# Ruta para consultar datos de DNI (vista previa en modal)
@router.get("/api/ver-dni/{dni_numero}")
def buscar_dni_popup(dni_numero: str):
    datos = obtener_datos_dni(dni_numero)
    return datos
