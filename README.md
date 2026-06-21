# ⚡ macStat Pro - System & Network Monitor

macStat Pro, macOS işletim sistemli bilgisayarlar için geliştirilmiş, donanım sensör verilerini ve anlık ağ trafiğini canlı grafiklerle takip etmenizi sağlayan modern ve ferah (Light Mode) arayüze sahip bir sistem izleme aracıdır.

## 🚀 Özellikler

- **Canlı Donanım Takibi:** CPU ve GPU çekirdek sıcaklıklarını anlık olarak izleme.
- **Sistem Fan Hızı:** Fan dönüş hızını (RPM) gerçek zamanlı grafik üzerinden görme.
- **CPU Throttling Kontrolü:** İşlemcinin sıcaklığa bağlı olarak hız sınırlandırması (Throttling) uygulayıp uygulamadığını (Plimit) tespit etme.
- **Ağ Bağlantı Durumu:** Ethernet, Wi-Fi ve Bluetooth bağlantı durumlarını (SSID bilgisi dahil) anlık kontrol etme.
- **Ayrı Ağ Grafikeri:** Hem Ethernet hem de Wi-Fi arayüzleri için ayrı ayrı **Download** ve **Upload** hızlarını MB/s cinsinden Gauge (Pasta) grafiklerle canlı izleme.
- **Kullanıcı Dostu Arayüz:** `CustomTkinter` tabanlı, gözü yormayan aydınlık tema tasarımı.

## 🛠️ Kullanılan Teknolojiler

- **Python 3.14+**
- **CustomTkinter** (Modern UI Bileşenleri)
- **Matplotlib** (Canlı Gösterge Grafikleri)
- **Psutil** (Sistem ve Ağ Veri Analizi)

## 📦 Kurulum ve Çalıştırma

Projenin çalışabilmesi için gerekli kütüphaneleri yükleyin:

pip3 install customtkinter psutil matplotlib pillow

Ardından uygulamayı terminal üzerinden doğrudan başlatabilirsiniz:

python3 macstat.py

## 🍏 Mac Uygulaması (.app) Olarak Derleme

Projeyi Python bağımlılığı olmadan, çift tıklanabilir bağımsız bir macOS uygulaması haline getirmek isterseniz `pyinstaller` kullanabilirsiniz. Proje dizininde şu komutu çalıştırmanız yeterlidir:

pyinstaller --noconfirm --onedir --windowed --icon="macstat.icns" "macstat.py"

*Derleme tamamlandıktan sonra `dist` klasörü içerisinde oluşan `macstat.app` uygulamasını kullanabilirsiniz.*

## ⚠️ Yetkilendirme (Sudo) Hakkında Önemli Not

Apple'ın güvenlik mimarisi gereği, SMC donanım sensörlerinden (CPU/GPU Sıcaklığı, Fan RPM vb.) anlık veri okuyabilmek için sistemdeki `powermetrics` aracının root (sudo) yetkisiyle çalışması gerekmektedir.

- Uygulama ilk açıldığında macOS'in kendi yerel ve güvenli penceresi üzerinden sadece bir kereliğine sistem şifrenizi ister.
- Girdiğiniz şifre sadece o oturum boyunca arka planda komutlara yetki vermek amacıyla RAM üzerinde tutulur; kesinlikle hiçbir yere kaydedilmez veya dışarı aktarılmaz.
- Eğer şifre girmeyi reddederseniz uygulama çökmeksizin ağ verilerini (Download/Upload) göstermeye devam eder, sadece donanım sıcaklık sensörleri sıfır (0) olarak kalır.

## 📸 Ekran Görüntüleri

![macStat Pro Ekran Görüntüsü](https://www.mehmetsalkim.com.tr/github/macstat.png)

## 🤝 Katkıda Bulunma

Bu proje açık kaynaklıdır (Open Source). Kodu geliştirmek, hata bildirmek veya yeni donanım sensörleri eklemek isterseniz lütfen bir Pull Request oluşturmaktan veya Issue açmaktan çekinmeyin. Fikirleriniz ve katkılarınız değerlidir.

## 👨‍💻 Geliştirici

**Mehmet SALKIM** 🌐 [mehmetsalkim.com.tr](https://www.mehmetsalkim.com.tr)  
✉️ [mehmetsalkim@gmail.com](mailto:mehmetsalkim@gmail.com)

---
*Copyright © 2026 mehmetsalkim.com.tr - Tüm Hakları Saklıdır.*