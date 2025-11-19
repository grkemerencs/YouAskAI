// background.js

// Sekme her güncellendiğinde veya açıldığında çalışır
chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  // Sadece URL değiştiğinde kontrol et
  if (changeInfo.url) {
    // URL'de 'youtube.com/watch' varsa Side Panel'i etkinleştir
    if (tab.url && tab.url.includes("youtube.com/watch")) {
      chrome.sidePanel.setOptions({
        tabId,
        path: 'sidepanel.html',
        enabled: true 
      });
    } else {
      // Diğer sayfalarda pasif yap
      chrome.sidePanel.setOptions({
        tabId,
        enabled: false
      });
    }
  }
});