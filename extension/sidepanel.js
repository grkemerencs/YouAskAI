document.getElementById('askBtn').addEventListener('click', async () => {
  const question = document.getElementById('question').value;
  const responseDiv = document.getElementById('response');
  const loadingDiv = document.getElementById('loading');

  loadingDiv.style.display = 'block';
  responseDiv.innerText = '';

  // Aktif tab'ı bul
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

  // Content script'e mesaj atıp verileri iste
  chrome.tabs.sendMessage(tab.id, { action: "captureData" }, async (data) => {
    if (!data || data.error) {
      responseDiv.innerText = "Hata: Video verisi alınamadı.";
      return;
    }

    try {
      // Backend'e gönder
      const res = await fetch('http://localhost:8000/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: question,
          videoId: data.videoId,
          currentTime: data.currentTime,
          image: data.screenshot // Base64 string
        })
      });
      
      const result = await res.json();
      loadingDiv.style.display = 'none';
      responseDiv.innerText = result.answer;

    } catch (err) {
      loadingDiv.style.display = 'none';
      responseDiv.innerText = "Sunucu hatası: " + err.message;
    }
  });
});