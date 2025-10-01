from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import json
import asyncio
from ping3 import ping

app = FastAPI()

# Permitir CORS para cualquier origen
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cargar datos desde JSON
with open("IP_Switches.json", "r") as f:
    switches = json.load(f)

# Crear diccionario central con estado de cada switch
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

# Función asincrónica para actualizar estado vía ping cada X segundos
async def actualizar_estado_loop():
    while True:
        for ip in estado_switches:
            try:
                respuesta = ping(ip, timeout=1)
                estado_switches[ip]["estado"] = "online" if respuesta else "offline"
            except Exception:
                estado_switches[ip]["estado"] = "offline"
        await asyncio.sleep(5)  # cada 5 segundos

# Iniciar loop de actualización al arrancar el servidor
@app.on_event("startup")
async def startup_event():
    asyncio.create_task(actualizar_estado_loop())

# Endpoint WebSocket para empujar estados en tiempo real
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("Cliente conectado por WebSocket")
    try:
        while True:
            await websocket.send_json(estado_switches)
            await asyncio.sleep(5)  # enviar cada 5 segundos
    except Exception as e:
        print("Cliente desconectado", e)

# Endpoint de prueba
@app.get("/")
def read_root():
    return {"mensaje": "Hola, ya estaaaaaaa"}

# Endpoint para obtener todos los switches con estado actualizado
@app.get("/switches")
def get_switches():
    return estado_switches
