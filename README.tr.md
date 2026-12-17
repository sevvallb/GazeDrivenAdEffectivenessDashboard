<p align="center">
  <img src="https://img.shields.io/badge/Angular-20-DD0031?logo=angular&logoColor=white" alt="Angular 20" />
  <img src="https://img.shields.io/badge/FastAPI-0.104-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/PyTorch-1D--CNN-EE4C2C?logo=pytorch&logoColor=white" alt="PyTorch" />
  <img src="https://img.shields.io/badge/ONNX_Runtime-inference-005CED?logo=onnx&logoColor=white" alt="ONNX Runtime" />
  <img src="https://img.shields.io/badge/MongoDB-Atlas-47A248?logo=mongodb&logoColor=white" alt="MongoDB Atlas" />
  <img src="https://img.shields.io/badge/Gemini_AI-2.5_Flash-4285F4?logo=google&logoColor=white" alt="Gemini AI" />
  <img src="https://img.shields.io/badge/WebGazer.js-Eye_Tracking-FF6F00" alt="WebGazer.js" />
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT" />
</p>

<p align="center"><a href="README.md">English</a> · <b>Türkçe</b></p>

# 👁️ Gaze-Driven Ad Effectiveness Dashboard

**Webcam tabanlı göz takibi (eye-tracking) kullanarak reklam etkinliğini ölçen, analiz eden ve Gemini AI destekli raporlar üreten tam kapsamlı bir web uygulaması.**

Kullanıcıların webcam aracılığıyla bakış noktaları toplanan bu sistem, I-VT (Velocity-Threshold) algoritması ile fiksasyon/sakkad sınıflandırması yapar, ısı haritası oluşturur, Shannon entropisi ile dikkat dağılımını analiz eder ve Google Gemini AI ile otomatik reklam etkinliği raporları üretir.

---

## 📸 Ekran Görüntüleri

> Proje çalıştırıldıktan sonra aşağıdaki sayfalara erişilebilir.

| Sayfa | Açıklama |
|-------|----------|
| `/login` | Rol seçimi (Kullanıcı / Admin girişi) |
| `/main` | Reklam seçim ekranı |
| `/calibration` | 9 noktalı göz kalibrasyonu |
| `/heatmap` | Gerçek zamanlı ısı haritası görüntüleme |
| `/admin` | Admin dashboard — oturum yönetimi ve metrikler |
| `/roi-editor` | Özel ROI (İlgi Bölgesi) tanımlama editörü |
| `/ml` | AI Rapor üretimi ve e-posta gönderimi |

---

## 🏗️ Mimari

```
GazeDrivenAdEffectivenessDashboard/
├── CNN_model/             # Fiksasyon/sakkad sınıflandırıcı (PyTorch)
│   ├── data_loader.py     # GazeBase okuma, kayan pencere, kişiye göre bölme
│   ├── model.py           # 1D-CNN ve BiLSTM
│   ├── train.py           # Eğitim
│   ├── evaluate.py        # Değerlendirme ve grafikler
│   ├── export_onnx.py     # ONNX dışa aktarma
│   ├── colab_training.ipynb
│   └── checkpoints/       # Eğitilmiş model, ONNX dosyası, sonuçlar
│
├── gaze-backend/          # FastAPI REST API (Python)
│   ├── main.py            # Uygulama giriş noktası
│   ├── database/          # MongoDB Atlas bağlantısı
│   ├── models/            # Pydantic veri modelleri
│   ├── routes/            # API endpoint'leri
│   │   ├── auth.py        # JWT kimlik doğrulama
│   │   ├── session.py     # Oturum CRUD işlemleri
│   │   ├── roi.py         # ROI yönetimi
│   │   ├── report.py      # AI rapor üretimi & e-posta
│   │   └── settings.py    # I-VT / CNN sınıflandırıcı seçimi
│   ├── services/          # İş mantığı servisleri
│   │   ├── gemini_service.py   # Google Gemini AI entegrasyonu
│   │   └── email_service.py    # Gmail SMTP e-posta gönderimi
│   └── utils/             # Yardımcı araçlar
│       ├── gaze_processing.py  # I-VT algoritması & entropi hesaplama
│       ├── cnn_classifier.py   # ONNX Runtime ile CNN çıkarımı
│       └── jwt.py              # JWT token işlemleri
│
├── gaze-hmi/              # Angular 20 Frontend (SSR destekli)
│   ├── src/app/
│   │   ├── pages/         # Sayfa bileşenleri
│   │   │   ├── login/            # Giriş & rol seçimi
│   │   │   ├── main/             # Reklam seçim ekranı
│   │   │   ├── calibration/      # 9 noktalı kalibrasyon
│   │   │   ├── heatmap/          # Isı haritası görüntüleme
│   │   │   ├── admin-dashboard/  # Yönetici paneli
│   │   │   ├── roi-editor/       # ROI düzenleme aracı
│   │   │   ├── ml/               # AI rapor sayfası
│   │   │   ├── metrics/          # Metrik görüntüleme
│   │   │   └── dashboard/        # Dashboard
│   │   ├── services/      # Angular HTTP servisleri
│   │   ├── guards/        # Route koruyucuları (Auth & Admin)
│   │   └── gaze-dashboard/ # WebGazer.js bileşeni
│   └── public/
│       ├── ads/           # Örnek reklam görselleri
│       └── js/            # WebGazer.js, heatmap.js, kalibrasyon betikleri
│
├── setup.sh / setup.bat   # Hızlı kurulum betikleri
├── start.sh / start.bat   # Backend + frontend başlatma
├── README.md              # İngilizce README
└── README.tr.md           # Türkçe README (bu dosya)
```

