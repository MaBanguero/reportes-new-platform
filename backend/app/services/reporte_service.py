import io
import sys
import os
from pathlib import Path

# Añadir al path para importar el core
sys.path.insert(0, str(Path(__file__).parent))

# Importar el core del generador
import importlib.util
spec = importlib.util.spec_from_file_location(
    "generator_core",
    str(Path(__file__).parent / "generator_core.py")
)
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)

# Re-exportar funciones necesarias
parsear_csv = core.parsear_csv
parsear_txt_tabulado = core.parsear_txt_tabulado
generar_tipo2 = core.generar_tipo2
generar_tipo3 = core.generar_tipo3
generar_tipo4 = core.generar_tipo4
generar_tipo5 = core.generar_tipo5
generar_tipo6 = core.generar_tipo6
generar_tipo7 = core.generar_tipo7
generar_archivo = core.generar_archivo
NIT_ENTIDAD = core.NIT_ENTIDAD


def generar_reporte(
    ruta_006: str,
    ruta_033: str,
    ruta_034: str,
    ruta_031: str,
    ruta_ruaf: str,
    ruta_lab: str,
    fecha_corte: str | None = None,
    codigo_sede: str = "195730719601",
) -> tuple[str, str, int, dict]:
    """
    Genera el reporte a partir de las rutas de los archivos fuente.
    Retorna: (nombre_archivo, contenido, tamaño, stats_por_tipo)
    """

    # Parsear
    data_reporte006 = parsear_csv(ruta_006, delimitador=",") if ruta_006 and os.path.exists(ruta_006) else []
    data_reporte031 = parsear_txt_tabulado(ruta_031) if ruta_031 and os.path.exists(ruta_031) else []
    data_reporte033 = parsear_txt_tabulado(ruta_033) if ruta_033 and os.path.exists(ruta_033) else []
    data_reporte034 = parsear_txt_tabulado(ruta_034) if ruta_034 and os.path.exists(ruta_034) else []
    data_ruaf = parsear_csv(ruta_ruaf, delimitador="\t", encoding="iso-8859-1") if ruta_ruaf and os.path.exists(ruta_ruaf) else []
    data_laboratorio = parsear_csv(ruta_lab, delimitador=",") if ruta_lab and os.path.exists(ruta_lab) else []

    # Detectar fecha de corte
    if not fecha_corte:
        # Intentar desde nombres de archivo
        import re
        for ruta in [ruta_006, ruta_033, ruta_034, ruta_031, ruta_ruaf, ruta_lab]:
            if ruta:
                match = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", os.path.basename(ruta))
                if match:
                    fecha_corte = match.group(2)
                    break
        if not fecha_corte:
            from datetime import date
            fecha_corte = date.today().strftime("%Y-%m-%d")

    # Determinar fecha_inicio
    fecha_inicio = None
    for ruta in [ruta_006, ruta_033, ruta_034, ruta_031, ruta_ruaf, ruta_lab]:
        if ruta:
            import re
            match = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", os.path.basename(ruta))
            if match:
                fecha_inicio = match.group(1)
                break
    if not fecha_inicio:
        anio, mes = fecha_corte[:7].split("-")
        fecha_inicio = f"{anio}-{mes}-01"

    # Establecer el código de sede
    core.CODIGO_SEDE = codigo_sede
    core.NIT_ENTIDAD = NIT_ENTIDAD

    # Generar registros
    registros_tipo = {}
    stats = {}

    r2 = generar_tipo2(data_ruaf, data_laboratorio)
    registros_tipo[2] = r2
    stats["Tipo 2 (RN)"] = len(r2)

    r3 = generar_tipo3(data_reporte033, data_reporte006, data_laboratorio)
    registros_tipo[3] = r3
    stats["Tipo 3 (0-5a)"] = len(r3)

    r4 = generar_tipo4(data_reporte033, data_reporte006, data_laboratorio)
    registros_tipo[4] = r4
    stats["Tipo 4 (6-11a)"] = len(r4)

    r5 = generar_tipo5(data_reporte034, data_laboratorio)
    registros_tipo[5] = r5
    stats["Tipo 5 (12-17a)"] = len(r5)

    r6 = generar_tipo6(data_reporte031, data_laboratorio)
    registros_tipo[6] = r6
    stats["Tipo 6 (Gestantes)"] = len(r6)

    r7 = generar_tipo7(data_reporte031)
    registros_tipo[7] = r7
    stats["Tipo 7 (Parto)"] = len(r7)

    # Generar archivo en memoria
    nombre_archivo, contenido = "", ""
    output_buffer = io.StringIO()
    # Usar la función generar_archivo del core
    ruta_final, contenido = core.generar_archivo(registros_tipo, fecha_corte, "", ".")

    # Ajustar fecha en el contenido
    lineas = contenido.split("\n")
    partes = lineas[0].split("|")
    partes[4] = fecha_inicio
    partes[5] = fecha_corte
    lineas[0] = "|".join(partes)
    contenido = "\n".join(lineas)

    # Nombre estandarizado
    fecha_compacta = fecha_corte.replace("-", "")
    nombre_archivo = f"REC165ATGE{fecha_compacta}NI{NIT_ENTIDAD}.TXT"

    tamanio = len(contenido.encode("utf-8"))
    stats["Total"] = sum(len(r) for r in registros_tipo.values())

    return nombre_archivo, contenido, tamanio, stats
