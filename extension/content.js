chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  // LOG 1: Mesajın alınıp alınmadığını kontrol et
  console.log("--- CONTENT.JS BAŞLANGIÇ ---");
  console.log("LOG 1: Side Panel'den 'captureData' mesajı alındı.");

  if (request.action === "captureData") {
    const video = document.querySelector("video");

    // LOG 2: Video elementinin bulunup bulunmadığını kontrol et
    if (!video) {
      console.error("LOG 2 HATA: document.querySelector('video') NULL döndü.");
      console.error("LOG 2 HATA: Lütfen bir YouTube izleme sayfasında (youtube.com/watch?v=...) olduğunuzdan emin olun.");
      sendResponse({ error: "Video bulunamadı" });
      console.log("--- CONTENT.JS SON ---");
      return;
    }

    // --- Başarılı: Video bulunduysa burası çalışır ---
    console.log("LOG 2 BAŞARILI: Video elementi bulundu.", video);
    
    // Ekran Görüntüsü Al (Canvas yöntemi)
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const screenshotUrl = canvas.toDataURL("image/jpeg", 0.7);

    // Zaman ve URL bilgisini al
    const currentTime = video.currentTime;
    const videoId = new URLSearchParams(window.location.search).get("v");

    // LOG 3: Tüm verilerin doğru toplanıp toplanmadığını kontrol et
    console.log("LOG 3: currentTime değeri:", currentTime);
    console.log("LOG 3: videoId değeri:", videoId);
    console.log("LOG 3: Screenshot Base64 uzunluğu:", screenshotUrl.length);

    if (!videoId) {
      console.error("LOG 4 HATA: Video ID bulunamadı. URL'de 'v=' parametresi yok.");
      sendResponse({ error: "Video ID bulunamadı" });
      return;
    }

    console.log("LOG 5: Tüm veriler başarıyla toplanıp Side Panel'e gönderiliyor.");
    
    sendResponse({
      screenshot: screenshotUrl,
      currentTime: currentTime,
      videoId: videoId
    });
  }
  return true;
});