---

## ✨ Özellikler

### 🎯 Göz Takibi & Analiz
- **WebGazer.js** ile webcam tabanlı gerçek zamanlı göz takibi
- **9 noktalı kalibrasyon** sistemi ile hassas bakış tespiti
- **I-VT (Velocity-Threshold) Algoritması** ile fiksasyon ve sakkad sınıflandırması
- **Shannon Entropisi** ile bakış dağılımı analizi (10×10 grid)
- **Isı haritası** (heatmap.js) ile görsel bakış yoğunluğu gösterimi

### 📊 ROI (İlgi Bölgesi) Analizi
- **Özel ROI editörü** — reklam üzerinde sürükle-bırak ile ilgi bölgeleri tanımlama
- **3×3 grid tabanlı** otomatik ROI skorlaması (varsayılan)
- **Normalize koordinat sistemi** ile esnek ROI eşleştirme
- Bölge bazlı fiksasyon sayısı ve ilgi skoru hesaplama

### 🤖 Gemini AI Rapor Üretimi
- **Google Gemini 2.5 Flash** modeli ile otomatik etkinlik raporu
- Çoklu oturum verilerini agrege ederek kapsamlı analiz
- 7 başlıklı detaylı rapor: dikkat çekme düzeyi, yoğunlaşma bölgeleri, tasarım önerileri vb.
- Minimum 31 oturum verisi ile rapor üretimi
- Oluşturulan raporlar MongoDB'de kalıcı olarak saklanır

### 📧 E-posta Entegrasyonu
- Gmail SMTP ile raporların e-posta olarak gönderimi
- Profesyonel HTML e-posta şablonu
- E-posta adresi yönetimi (kaydetme, listeleme, silme)

### 🔐 Kimlik Doğrulama & Yetkilendirme
- **JWT (JSON Web Token)** tabanlı kimlik doğrulama
- **bcrypt** ile şifre hashleme
- **Rol bazlı erişim kontrolü** — `admin` ve `user` rolleri
- Route guard'ları ile sayfa erişim koruması
- Anonim kullanıcılar için otomatik `user` rolü atama

### 📱 Modern Frontend
- **Angular 20** ile component-based mimari
- **Server-Side Rendering (SSR)** desteği
- Responsive tasarım
- **SweetAlert2** ile kullanıcı dostu bildirimler
- **html2canvas** ile ekran görüntüsü alma

---

## 🚀 Kurulum

### Gereksinimler

| Araç | Minimum Versiyon |
|------|-----------------|
| **Python** | 3.10+ |
| **Node.js** | 18+ |
| **npm** | 9+ |
| **MongoDB Atlas** | Free Tier yeterli |

### 1. Projeyi Klonlayın

```bash
git clone https://github.com/sevvallb/GazeDrivenAdEffectivenessDashboard.git
cd GazeDrivenAdEffectivenessDashboard
```

> [!TIP]
> Hızlı kurulum için hazır betikler var: macOS/Linux'ta `./setup.sh` ardından `./start.sh`, Windows'ta `setup.bat` ardından `start.bat`. Aşağıdaki adımlar elle kurulum içindir.

### 2. Backend Kurulumu

```bash
cd gaze-backend

# Sanal ortam oluşturun (opsiyonel ama önerilir)
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Bağımlılıkları yükleyin
pip install -r requirements.txt

# Ortam değişkenlerini yapılandırın
cp .env_exp .env
```

`.env` dosyasını düzenleyin ve aşağıdaki değişkenleri doldurun:

