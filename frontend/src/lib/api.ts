// En desarrollo, usar variable de entorno; fallback a localhost:8008
const API_BASE = process.env.NEXT_PUBLIC_API_URL || 
  (typeof window !== "undefined" && window.location.hostname === "localhost"
    ? "http://localhost:8008"
    : "http://localhost:8008");

export interface FileInfo {
  filename: string;
  file_type: string;
  size_bytes: number;
  rows: number;
  status: string;
}

export interface UploadedFile {
  filename: string;
  tipo: string;
  size_bytes: number;
  descripcion: string;
}

export interface GenerateResult {
  filename: string;
  total_records: number;
  records_by_type: Record<string, number>;
  size_bytes: number;
  content_preview: string;
}

export interface HealthCheck {
  status: string;
  timestamp: string;
}

export async function checkHealth(): Promise<HealthCheck> {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error("Backend no disponible");
  return res.json();
}

export async function uploadFile(
  file: File,
  fileType: string
): Promise<FileInfo> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE}/api/upload/${fileType}`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Error al subir" }));
    throw new Error(err.detail || "Error al subir archivo");
  }
  return res.json();
}

export async function listFiles(): Promise<{
  files: Record<string, UploadedFile>;
  missing: string[];
  all_uploaded: boolean;
}> {
  const res = await fetch(`${API_BASE}/api/files`);
  if (!res.ok) throw new Error("Error al listar archivos");
  return res.json();
}

export async function getFileTypes(): Promise<Record<string, string>> {
  const res = await fetch(`${API_BASE}/api/files/types`);
  if (!res.ok) throw new Error("Error al obtener tipos");
  return res.json();
}

export async function deleteFile(filename: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/files/${filename}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error("Error al eliminar archivo");
}

export async function clearAllFiles(): Promise<void> {
  const res = await fetch(`${API_BASE}/api/files`, { method: "DELETE" });
  if (!res.ok) throw new Error("Error al limpiar archivos");
}

export async function generateReport(): Promise<GenerateResult> {
  const res = await fetch(`${API_BASE}/api/generate`, { method: "POST" });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: "Error al generar" }));
    throw new Error(err.detail || "Error al generar reporte");
  }
  return res.json();
}

export async function downloadLatest(): Promise<Response> {
  const res = await fetch(`${API_BASE}/api/download/latest`);
  if (!res.ok) throw new Error("Error al descargar");
  return res;
}

export async function downloadFile(filename: string): Promise<Response> {
  const res = await fetch(`${API_BASE}/api/download/${filename}`);
  if (!res.ok) throw new Error("Error al descargar");
  return res;
}

export async function listGenerated(): Promise<{
  files: Array<{ filename: string; size_bytes: number; created_at: string }>;
}> {
  const res = await fetch(`${API_BASE}/api/generated`);
  if (!res.ok) throw new Error("Error al listar generados");
  return res.json();
}
