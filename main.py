from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn
import os
import db_operations

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Iniciando sistema y verificando base de datos...")
    db_operations.preparar_base_de_datos()
    yield 
    print("Apagando el sistema de forma segura...")

app = FastAPI(lifespan=lifespan)

if not os.path.exists("static"):
    os.makedirs("static")
app.mount("/static", StaticFiles(directory="static"), name="static")

def procesar_alta_contacto(email_contacto: str, categoria: str):
    
    print(f"Generando carnet y certificado para {email_contacto} - {categoria}")
    print("Enviando correo de bienvenida...")
    pass

from rutas import auth, excel, crm

app.include_router(auth.router)
app.include_router(excel.router)
app.include_router(crm.router)

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)