```env
# MongoDB Atlas bağlantı dizesi (zorunlu)
MONGODB_URL=mongodb+srv://<kullanıcı>:<şifre>@<cluster>.mongodb.net/

# JWT imzalama anahtarı (zorunlu, rastgele uzun bir değer kullanın)
SECRET_KEY=change_me

# İlk çalıştırmada oluşturulan admin hesabı
DEFAULT_ADMIN_USERNAME=admin
DEFAULT_ADMIN_PASSWORD=guclu_bir_sifre

# Gemini AI API anahtarı (rapor üretimi için)
GEMINI_API_KEY=your_gemini_api_key

# Gmail SMTP (e-posta gönderimi için)
SMTP_EMAIL=your_email@gmail.com
SMTP_PASSWORD=your_app_password
```

> [!TIP]
> Gmail App Password almak için: **Google Hesabı → Güvenlik → 2 Adımlı Doğrulama → Uygulama Şifreleri**

```bash
# Sunucuyu başlatın
uvicorn main:app --reload
```

Backend `http://localhost:8000` adresinde çalışacaktır.

- 📖 Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)
- 📖 ReDoc: [http://localhost:8000/redoc](http://localhost:8000/redoc)

### 3. Frontend Kurulumu

```bash
cd gaze-hmi

# Bağımlılıkları yükleyin
npm install

# Geliştirme sunucusunu başlatın
npm start
```

Frontend `http://localhost:4200` adresinde çalışacaktır.

---

## 🔧 Kullanım

### Temel Akış

```mermaid
graph LR
    A[Rol Seçimi] --> B[Reklam Seçimi]
    B --> C[9 Nokta Kalibrasyon]
    C --> D[Göz Takibi & Isı Haritası]
    D --> E[Metrik Hesaplama]
    E --> F[Admin Dashboard]
    F --> G[AI Rapor Üretimi]
    G --> H[E-posta ile Gönderim]
```

1. **Giriş Yapın** — Kullanıcı olarak devam edin veya admin olarak giriş yapın
2. **Reklam Seçin** — Analiz edilecek reklamı belirleyin
3. **Kalibrasyon** — 9 noktaya tıklayarak göz takibini kalibre edin
4. **Göz Takibi** — Reklama bakın; sistem bakış verilerinizi toplayacaktır
5. **Sonuçları Görüntüleyin** — Isı haritası ve metrikleri inceleyin

### Admin İşlemleri

6. **ROI Tanımlayın** — Reklam üzerinde özel ilgi bölgeleri belirleyin
7. **AI Rapor Üretin** — Yeterli veri toplandığında (31+ oturum) Gemini AI ile rapor oluşturun
8. **E-posta Gönderin** — Raporu belirlenen e-posta adresine gönderin

### Admin Hesabı

Backend ilk çalıştığında `.env` dosyasındaki `DEFAULT_ADMIN_USERNAME` ve `DEFAULT_ADMIN_PASSWORD` değerleriyle bir admin hesabı oluşturur.

> [!CAUTION]
> Projeyi herkese açık bir yerde çalıştırmadan önce `DEFAULT_ADMIN_PASSWORD` ve `SECRET_KEY` değerlerini mutlaka değiştirin.

---

## 📡 API Referansı

### Kimlik Doğrulama

| Metod | Endpoint | Açıklama |
|-------|----------|----------|
| `POST` | `/api/auth/login` | Admin girişi, JWT token döner |
| `POST` | `/api/auth/verify` | Token doğrulama |
| `GET` | `/api/auth/user-role` | Anonim kullanıcı rolü |

### Oturumlar

| Metod | Endpoint | Açıklama |
|-------|----------|----------|
| `POST` | `/api/sessions/` | Yeni oturum oluştur |
| `POST` | `/api/sessions/{id}/process` | Göz verilerini işle & metrik hesapla |
| `GET` | `/api/sessions/{id}` | Oturum detayları |
| `GET` | `/api/sessions/{id}/metrics` | Oturum metrikleri |
| `GET` | `/api/sessions/` | Tüm oturumları listele |
| `DELETE` | `/api/sessions/{id}` | Oturum sil |

### ROI (İlgi Bölgeleri)

| Metod | Endpoint | Açıklama |
|-------|----------|----------|
| `GET` | `/api/rois/{ad_id}` | Reklama ait ROI'ları getir |
| `PUT` | `/api/rois/{ad_id}` | ROI'ları güncelle/oluştur |
| `GET` | `/api/rois/` | Tüm ROI tanımlarını listele |
| `DELETE` | `/api/rois/{ad_id}` | ROI'ları sil |

### Raporlar

| Metod | Endpoint | Açıklama |
|-------|----------|----------|
| `GET` | `/api/reports/eligible-ads` | Rapor üretilebilir reklamları listele |
| `POST` | `/api/reports/generate` | Gemini AI ile rapor üret & e-posta gönder |
| `GET` | `/api/reports/latest?ad_id=X` | En son raporu getir |
| `GET` | `/api/reports/emails` | Kayıtlı e-postaları listele |
| `POST` | `/api/reports/emails` | E-posta adresi kaydet |
| `DELETE` | `/api/reports/emails/{id}` | E-posta adresi sil |

### Ayarlar

| Metod | Endpoint | Açıklama |
|-------|----------|----------|
| `GET` | `/api/settings/` | Aktif sınıflandırıcıyı (I-VT / CNN) ve modelin yüklenip yüklenmediğini getir |
| `PUT` | `/api/settings/` | I-VT ile CNN arasında geçiş yap (`use_cnn`) |

---

## 🧠 Algoritmalar

### I-VT (Velocity-Threshold Identification)

Göz hareketlerini fiksasyon ve sakkad olarak sınıflandırmak için hız eşiği tabanlı algoritma:

- **Eşik değeri:** 0.5 px/ms (500 px/sn)
- **Hız < Eşik** → Fiksasyon (göz bir noktaya odaklanmış)
- **Hız ≥ Eşik** → Sakkad (gözün hızlı hareketi)

### 1D-CNN Sınıflandırıcı

I-VT'ye alternatif olarak, fiksasyon/sakkad ayrımı öğrenilmiş bir modelle de yapılabilir (admin panelinden seçilir).

- **Veri:** [GazeBase](https://doi.org/10.1038/s41597-021-00959-y) (EyeLink 1000, 1000 Hz, 322 katılımcı)
- **Girdi:** 50 örneklik pencere; x, y, dx, dy, hız, ivme özellikleri
- **Mimari:** 3 × [Conv1D → BatchNorm → ReLU] → global ortalama havuzlama → tam bağlantılı katmanlar (~45k parametre)
- **Çıkarım:** ONNX Runtime ile backend içinde CPU'da
- **Test sonucu:** doğruluk %97,98, makro F1 0,973 (ayrıntılar ve sınırlar için [İngilizce README](README.md#fixation--saccade-classification))

### Shannon Entropisi

Bakış dağılımının düzensizliğini ölçmek için:

```
H = -Σ p(i) × log₂(p(i))
```

- **Düşük entropi** → Odaklı bakış (belirli bölgelere yoğunlaşma)
- **Yüksek entropi** → Dağınık bakış (dikkat dağılımı)
- 10×10 grid üzerinde hesaplanır

### ROI Skorlama

- Her bölgedeki fiksasyon sayısı / toplam fiksasyon sayısı
- Normalize koordinat sistemi (0–1) ile cihaz bağımsız çalışma
- Özel veya 3×3 grid tabanlı otomatik bölgeleme

---

## 🛠️ Teknoloji Yığını

| Katman | Teknoloji |
|--------|-----------|
| **Frontend** | Angular 20, TypeScript, SSR |
| **Göz Takibi** | WebGazer.js (Ridge Regression) |
| **Isı Haritası** | heatmap.js |
| **Backend** | FastAPI, Uvicorn, Python 3.10+ |
| **Veritabanı** | MongoDB Atlas (PyMongo) |
| **Kimlik Doğrulama** | JWT (python-jose), bcrypt, passlib |
| **AI Motor** | Google Gemini 2.5 Flash |
| **E-posta** | Gmail SMTP (smtplib) |
| **UI Bileşenleri** | SweetAlert2, html2canvas |
| **Makine Öğrenmesi** | PyTorch (eğitim), ONNX Runtime (çıkarım), scikit-learn |
| **Veri İşleme** | NumPy |

---

## 📂 Ortam Değişkenleri

| Değişken | Açıklama | Zorunluluk |
|----------|----------|------------|
| `MONGODB_URL` | MongoDB Atlas bağlantı dizesi | ✅ Zorunlu |
| `DATABASE_NAME` | Veritabanı adı (varsayılan: `gaze_dashboard`) | Opsiyonel |
| `SECRET_KEY` | JWT imzalama anahtarı | ✅ Zorunlu |
| `DEFAULT_ADMIN_USERNAME` | İlk admin kullanıcı adı (varsayılan: `admin`) | Opsiyonel |
| `DEFAULT_ADMIN_PASSWORD` | İlk admin şifresi | Önerilir |
| `ALGORITHM` | JWT algoritması (varsayılan: `HS256`) | Opsiyonel |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token geçerlilik süresi (varsayılan: `1440`) | Opsiyonel |
| `FRONTEND_URL` | CORS için frontend URL'si | Opsiyonel |
| `GEMINI_API_KEY` | Google Gemini API anahtarı | Rapor için |
| `SMTP_EMAIL` | Gmail adresi | E-posta için |
| `SMTP_PASSWORD` | Gmail App Password | E-posta için |

---

## 📄 Lisans

Bu proje [MIT Lisansı](LICENSE) ile lisanslanmıştır.

**© 2026 Şevval Kolsuz**
