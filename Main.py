from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio
from ping3 import ping
import pandas as pd
from envio_correos import loop_envio_correos
from envio_correos import enviar_correo


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Convierte Excel a JSON
def convertir_excel_a_json(archivo_excel: str, archivo_json: str):
    df = pd.read_excel(archivo_excel, sheet_name=0, header=2)
    df.columns = ["TIPO_DISPOSITIVO", "IP", "Modelo", "Marca", "Departamento", "MAC", "Estado"]
    df = df.fillna("")
    registros = df.to_dict(orient="records")
    with open(archivo_json, "w", encoding="utf-8") as f:
        json.dump(registros, f, indent=4, ensure_ascii=False)

convertir_excel_a_json("IP_Switches.xlsx", "IP_Switches.json")

# Cargar JSON
with open("IP_Switches.json", "r", encoding="utf-8") as f:
    switches = json.load(f)

estado_switches = {}
for s in switches:
    estado_switches[s["IP"]] = {
        "estado": "online" if s["Estado"].lower() == "activo" else "offline",
        "mac": s["MAC"],
        "fabricante": s["Marca"],
        "tipo": s["TIPO_DISPOSITIVO"],
        "departamento": s["Departamento"],
        "modelo": s["Modelo"]
    }

def actualizar_json():
    for i, switch in enumerate(switches):
        ip = switch["IP"]
        if ip in estado_switches:
            switch["Estado"] = "Activo" if estado_switches[ip]["estado"] == "online" else "Inactivo"
    with open("IP_Switches.json", "w") as f:
        json.dump(switches, f, indent=4)

# Loop de ping
async def actualizar_estado_loop():
    while True:
        for ip in estado_switches:
            try:
                respuesta = ping(ip, timeout=1)
                estado_switches[ip]["estado"] = "online" if respuesta else "offline"
            except:
                estado_switches[ip]["estado"] = "offline"
        actualizar_json()
        await asyncio.sleep(5)

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(actualizar_estado_loop())
    asyncio.create_task(loop_envio_correos(estado_switches))

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(estado_switches)
            await asyncio.sleep(5)
    except:
        pass

@app.get("/")
def read_root():
    return {"mensaje": "Servidor activo"}

@app.get("/switches")
def get_switches():
    return estado_switches

@app.post("/enviar-correo")
async def enviar_correo_endpoint():
    await enviar_correo(estado_switches)
    return {"mensaje": "Correo enviado correctamente"}
