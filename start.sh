#!/bin/bash
# Script para iniciar backend y frontend
set -e

echo "🚀 Iniciando Generador de Reporte - Res. 2175/2015"
echo "=================================================="

# Iniciar backend
echo ""
echo "📡 Iniciando backend (FastAPI) en puerto 8000..."
cd "$(dirname "$0")/backend"
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Iniciar frontend
echo "🌐 Iniciando frontend (Next.js) en puerto 3000..."
cd "$(dirname "$0")/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ Servicios iniciados:"
echo "   Backend:  http://localhost:8000"
echo "   Backend docs: http://localhost:8000/docs"
echo "   Frontend: http://localhost:3000"
echo ""
echo "Presiona Ctrl+C para detener"

# Trap para detener ambos procesos
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" SIGINT SIGTERM

# Esperar
wait
