"use client";

import { useState, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  FileText,
  Zap,
  ArrowRight,
  Loader2,
  CheckCircle2,
  AlertCircle,
  Download,
  RotateCcw,
  ScrollText,
} from "lucide-react";
import { FileUpload } from "@/components/FileUpload";
import { ReportPreview } from "@/components/ReportPreview";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { generateReport, downloadLatest } from "@/lib/api";
import { cn } from "@/lib/utils";

type Step = "upload" | "processing" | "result";

interface ReportResult {
  filename: string;
  total_records: number;
  records_by_type: Record<string, number>;
  size_bytes: number;
  content_preview: string;
}

export default function Home() {
  const [step, setStep] = useState<Step>("upload");
  const [filesReady, setFilesReady] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState<ReportResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [progressMessage, setProgressMessage] = useState("");

  const handleFilesChange = useCallback(() => {
    // La verificación se maneja desde el backend al hacer generate
  }, []);

  const handleGenerate = async () => {
    setProcessing(true);
    setError(null);
    setStep("processing");
    setProgressMessage("Leyendo archivos fuente...");

    try {
      // Pequeña pausa para UX
      await new Promise((r) => setTimeout(r, 800));
      setProgressMessage("Procesando datos y generando registros...");

      const report = await generateReport();
      setResult(report);
      setStep("result");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al generar reporte");
      setStep("upload");
    } finally {
      setProcessing(false);
    }
  };

  const handleDownload = async () => {
    try {
      // Intentar descarga directa abriendo en nueva pestaña
      const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8008";
      const filename = result?.filename || "";
      const url = `${API_BASE}/api/download/${filename}`;
      
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.target = "_blank";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
    } catch {
      console.error("Error al descargar");
    }
  };

  const handleReset = () => {
    setStep("upload");
    setResult(null);
    setError(null);
  };

  return (
    <div className="min-h-screen bg-[#0a0a1a] relative overflow-hidden">
      {/* Background effects */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -left-40 w-96 h-96 bg-emerald-500/10 rounded-full blur-3xl" />
        <div className="absolute -bottom-40 -right-40 w-96 h-96 bg-teal-500/10 rounded-full blur-3xl" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-emerald-500/5 rounded-full blur-3xl" />
      </div>

      {/* Content */}
      <div className="relative z-10 max-w-5xl mx-auto px-4 py-12">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-500 mb-6 shadow-xl shadow-emerald-500/25 animate-float">
            <FileText className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-4xl md:text-5xl font-bold text-white mb-3">
            Generador de Reporte
          </h1>
          <p className="text-lg text-gray-400 max-w-2xl mx-auto">
            Resolución 2175 de 2015 — Ministerio de Salud y Protección Social
          </p>
          <div className="flex items-center justify-center gap-2 mt-4">
            <span className="px-3 py-1 text-xs font-medium rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              REC165ATGE
            </span>
            <ArrowRight className="w-3 h-3 text-gray-600" />
            <span className="px-3 py-1 text-xs font-medium rounded-full bg-blue-500/10 text-blue-400 border border-blue-500/20">
              TXF Format
            </span>
          </div>
        </motion.div>

        {/* Main content */}
        <AnimatePresence mode="wait">
          {step === "upload" && (
            <motion.div
              key="upload"
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              className="space-y-6"
            >
              <Card>
                <CardContent className="p-6 md:p-8">
                  <FileUpload onFilesChange={handleFilesChange} />
                </CardContent>
              </Card>

              {error && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 flex items-start gap-3"
                >
                  <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="text-sm font-medium text-red-300">
                      Error al generar
                    </p>
                    <p className="text-sm text-red-400/80">{error}</p>
                  </div>
                </motion.div>
              )}

              <div className="text-center">
                <Button
                  size="lg"
                  onClick={handleGenerate}
                  loading={processing}
                  className="min-w-[200px]"
                >
                  {processing ? (
                    "Generando..."
                  ) : (
                    <>
                      <Zap className="w-5 h-5" />
                      Generar Reporte
                    </>
                  )}
                </Button>
                <p className="text-xs text-gray-500 mt-3">
                  Los archivos se procesan localmente. Ningún dato se envía a servidores externos.
                </p>
              </div>
            </motion.div>
          )}

          {step === "processing" && (
            <motion.div
              key="processing"
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.9 }}
              className="text-center py-20"
            >
              <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-emerald-500/10 mb-6 animate-pulse-glow">
                <Loader2 className="w-10 h-10 text-emerald-400 animate-spin" />
              </div>
              <h3 className="text-xl font-bold text-white mb-2">
                Generando reporte
              </h3>
              <p className="text-gray-400">{progressMessage}</p>
              <div className="mt-8 max-w-md mx-auto">
                <div className="h-1.5 rounded-full bg-white/10 overflow-hidden">
                  <motion.div
                    className="h-full bg-gradient-to-r from-emerald-500 to-teal-500 rounded-full"
                    initial={{ width: "0%" }}
                    animate={{ width: "100%" }}
                    transition={{ duration: 4, ease: "easeInOut" }}
                  />
                </div>
                <div className="flex justify-between mt-2 text-xs text-gray-500">
                  <span>Leyendo archivos</span>
                  <span>Generando registros</span>
                  <span>Listo</span>
                </div>
              </div>
            </motion.div>
          )}

          {step === "result" && result && (
            <motion.div
              key="result"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
            >
              <ReportPreview result={result} onDownload={handleDownload} />

              <div className="flex justify-center mt-8">
                <Button variant="secondary" onClick={handleReset}>
                  <RotateCcw className="w-4 h-4" />
                  Nuevo reporte
                </Button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Footer */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1 }}
          className="text-center mt-16 pb-8"
        >
          <p className="text-xs text-gray-600">
            Resolución 2175 de 2015 — Anexo Técnico para el reporte de atenciones en salud
          </p>
          <p className="text-xs text-gray-700 mt-1">
            REC165ATGE · IPS → SISPRO · Ministerio de Salud y Protección Social
          </p>
        </motion.div>
      </div>
    </div>
  );
}
