#!/bin/bash

# ============================================================
# Gaze-Driven Ad Effectiveness Dashboard - Kurulum Scripti
# ============================================================
# Bu script projeyi sıfırdan kurmak için gerekli tüm adımları
# otomatik olarak gerçekleştirir.
# ============================================================

set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo ""
echo "============================================"
echo "  🚀 Gaze Dashboard - Kurulum Başlıyor"
echo "============================================"
echo ""

# ----- 1. Python kontrolü -----
echo "📌 [1/6] Python kontrol ediliyor..."
if command -v python3 &>/dev/null; then
    PYTHON_VER=$(python3 --version 2>&1)
    echo -e "${GREEN}   ✅ $PYTHON_VER bulundu.${NC}"
else
    echo -e "${RED}   ❌ Python 3 bulunamadı!${NC}"
    echo "   Lütfen https://www.python.org/downloads/ adresinden Python 3 indirip kurun."
    echo "   NOT: Mac'te 'python' yerine 'python3' komutu kullanılır."
    exit 1
fi

# ----- 2. Python SSL sertifikaları -----
echo ""
echo "📌 [2/6] Python SSL sertifikaları kontrol ediliyor..."
PYTHON_MAJOR_MINOR=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
CERT_SCRIPT="/Applications/Python ${PYTHON_MAJOR_MINOR}/Install Certificates.command"
if [ -f "$CERT_SCRIPT" ]; then
    echo "   SSL sertifikaları yükleniyor (MongoDB Atlas bağlantısı için gerekli)..."
    bash "$CERT_SCRIPT" 2>/dev/null || true
    echo -e "${GREEN}   ✅ SSL sertifikaları yüklendi.${NC}"
else
    echo -e "${YELLOW}   ⚠️  Sertifika scripti bulunamadı, atlanıyor (zaten yüklenmiş olabilir).${NC}"
fi

# ----- 3. Homebrew kontrolü -----
echo ""
echo "📌 [3/6] Homebrew kontrol ediliyor..."
if command -v brew &>/dev/null; then
    echo -e "${GREEN}   ✅ Homebrew bulundu.${NC}"
else
    echo "   Homebrew bulunamadı, yükleniyor..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

    # Apple Silicon Mac'ler için brew PATH ekle
    if [ -f "/opt/homebrew/bin/brew" ]; then
        eval "$(/opt/homebrew/bin/brew shellenv)"
        echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
    fi
    echo -e "${GREEN}   ✅ Homebrew yüklendi.${NC}"
fi

# ----- 4. Node.js / npm kontrolü -----
echo ""
echo "📌 [4/6] Node.js ve npm kontrol ediliyor..."
if command -v node &>/dev/null && command -v npm &>/dev/null; then
    NODE_VER=$(node -v)
    NPM_VER=$(npm -v)
    echo -e "${GREEN}   ✅ Node.js $NODE_VER ve npm $NPM_VER bulundu.${NC}"
else
    echo "   Node.js bulunamadı, Homebrew ile yükleniyor..."
    brew install node
    echo -e "${GREEN}   ✅ Node.js ve npm yüklendi.${NC}"
fi

# ----- 5. Backend (Python) bağımlılıkları -----
echo ""
echo "📌 [5/6] Backend bağımlılıkları yükleniyor..."
cd "$PROJECT_DIR/gaze-backend"

# .env dosyası kontrolü
if [ ! -f ".env" ] && [ -f ".env_exp" ]; then
    echo "   .env dosyası bulunamadı, .env_exp dosyasından kopyalanıyor..."
    cp .env_exp .env
    echo -e "${YELLOW}   ⚠️  .env dosyası oluşturuldu. Lütfen MongoDB URL, API key vb. bilgileri güncelleyin.${NC}"
fi

pip3 install -r requirements.txt
echo -e "${GREEN}   ✅ Backend bağımlılıkları yüklendi.${NC}"

# ----- 6. Frontend (Angular) bağımlılıkları -----
echo ""
echo "📌 [6/6] Frontend bağımlılıkları yükleniyor..."
cd "$PROJECT_DIR/gaze-hmi"
npm install
echo -e "${GREEN}   ✅ Frontend bağımlılıkları yüklendi.${NC}"

# ----- Tamamlandı -----
echo ""
echo "============================================"
echo -e "  ${GREEN}✅ Kurulum tamamlandı!${NC}"
echo "============================================"
echo ""
echo "  Projeyi başlatmak için:"
echo "    ./start.sh"
echo ""
echo "  Veya ayrı ayrı:"
echo "    Frontend:  cd gaze-hmi && npm start"
echo "    Backend:   cd gaze-backend && uvicorn main:app --reload"
echo ""
