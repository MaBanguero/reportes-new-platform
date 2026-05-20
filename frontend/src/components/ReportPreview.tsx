"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  FileDown,
  Download,
  FileText,
  BarChart3,
  Copy,
  CheckCheck,
  Sparkles,
  Table2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface ReportResult {
  filename: string;
  total_records: number;
  records_by_type: Record<string, number>;
  size_bytes: number;
  content_preview: string;
}

interface ReportPreviewProps {
  result: ReportResult;
  onDownload: () => void;
}

const TYPE_COLORS: Record<string, string> = {
  "Tipo 2 (RN)": "from-blue-500 to-cyan-500",
  "Tipo 3 (0-5a)": "from-emerald-500 to-green-500",
  "Tipo 4 (6-11a)": "from-teal-500 to-emerald-500",
  "Tipo 5 (12-17a)": "from-violet-500 to-purple-500",
  "Tipo 6 (Gestantes)": "from-pink-500 to-rose-500",
  "Tipo 7 (Parto)": "from-orange-500 to-amber-500",
};

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function ReportPreview({ result, onDownload }: ReportPreviewProps) {
  const [copied, setCopied] = useState(false);
  const previewLines = result.content_preview.split("\n");

  const handleCopy = async () => {
    await navigator.clipboard.writeText(result.content_preview);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="space-y-6"
    >
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-500">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-white">Reporte Generado</h2>
            <p className="text-sm text-gray-400">{result.filename}</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={handleCopy}>
            {copied ? (
              <CheckCheck className="w-4 h-4 text-emerald-400" />
            ) : (
              <Copy className="w-4 h-4" />
            )}
            {copied ? "Copiado" : "Copiar preview"}
          </Button>
          <Button size="sm" onClick={onDownload}>
            <Download className="w-4 h-4" />
            Descargar
          </Button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
        {Object.entries(result.records_by_type).map(([type, count]) => (
          <motion.div
            key={type}
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.3 }}
          >
            <Card className="p-4 text-center">
              <div
                className={cn(
                  "inline-flex items-center justify-center w-10 h-10 rounded-xl bg-gradient-to-br mb-2",
                  TYPE_COLORS[type] || "from-gray-500 to-gray-600"
                )}
              >
                <Table2 className="w-5 h-5 text-white" />
              </div>
              <p className="text-2xl font-bold text-white">{count.toLocaleString()}</p>
              <p className="text-xs text-gray-400 mt-0.5">{type.replace("Tipo ", "T")}</p>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Total bar */}
      <Card className="p-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-500">
              <BarChart3 className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="text-sm text-gray-400">Total registros de detalle</p>
              <p className="text-2xl font-bold text-white">
                {result.total_records.toLocaleString()}
              </p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-sm text-gray-400">Tamaño</p>
            <p className="text-lg font-semibold text-white">
              {formatBytes(result.size_bytes)}
            </p>
          </div>
        </div>
      </Card>

      {/* Preview */}
      <Card>
        <div className="px-6 py-3 border-b border-white/10 flex items-center gap-2">
          <FileText className="w-4 h-4 text-gray-400" />
          <span className="text-sm font-medium text-gray-300">
            Vista previa ({previewLines.length} líneas)
          </span>
        </div>
        <div className="p-4 overflow-x-auto">
          <pre className="text-xs font-mono text-gray-300 leading-relaxed whitespace-pre">
            {result.content_preview}
          </pre>
        </div>
      </Card>
    </motion.div>
  );
}
