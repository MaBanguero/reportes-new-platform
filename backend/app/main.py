import sys
from pathlib import Path

# Asegurar que el directorio services está en el path
sys.path.insert(0, str(Path(__file__).parent / "services"))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import reportes

app = FastAPI(
    title="Generador de Reporte - Res. 2175 de 2015",
    description="API para generar archivos TXF según el Anexo Técnico de la Resolución 2175 de 2015",
    version="1.0.0",
)

# CORS para el frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000", "http://127.0.0.1:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir routers
app.include_router(reportes.router)


@app.get("/")
async def root():
    return {
        "app": "Generador Reporte Res. 2175/2015",
        "version": "1.0.0",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
