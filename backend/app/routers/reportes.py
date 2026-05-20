import os
import json
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from typing import Optional

from ..models.schemas import UploadResponse, GenerateResponse, FileInfo
from ..services import file_service, reporte_service

# Directorio base = backend/
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "generados"

router = APIRouter(prefix="/api", tags=["reportes"])


@router.get("/health")
async def health_check():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


@router.get("/files")
async def list_files():
    """Lista todos los archivos subidos."""
    archivos = file_service.list_uploads()
    # Determinar qué archivos faltan
    required = ["reporte006", "reporte033", "reporte034", "reporte_031", "ruaf", "laboratorio"]
    uploaded = [v["tipo"] for v in archivos.values()]
    missing = [t for t in required if t not in uploaded]

    return {
        "files": archivos,
        "missing": missing,
        "all_uploaded": len(missing) == 0,
    }


@router.get("/files/types")
async def get_file_types():
    """Retorna los tipos de archivo esperados."""
    return file_service.TIPOS_ARCHIVO


@router.post("/upload/{file_type:path}")
async def upload_file(file_type: str, file: UploadFile = File(...)):
    """Sube un archivo fuente."""
    if not file.filename:
        raise HTTPException(400, "No se proporcionó un archivo")

    contenido = await file.read()
    ruta, tipo_detectado, size = file_service.save_upload(contenido, file.filename)

    # Intentar contar filas
    try:
        if tipo_detectado == "reporte006" or tipo_detectado == "laboratorio":
            lines = contenido.decode("utf-8", errors="replace").splitlines()
        else:
            lines = contenido.decode("iso-8859-1", errors="replace").splitlines()
        rows = max(0, len(lines) - 1)  # menos header
    except:
        rows = 0

    return UploadResponse(
        filename=file.filename,
        file_type=tipo_detectado,
        rows=rows,
        size_bytes=size,
    )


@router.delete("/files")
async def clear_all_files():
    """Limpia todos los archivos subidos."""
    file_service.limpiar_uploads()
    return {"status": "ok", "message": "Archivos eliminados"}


@router.delete("/files/{filename}")
async def delete_file(filename: str):
    """Elimina un archivo específico."""
    upload_dir = file_service.UPLOAD_DIR
    ruta = upload_dir / filename
    if ruta.exists() and ruta.is_file():
        ruta.unlink()
        return {"status": "ok", "message": f"Archivo {filename} eliminado"}
    raise HTTPException(404, "Archivo no encontrado")


@router.post("/generate", response_model=GenerateResponse)
async def generate_report(background_tasks: BackgroundTasks):
    """Genera el reporte a partir de los archivos subidos."""
    # Verificar archivos requeridos
    archivos = file_service.list_uploads()
    tipos_subidos = {v["tipo"]: k for k, v in archivos.items() if v["tipo"] != "desconocido"}

    required = ["reporte006", "reporte033", "reporte034", "reporte_031"]
    missing = [t for t in required if t not in tipos_subidos]
    if missing:
        raise HTTPException(400, f"Faltan archivos requeridos: {', '.join(missing)}")

    # Obtener rutas
    ruta_006 = file_service.get_ruta("reporte006")
    ruta_033 = file_service.get_ruta("reporte033")
    ruta_034 = file_service.get_ruta("reporte034")
    ruta_031 = file_service.get_ruta("reporte_031")
    ruta_ruaf = file_service.get_ruta("ruaf")
    ruta_lab = file_service.get_ruta("laboratorio")

    # Detectar fecha de corte
    fecha_corte = file_service.detectar_fecha_corte()

    try:
        nombre_archivo, contenido, tamanio, stats = reporte_service.generar_reporte(
            ruta_006=ruta_006,
            ruta_033=ruta_033,
            ruta_034=ruta_034,
            ruta_031=ruta_031,
            ruta_ruaf=ruta_ruaf,
            ruta_lab=ruta_lab,
            fecha_corte=fecha_corte,
        )
    except Exception as e:
        raise HTTPException(500, f"Error al generar reporte: {str(e)}")

    # Guardar el reporte generado
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / nombre_archivo
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(contenido)

    # Vista previa (primeras 10 lineas)
    lineas = contenido.split("\n")
    preview = "\n".join(lineas[:15])

    return GenerateResponse(
        filename=nombre_archivo,
        total_records=stats.get("Total", 0),
        records_by_type={k: v for k, v in stats.items() if k != "Total"},
        size_bytes=tamanio,
        content_preview=preview,
    )


@router.get("/download/{filename}")
async def download_report(filename: str):
    """Descarga un reporte generado."""
    ruta = OUTPUT_DIR / filename
    if not ruta.exists():
        raise HTTPException(404, "Reporte no encontrado")

    return FileResponse(
        path=str(ruta),
        filename=filename,
        media_type="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/download/latest")
async def download_latest():
    """Descarga el último reporte generado."""
    if not OUTPUT_DIR.exists():
        raise HTTPException(404, "No hay reportes generados")

    archivos = sorted(OUTPUT_DIR.iterdir(), key=os.path.getmtime, reverse=True)
    if not archivos:
        raise HTTPException(404, "No hay reportes generados")

    return FileResponse(
        path=str(archivos[0]),
        filename=archivos[0].name,
        media_type="text/plain",
    )


@router.get("/generated")
async def list_generated():
    """Lista reportes generados."""
    if not OUTPUT_DIR.exists():
        return {"files": []}

    archivos = []
    for f in sorted(OUTPUT_DIR.iterdir(), key=os.path.getmtime, reverse=True):
        archivos.append({
            "filename": f.name,
            "size_bytes": f.stat().st_size,
            "created_at": datetime.fromtimestamp(f.stat().st_mtime).isoformat(),
        })

    return {"files": archivos}
