import os
import re
import shutil
from pathlib import Path

UPLOAD_DIR = Path("uploads")

# Tipos de archivo esperados
TIPOS_ARCHIVO = {
    "reporte006": "Reporte 006 - Sábana de consultas",
    "reporte033": "Reporte 033 - Primera Infancia e Infancia",
    "reporte034": "Reporte 034 - Adolescentes",
    "reporte_031": "Reporte 031 - Gestantes",
    "ruaf": "RUAF - Registro Único de Afiliados (Nacimientos)",
    "laboratorio": "Laboratorio - Resultados de exámenes",
}


def detectar_tipo(filename: str) -> str | None:
    """Detecta el tipo de archivo por su nombre."""
    name_lower = filename.lower()
    for key in TIPOS_ARCHIVO:
        if key in name_lower:
            return key
    return None


def ensure_upload_dir():
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_upload(file_bytes: bytes, filename: str) -> tuple[str, str, int]:
    """Guarda archivo subido y retorna (ruta, tipo, tamaño)."""
    ensure_upload_dir()
    file_type = detectar_tipo(filename)
    dest = UPLOAD_DIR / filename
    with open(dest, "wb") as f:
        f.write(file_bytes)
    size = os.path.getsize(dest)
    return str(dest), file_type or "desconocido", size


def list_uploads() -> dict:
    """Lista archivos subidos agrupados por tipo."""
    ensure_upload_dir()
    result = {}
    for f in os.listdir(UPLOAD_DIR):
        ruta = UPLOAD_DIR / f
        if ruta.is_file():
            tipo = detectar_tipo(f) or "desconocido"
            result[f] = {
                "filename": f,
                "tipo": tipo,
                "size_bytes": ruta.stat().st_size,
                "descripcion": TIPOS_ARCHIVO.get(tipo, "Desconocido"),
            }
    return result


def detectar_fecha_corte() -> str | None:
    """Detecta fecha de corte desde nombres de archivo."""
    ensure_upload_dir()
    for f in os.listdir(UPLOAD_DIR):
        match = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", f)
        if match:
            return match.group(2)
    for f in os.listdir(UPLOAD_DIR):
        match = re.search(r"(\d{4}-\d{2}-\d{2})", f)
        if match:
            return match.group(1)
    return None


def get_ruta(tipo: str) -> str | None:
    """Obtiene ruta del archivo por tipo."""
    ensure_upload_dir()
    for f in os.listdir(UPLOAD_DIR):
        if tipo.lower() in f.lower():
            return str(UPLOAD_DIR / f)
    return None


def limpiar_uploads():
    """Limpia archivos subidos."""
    ensure_upload_dir()
    shutil.rmtree(str(UPLOAD_DIR))
    ensure_upload_dir()
