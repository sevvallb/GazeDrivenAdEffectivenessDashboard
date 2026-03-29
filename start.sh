#!/bin/bash

# Gaze-Driven Ad Effectiveness Dashboard - Başlatma Scripti
# Frontend (Angular) ve Backend (FastAPI) aynı anda başlatılır.

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "🚀 Gaze Dashboard başlatılıyor..."
echo ""

# Frontend (Angular) - arka planda başlat
echo "🌐 Frontend başlatılıyor (http://localhost:4200)..."
cd "$PROJECT_DIR/gaze-hmi"
npm start &
FRONTEND_PID=$!

# Backend'in başlaması için kısa bir bekleme
sleep 2

# Backend (FastAPI) - arka planda başlat
echo "⚙️  Backend başlatılıyor (http://localhost:8000)..."
cd "$PROJECT_DIR/gaze-backend"
uvicorn main:app --reload &
BACKEND_PID=$!

echo ""
echo "✅ Her iki servis de başlatıldı!"
echo "   Frontend: http://localhost:4200"
echo "   Backend:  http://localhost:8000"
echo ""
echo "Durdurmak için Control+C basın."

# Control+C ile her iki servisi de durdur
cleanup() {
    echo ""
    echo "🛑 Servisler durduruluyor..."
    kill $FRONTEND_PID 2>/dev/null
    kill $BACKEND_PID 2>/dev/null
    wait $FRONTEND_PID 2>/dev/null
    wait $BACKEND_PID 2>/dev/null
    echo "✅ Tüm servisler durduruldu."
    exit 0
}

trap cleanup SIGINT SIGTERM

# Her iki process bitene kadar bekle
wait
