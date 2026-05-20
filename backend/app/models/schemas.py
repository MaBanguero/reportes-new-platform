from pydantic import BaseModel, Field
from typing import Optional


class UploadResponse(BaseModel):
    filename: str
    file_type: str
    rows: int
    size_bytes: int
    status: str = "ok"


class GenerateRequest(BaseModel):
    fecha_corte: Optional[str] = None
    codigo_sede: str = Field(default="195730719601", description="Código de habilitación de la sede")


class GenerateResponse(BaseModel):
    filename: str
    total_records: int
    records_by_type: dict[str, int]
    size_bytes: int
    content_preview: str


class FileInfo(BaseModel):
    filename: str
    file_type: str
    size_bytes: int
    uploaded_at: str
    rows: int


class ErrorResponse(BaseModel):
    detail: str
    status: str = "error"
