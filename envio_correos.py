import asyncio
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import aiosmtplib
from dotenv import load_dotenv
import os
from exportar_Excel import exportar_estado_a_excel


# Cargar variables del archivo .env
load_dotenv()
EMAIL_REMITENTE = os.getenv("EMAIL_REMITENTE")
EMAIL_CONTRASENA_APP = os.getenv("EMAIL_CONTRASENA_APP")
EMAIL_DESTINATARIO = os.getenv("EMAIL_DESTINATARIO")

# Funciones de verificación
def obtener_ips_fuera_linea(estado_switches):
    return [ip for ip, val in estado_switches.items() if val["estado"] == "offline"]

def obtener_ips_mac_no_deseada(estado_switches, mac_permitidas=None):
    if mac_permitidas is None:
        mac_permitidas = []
    return [ip for ip, val in estado_switches.items() if val["mac"] not in mac_permitidas]

def generar_mensaje(estado_switches):
    ips_offline = obtener_ips_fuera_linea(estado_switches)
    ips_mac_no = obtener_ips_mac_no_deseada(estado_switches)

    if not ips_offline and not ips_mac_no:
        return "Todas las IPs Fijas se encuentran activas."
    elif ips_offline and not ips_mac_no:
        return "Todas las IPs Fijas se encuentran activas a excepción de:\n" + "\n".join(ips_offline)
    else:
        return ("Todas las IPs Fijas se encuentran activas a excepción de:\n" +
                "\n".join(ips_offline) + "\nIPs con MAC no deseada:\n" + "\n".join(ips_mac_no))

async def enviar_correo(estado_switches):
    mensaje_texto = generar_mensaje(estado_switches)
    
    # Generar Excel
    nombre_excel = "Reporte_Switches.xlsx"
    exportar_estado_a_excel(estado_switches, nombre_archivo=nombre_excel)

    # Crear mensaje
    msg = MIMEMultipart()
    msg["From"] = EMAIL_REMITENTE
    msg["To"] = EMAIL_DESTINATARIO
    msg["Subject"] = "Reporte de Estado de IPs Fijas"

        
    html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background-color: #f5f5f5; padding: 20px;">

        <div style="max-width: 700px; margin: auto; background: #ffffff; padding: 25px; border-radius: 10px; border: 1px solid #ddd;">

        <h2 style="color: #0A66C2; text-align:center; margin-bottom: 20px;">
            Reporte de Estado de IPs Fijas
        </h2>

        <!-- ==================== SECCIÓN OFFLINE ==================== -->
        <h3 style="color:#C20A0A; margin-top: 40px;">IPs fuera de línea</h3>

        <table style="width: 100%; border-collapse: collapse; font-size: 14px; margin-top: 10px;">
            <thead>
                <tr style="background-color: #C20A0A; color: white;">
                    <th style="padding: 10px;">IP</th>
                    <th style="padding: 10px;">MAC</th>
                    <th style="padding: 10px;">Estado</th>
                </tr>
            </thead>
            <tbody>
    """

    # ---- FILAS OFFLINE ----
    for ip, data in estado_switches.items():
        if data["estado"] == "offline":
            html += f"""
                <tr style="background-color: #ffe5e5; border-bottom: 1px solid #eee;">
                    <td style="padding: 10px;">{ip}</td>
                    <td style="padding: 10px;">{data['mac']}</td>
                    <td style="padding: 10px; color:red; font-weight: bold;">offline</td>
                </tr>
            """

    # ---- SECCIÓN MAC NO DESEADA ----
    # MAC permitidas (lista vacía = ninguna permitida)
    mac_permitidas = []

    html += """
            </tbody>
        </table>

        <h3 style="color:#AA6B00; margin-top: 40px;">IPs con MAC no deseada</h3>

        <table style="width: 100%; border-collapse: collapse; font-size: 14px; margin-top: 10px;">
            <thead>
                <tr style="background-color: #AA6B00; color: white;">
                    <th style="padding: 10px;">IP</th>
                    <th style="padding: 10px;">MAC</th>
                    <th style="padding: 10px;">Estado</th>
                </tr>
            </thead>
            <tbody>
    """

    for ip, data in estado_switches.items():
        if data["mac"].upper() not in [m.upper() for m in mac_permitidas]:
            html += f"""
                <tr style="background-color: #fff4e0; border-bottom: 1px solid #eee;">
                    <td style="padding: 10px;">{ip}</td>
                    <td style="padding: 10px;">{data['mac']}</td>
                    <td style="padding: 10px; color:#AA6B00; font-weight: bold;">MAC no permitida</td>
                </tr>
            """

    html += f"""
            </tbody>
        </table>

        <p style="font-size: 12px; color: #888; margin-top: 25px; text-align:center;">
            Enviado automáticamente por el sistema de monitoreo de red.<br>
            {datetime.now().strftime('%d de %B de %Y, %H:%M')}
        </p>

        </div>

    </body>
    </html>
    """

    msg.attach(MIMEText(html, "html"))



    # Adjuntar Excel
    with open(nombre_excel, "rb") as f:
        part = MIMEBase("application", "octet-stream")
        part.set_payload(f.read())
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f"attachment; filename={nombre_excel}")
    msg.attach(part)

    # Enviar correo
    try:
        await aiosmtplib.send(
            msg,
            hostname="smtp-mail.outlook.com",
            port=587,
            start_tls=True,
            username=EMAIL_REMITENTE,
            password=EMAIL_CONTRASENA_APP,
        )
        print(f"[{datetime.now()}] Correo enviado correctamente.")
    except Exception as e:
        print(f"[{datetime.now()}] Error al enviar correo: {e}")

async def loop_envio_correos(estado_switches):
    while True:
        ahora = datetime.now()
        if 7 <= ahora.hour < 18:
            await enviar_correo(estado_switches)
        await asyncio.sleep(3600)
