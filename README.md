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

```bash
pip3 install customtkinter psutil matplotlib pillow