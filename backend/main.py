from fastapi import FastAPI
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
import google.generativeai as genai
import os
from dotenv import load_dotenv
import base64
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

# Gemini API Ayarları
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-flash')  # Hızlı model

app = FastAPI()
origins = [
    "http://localhost",
    "http://localhost:8000",
    # Chrome uzantıları için, uzantı kimliğini buraya eklemek daha güvenlidir.
    # Ancak şimdilik debug amaçlı tüm kaynaklara (*) izin verelim.
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins, # Hangi alanlardan gelen isteklere izin verileceği
    allow_credentials=True,
    allow_methods=["*"],    # Tüm metodlara (OPTIONS, POST, GET, vb.) izin ver
    allow_headers=["*"],    # Tüm başlıklara izin ver
)
#
# Frontend'den gelecek veri modeli
class RequestData(BaseModel):
    question: str
    videoId: str
    currentTime: float
    image: str  # Base64 formatında gelecek


@app.post("/analyze")
async def analyze_video(data: RequestData):
    print("\n\n--- GEMINI ANALİZİ BAŞLADI ---")

    # 1. Veri Hazırlığı
    transcript_text = "(Transkript alınamadı veya yok)"
    start_time = max(0, data.currentTime - 30)  # Son 30 saniye + 10 saniye aralığı

    # 2. Transkripti Çek, Odak Cümlesini Bul ve Filtrele
    transcript_text = "(Transkript alınamadı veya yok)"
    focus_phrase = "(Odak cümlesi bulunamadı)"  # ⬅️ Yeni değişken
    start_time = max(0, data.currentTime - 30)

    try:
        yt_api = YouTubeTranscriptApi()
        transcript_list = yt_api.list(data.videoId)
        transcript_object = transcript_list.find_transcript(['tr', 'en'])
        transcript_content = transcript_object.fetch()

        # A. Odak Cümlesini Bul
        for item in transcript_content:
            # Eğer o anki zaman (currentTime) cümlenin başlangıcı ile bitişi arasındaysa (start + duration)
            if item.start <= data.currentTime < item.start + item.duration:
                focus_phrase = item.text
                break

        # B. Çevreleyen Transkript Bağlamını Filtrele (Son 30sn + 10sn)
        relevant_lines = [
            item.text for item in transcript_content
            if start_time <= item.start <= data.currentTime + 10
        ]
        transcript_text = " ".join(relevant_lines)

        print(f"✅ Transkript çekildi. Odak Cümlesi: '{focus_phrase}'")
        print(f"Kullanılan Transkript Örnek: {transcript_text[:100]}...")

    except Exception as e:
        print(f"❌ HATA: Transkript API Hatası: {str(e)}")

    # 3. Görüntüyü İşle (Base64 -> Byte)
    img_data = None
    mime_type = "image/jpeg"
    file_path = "temp_screenshot.png"  # ⬅️ Kaydedilecek dosya yolu

    try:
        # Base64 string'i alıp byte formatına çevir
        # "data:image/jpeg;base64," kısmını temizle
        img_data_raw = data.image.split(',')[1]
        img_data = base64.b64decode(img_data_raw)

        # Görüntüyü Yerel Olarak Kaydetme (EKLENEN KISIM)
        with open(file_path, "wb") as f:
            f.write(img_data)

        print(f"✅ Görüntü başarıyla byte formatına çözümlendi.")
        print(f"💾 Görüntü, '{file_path}' dosyasına kaydedildi. Boyut: {len(img_data)} bytes")

    except Exception as e:
        print(f"❌ HATA: Görüntü Çözümleme/Kaydetme Hatası: {str(e)}")
        # Görüntü çözümlenmezse img_data None kalır ve Gemini çağrısı sadece metinle devam eder.

    # 4. Gemini API Çağrısı
    if img_data:

        # Yapılandırılmış ve Temiz Prompt Metni
        prompt_text = (
            "Aşağıdaki video karesini ve metin bağlamını kullanarak, soruyu doğrudan ve net bir şekilde yanıtla. "
            "Cevabında transkriptten, görselden veya bu talimatlardan bahsetme. Yalnızca sorunun cevabını ver.\n\n"

            "## SORU\n"
            f"{data.question}\n\n"

            "## ODAK CÜMLE\n"
            f"'{focus_phrase}'\n\n"

            "## VİDEO TRANSKRİPT BAĞLAMI\n"
            f"{transcript_text}"
        )

        prompt_parts = [
            {"mime_type": mime_type, "data": img_data},
            prompt_text
        ]

    else:
        # Görüntü yoksa sadece metinle devam et
        prompt_text = (
            "Aşağıdaki metin bağlamını kullanarak, soruyu doğrudan ve net bir şekilde yanıtla. "
            "Cevabında transkriptten veya bu talimatlardan bahsetme. Yalnızca sorunun cevabını ver.\n\n"

            "## SORU\n"
            f"{data.question}\n\n"

            "## VİDEO TRANSKRİPT BAĞLAMI\n"
            f"{transcript_text}"
        )

        prompt_parts = [prompt_text]

    try:
        response = model.generate_content(prompt_parts)
        print("✅ Gemini API'den yanıt alındı.")

        # 5. Frontend'e Gemini Yanıtını Gönder
        return {"answer": response.text}

    except Exception as e:
        print(f"❌ HATA: Gemini API Çağrısı Başarısız: {str(e)}")
        # API hatası durumunda kullanıcıya hata mesajını döndür
        return {
            "answer": f"API Hatası: Gemini'ye bağlanılamadı. Anahtarınızı ve limitlerinizi kontrol edin. ({str(e)})"}

# Çalıştırmak için: uvicorn main:app --reload