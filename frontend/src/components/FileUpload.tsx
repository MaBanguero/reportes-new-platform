"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, CheckCircle2, XCircle, Loader2, Trash2 } from "lucide-react";
import { cn } from "@/lib/utils";
import { uploadFile } from "@/lib/api";

const FILE_TYPES: Record<string, { label: string; desc: string; required: boolean; color: string }> = {
  reporte006: {
    label: "Reporte 006",
    desc: "Sábana de consultas",
    required: true,
    color: "from-blue-500 to-cyan-500",
  },
  reporte033: {
    label: "Reporte 033",
    desc: "Primera Infancia e Infancia",
    required: true,
    color: "from-emerald-500 to-green-500",
  },
  reporte034: {
    label: "Reporte 034",
    desc: "Adolescentes",
    required: true,
    color: "from-violet-500 to-purple-500",
  },
  reporte_031: {
    label: "Reporte 031",
    desc: "Gestantes",
    required: true,
    color: "from-pink-500 to-rose-500",
  },
  ruaf: {
    label: "RUAF",
    desc: "Registro de Nacimientos",
    required: false,
    color: "from-orange-500 to-amber-500",
  },
  laboratorio: {
    label: "Laboratorio",
    desc: "Resultados de exámenes",
    required: false,
    color: "from-sky-500 to-indigo-500",
  },
};

interface FileStatus {
  filename: string;
  type: string;
  status: "uploading" | "done" | "error";
  rows?: number;
  size?: number;
  error?: string;
}

interface UploadSectionProps {
  onFilesChange: () => void;
  initialFiles?: string[];
}

export function FileUpload({ onFilesChange, initialFiles = [] }: UploadSectionProps) {
  const [files, setFiles] = useState<Record<string, FileStatus>>({});

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      for (const file of acceptedFiles) {
        // Detectar tipo por nombre
        const name = file.name.toLowerCase();
        let fileType = "desconocido";

        for (const key of Object.keys(FILE_TYPES)) {
          if (name.includes(key)) {
            fileType = key;
            break;
          }
        }

        if (fileType === "desconocido") {
          setFiles((prev) => ({
            ...prev,
            [file.name]: {
              filename: file.name,
              type: fileType,
              status: "error",
              error: "Tipo de archivo no reconocido",
            },
          }));
          continue;
        }

        setFiles((prev) => ({
          ...prev,
          [fileType]: {
            filename: file.name,
            type: fileType,
            status: "uploading",
          },
        }));

        try {
          const result = await uploadFile(file, fileType);
          setFiles((prev) => ({
            ...prev,
            [fileType]: {
              filename: result.filename,
              type: fileType,
              status: "done",
              rows: result.rows,
              size: result.size_bytes,
            },
          }));
          onFilesChange();
        } catch (err) {
          setFiles((prev) => ({
            ...prev,
            [fileType]: {
              filename: file.name,
              type: fileType,
              status: "error",
              error: err instanceof Error ? err.message : "Error",
            },
          }));
        }
      }
    },
    [onFilesChange]
  );

  const { getRootProps, getInputProps, isDragActive, isDragAccept } = useDropzone({
    onDrop,
    accept: {
      "text/csv": [".csv"],
      "text/plain": [".txt"],
      "application/vnd.ms-excel": [".xls"],
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": [".xlsx"],
    },
  });

  const allRequiredUploaded = Object.entries(FILE_TYPES)
    .filter(([_, v]) => v.required)
    .every(([k]) => files[k]?.status === "done");

  return (
    <div className="space-y-6">
      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={cn(
          "relative overflow-hidden rounded-2xl border-2 border-dashed p-8 text-center cursor-pointer transition-all duration-300",
          isDragActive
            ? "border-emerald-400 bg-emerald-500/10"
            : "border-white/20 hover:border-emerald-500/50 hover:bg-white/5",
          "group"
        )}
      >
        <input {...getInputProps()} />
        <div className="space-y-3">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-emerald-500/10 group-hover:bg-emerald-500/20 transition-colors">
            <Upload className="w-8 h-8 text-emerald-400" />
          </div>
          <div>
            <p className="text-lg font-semibold text-white">
              {isDragActive ? "Suelta los archivos aquí" : "Sube tus archivos fuente"}
            </p>
            <p className="text-sm text-gray-400 mt-1">
              Arrastra y suelta o haz clic para seleccionar
            </p>
          </div>
          <div className="flex flex-wrap justify-center gap-2 text-xs text-gray-500">
            <span className="px-2 py-1 rounded-md bg-white/5">CSV</span>
            <span className="px-2 py-1 rounded-md bg-white/5">TXT</span>
            <span className="px-2 py-1 rounded-md bg-white/5">XLS</span>
            <span className="px-2 py-1 rounded-md bg-white/5">XLSX</span>
          </div>
        </div>
      </div>

      {/* Estado de archivos */}
      <div className="grid gap-3">
        {Object.entries(FILE_TYPES).map(([key, config]) => {
          const file = files[key];
          return (
            <div
              key={key}
              className={cn(
                "flex items-center gap-4 p-4 rounded-xl backdrop-blur-sm border transition-all duration-300",
                file?.status === "done"
                  ? "bg-emerald-500/10 border-emerald-500/30"
                  : file?.status === "error"
                  ? "bg-red-500/10 border-red-500/30"
                  : file?.status === "uploading"
                  ? "bg-blue-500/10 border-blue-500/30"
                  : "bg-white/5 border-white/10"
              )}
            >
              {/* Icono */}
              <div
                className={cn(
                  "flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center bg-gradient-to-br",
                  config.color
                )}
              >
                <FileText className="w-5 h-5 text-white" />
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-white text-sm">
                    {config.label}
                  </span>
                  {config.required && (
                    <span className="px-1.5 py-0.5 text-[10px] rounded bg-red-500/20 text-red-400 font-medium">
                      Requerido
                    </span>
                  )}
                  {!config.required && (
                    <span className="px-1.5 py-0.5 text-[10px] rounded bg-gray-500/20 text-gray-400 font-medium">
                      Opcional
                    </span>
                  )}
                </div>
                <p className="text-xs text-gray-500 truncate">{config.desc}</p>
                {file?.filename && (
                  <p className="text-xs text-gray-400 truncate mt-0.5">
                    {file.filename}
                  </p>
                )}
                {file?.rows !== undefined && (
                  <p className="text-xs text-gray-400">
                    {file.rows.toLocaleString()} registros
                    {file.size && ` · ${(file.size / 1024).toFixed(0)} KB`}
                  </p>
                )}
                {file?.error && (
                  <p className="text-xs text-red-400 mt-0.5">{file.error}</p>
                )}
              </div>

              {/* Estado */}
              <div className="flex-shrink-0">
                {!file ? (
                  <div className="w-6 h-6 rounded-full border-2 border-white/20" />
                ) : file.status === "uploading" ? (
                  <Loader2 className="w-6 h-6 text-blue-400 animate-spin" />
                ) : file.status === "done" ? (
                  <CheckCircle2 className="w-6 h-6 text-emerald-400" />
                ) : (
                  <XCircle className="w-6 h-6 text-red-400" />
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
