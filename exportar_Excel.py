import pandas as pd
from openpyxl.styles import Font, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl import load_workbook

def exportar_estado_a_excel(estado_switches, nombre_archivo="Reporte_Switches.xlsx"):
    registros = []
    for ip, info in estado_switches.items():
        registros.append({
            "IP": ip,
            "Estado": info["estado"],
            "MAC": info["mac"],
            "Marca": info["fabricante"],
            "Modelo": info["modelo"],
            "Departamento": info["departamento"],
            "Tipo de dispositivo": info["tipo"]
        })

    df = pd.DataFrame(registros)

    # Guardar en Excel
    df.to_excel(nombre_archivo, index=False, sheet_name="Estado actual")

    # Abrir con openpyxl para crear la tabla dinámica
    wb = load_workbook(nombre_archivo)
    ws = wb["Estado actual"]

    # Definir rango de la tabla
    max_row = ws.max_row
    max_col = ws.max_column
    tabla = Table(displayName="TablaSwitches", ref=f"A1:{get_column_letter(max_col)}{max_row}")

    # Estilo de la tabla
    estilo = TableStyleInfo(
        name="TableStyleMedium9",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=True
    )
    tabla.tableStyleInfo = estilo
    ws.add_table(tabla)

    # Formatear encabezados
    for i, col in enumerate(df.columns, 1):
        letra = get_column_letter(i)
        ws.column_dimensions[letra].width = max(15, len(col)+5)
        celda = ws[f"{letra}1"]
        celda.font = Font(bold=True)
        celda.alignment = Alignment(horizontal="center")

    wb.save(nombre_archivo)
