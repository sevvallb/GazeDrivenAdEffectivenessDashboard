import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))


def generate_ad_report(ad_id: str, session_count: int, avg_metrics: dict, roi_scores: dict) -> str:
    """
    Generate an AI-based ad effectiveness report using Gemini.
    
    Args:
        ad_id: The advertisement identifier
        session_count: Total number of sessions analyzed
        avg_metrics: Averaged metrics across all sessions
        roi_scores: Averaged ROI interest scores
    
    Returns:
        Generated report text from Gemini
    """
    
    # Build ROI section
    roi_text = ""
    if roi_scores:
        roi_lines = [f"  - {name}: {score:.2f}" for name, score in roi_scores.items()]
        roi_text = "\n".join(roi_lines)
    else:
        roi_text = "  ROI verileri mevcut değil."

    prompt = f"""
Sen bir reklam etkinliği analiz uzmanısın. Aşağıda bir reklama ait çoklu kullanıcı göz takibi (eye-tracking) verilerinin ortalamaları verilmiştir. Bu verileri analiz ederek kapsamlı bir rapor oluştur.

## Reklam Bilgileri
- Reklam ID: {ad_id}
- Toplam Oturum (Kullanıcı) Sayısı: {session_count}

## Ortalama Metrikler ({session_count} kullanıcı ortalaması)
- Toplam Fiksasyon Süresi: {avg_metrics.get('total_fixation_duration', 0):.2f} ms
- Ortalama Fiksasyon Süresi: {avg_metrics.get('avg_fixation_duration', 0):.2f} ms
- Fiksasyon Sayısı: {avg_metrics.get('fixation_count', 0):.1f}
- Sakkad Sayısı: {avg_metrics.get('saccade_count', 0):.1f}
- Isı Haritası Entropisi: {avg_metrics.get('heatmap_entropy', 0):.4f}

## ROI (İlgi Bölgesi) Performans Skorları
{roi_text}

## Lütfen aşağıdaki 7 başlıkta detaylı analiz ve çıkarımlar yap:

### 1. Reklamın Genel Dikkat Çekme Düzeyi
Fiksasyon sayısı, süresi ve entropi değerlerine dayanarak reklamın dikkat çekme gücünü değerlendir.

### 2. Kullanıcıların Görsel Üzerinde Yoğunlaştığı Bölgeler
ROI skorlarına ve fiksasyon verilerine dayanarak en çok dikkat çeken bölgeleri belirle.

### 3. Dikkat Dağılımı ve Tasarımın Yönlendirme Başarısı
Entropi değeri ve sakkad sayısına dayanarak dikkat dağılımının ne kadar kontrollü olduğunu değerlendir.

### 4. Önemli Bölgelerin Performansı (Logo, Ürün, Fiyat Bilgisi vb.)
ROI skorlarını kullanarak kritik bölgelerin performansını analiz et.

### 5. Düşük İlgi Gören veya Görsel Karmaşa Yaratan Alanlar
Düşük ROI skorları ve yüksek entropi bölgelerini belirle.

### 6. Reklamın Geliştirilmesine Yönelik Tasarımsal Öneriler
Verilere dayalı somut tasarım önerileri sun.

### 7. Kullanıcı Davranışlarındaki Ortak Paternlerin Yorumlanması
Ortalama değerlerden yola çıkarak kullanıcı davranışlarındaki ortak eğilimleri belirle.

Her başlık için açıklayıcı ve profesyonel bir dil kullan. Rapor Türkçe olmalı.

ÖNEMLİ: Yanıtında kesinlikle Markdown formatı kullanma. Yıldız (*), çift yıldız (**), hashtag (#) gibi Markdown işaretleri kullanma. Düz metin (plain text) olarak yaz. Başlıkları büyük harfle yaz ve altına geç.
"""

    model = genai.GenerativeModel("gemini-2.5-flash")
    
    response = model.generate_content(prompt)
    
    return response.text
