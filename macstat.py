#!/usr/bin/env python3

"""
=============================================================================
Proje Adı   : macStat Pro - System & Network Monitor
Geliştirici : Mehmet SALKIM
Web Sitesi  : https://www.mehmetsalkim.com.tr
Sürüm       : 1.0

Açıklama:
Bu araç, macOS işletim sistemleri için geliştirilmiş donanım ve ağ izleme 
yazılımıdır. CPU/GPU sıcaklıkları, sistem fan devri (RPM), işlemci kısıtlaması 
(throttling) ve ağ arayüzlerinin anlık veri akışlarını (Download/Upload) 
modern ve ferah bir arayüz (CustomTkinter) üzerinde Gauge grafikleri 
(Matplotlib) ile gösterir. 

Not: SMC donanım sensörlerine erişim için sistem (sudo) yetkisi gerektirir.
=============================================================================
"""

# --- GEREKLİ KÜTÜPHANELER ---
import os              # İşletim sistemi seviyesindeki işlemleri yönetmek için
import sys             # Sistem argümanları ve çıkış işlemleri için
import subprocess      # Terminal komutlarını Python içinden çalıştırmak için
import re              # Düzenli ifadeler (Regex) ile metin parçalamak için
import threading       # Arka planda donmayı önlemek için eşzamanlı işlem (Thread) yürütmek için
import time            # Döngülerde bekleme sürelerini ayarlamak için
import psutil          # Sistem kaynaklarını ve anlık ağ trafiğini okumak için
import webbrowser      # Arayüzdeki linklere tıklandığında tarayıcıyı açmak için

import tkinter as tk   # Temel arayüz pencere motoru
from tkinter import simpledialog  # Güvenli (işletim sistemine takılmayan) şifre sorma penceresi
import customtkinter as ctk       # Tkinter'ı modern, yuvarlak hatlı ve şık hale getiren kütüphane

# Matplotlib kütüphanesini Tkinter penceresi içine gömmek için gereken modüller
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

# --- ARAYÜZ TEMASI AYARLARI ---
# Uygulamanın varsayılan temasını aydınlık (light) ve buton renklerini mavi (blue) yapıyoruz
ctk.set_appearance_mode("light")  
ctk.set_default_color_theme("blue")


class MacStatApp(ctk.CTk):
    """Ana Uygulama Sınıfı - CustomTkinter (CTk) sınıfından miras alır."""
    
    def __init__(self):
        # Üst sınıfın (CTk) başlatıcı metodunu çağırarak ana pencereyi oluşturur
        super().__init__()

        # --- PENCERE TEMEL AYARLARI ---
        self.title("macStat Pro - System & Network Monitor") # Pencere başlığı
        self.geometry("1150x700")  # Pencerenin genişlik ve yükseklik ölçüleri
        self.resizable(False, False) # Kullanıcının pencere boyutunu değiştirmesini engeller

        # --- ANLIK VERİ DEPOSU (STATE) ---
        # Arka planda çekilen verilerin arayüze aktarılırken tutulduğu sözlük (dictionary) yapısı
        self.current_data = {
            "c_temp": 0.0, "g_temp": 0.0, "fan_rpm": 0, "fan_str": "N/A", "plimit": 0.0,
            "eth": "Kontrol Ediliyor...", "wifi": "Kontrol Ediliyor...", "bt": "Kontrol Ediliyor...",
            "eth_dl": 0.0, "eth_ul": 0.0,
            "wifi_dl": 0.0, "wifi_ul": 0.0
        }

        # Bilgisayarın aktif Wi-Fi ve Ethernet port numaralarını (en0, en1 vb.) bulur
        self.find_network_ports()

        # Görsel arayüz elemanlarını (butonlar, etiketler, grafikler) ekrana çizer
        self.setup_ui()

        # Pencerenin işletim sistemi tarafından tam olarak çizilmesini zorlar (Şifre kutusunun arkada kalmasını önler)
        self.update_idletasks()
        
        # Kullanıcıdan sadece 1 kez Mac şifresini güvenli bir şekilde ister ve hafızaya alır
        self.sudo_pwd = self.ask_mac_password()
        
        # --- ARKA PLAN İŞLEMLERİ (THREADING) ---
        # Veri çekme işlemi arayüzü dondurmasın diye ayrı bir iş parçacığında (Thread) başlatılır.
        # daemon=True: Ana program kapandığında bu işlemin de otomatik kapanmasını sağlar.
        self.update_thread = threading.Thread(target=self.fetch_data_loop, daemon=True)
        self.update_thread.start()
        
        # Arayüzdeki verileri ve grafikleri belirli aralıklarla yenileyecek döngüyü başlatır
        self.update_gui()

    def ask_mac_password(self):
        """Uygulamanın tam ortasında şifreyi maskeleyerek (*) güvenli bir pencere açar."""
        pwd = simpledialog.askstring(
            "macStat Pro - Yetkilendirme", 
            "SMC sensör verilerini (Sıcaklık/Fan) okuyabilmek için sistem (sudo) şifrenizi girin:", 
            show='*', # Girilen karakterlerin ekranda görünmesini engeller
            parent=self # Bu pencerenin ana uygulamanın üzerine ortalanmasını sağlar
        )
        # Kullanıcı iptale basarsa veya boş geçerse programın çökmemesi için boş string döndürür
        return pwd if pwd else ""

    def run_cmd(self, cmd):
        """Terminal komutlarını arka planda çalıştırıp çıktısını string olarak döndürür."""
        try:
            # subprocess.check_output komutu işletir, hataları (stderr) gizler ve sonucu utf-8 olarak çözer
            return subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode('utf-8')
        except:
            return "" # Komut başarısız olursa boş döner, program çökmez

    def find_network_ports(self):
        """Mac üzerindeki donanım portlarını tarayarak Wi-Fi ve Ethernet'in sistem adlarını (en0, en1) bulur."""
        hw_ports = self.run_cmd("networksetup -listallhardwareports")
        
        # Regex (Düzenli İfade) ile Wi-Fi arayüz ismini (Device) arar
        wifi_port = re.search(r"Hardware Port: Wi-Fi\nDevice: (\w+)", hw_ports)
        self.wifi_interface = wifi_port.group(1) if wifi_port else "en1" # Bulamazsa varsayılan en1
        
        # Aynı şekilde Ethernet arayüz ismini arar
        eth_port = re.search(r"Hardware Port: Ethernet\nDevice: (\w+)", hw_ports)
        self.eth_interface = eth_port.group(1) if eth_port else "en0" # Bulamazsa varsayılan en0

    def setup_ui(self):
        """Ana pencerenin içindeki tüm görsel yapıları (Sol metin paneli, sağ grafik paneli) inşa eder."""
        
        # --- EN ALT İMZA ALANI ---
        self.footer = ctk.CTkLabel(
            self, 
            text="Hazırlayan: Mehmet SALKIM", 
            font=ctk.CTkFont(size=13, weight="bold", underline=True), 
            text_color="#1f538d", 
            cursor="hand2" # Fare üzerine gelince el işareti çıkar
        )
        self.footer.pack(side="bottom", pady=10)
        # Linke tıklandığında tarayıcıda ilgili web sitesini açması için Event (Olay) bağlaması yapıyoruz
        self.footer.bind("<Button-1>", lambda e: webbrowser.open("https://www.mehmetsalkim.com.tr"))

        # --- SOL PANEL (METİNSEL VERİLER) ---
        self.left_frame = ctk.CTkFrame(self, width=330, corner_radius=15)
        self.left_frame.pack(side="left", fill="both", expand=False, padx=20, pady=(20, 5))

        self.title_label = ctk.CTkLabel(self.left_frame, text="⚡ macStat OsX", font=ctk.CTkFont(size=22, weight="bold"))
        self.title_label.pack(pady=(20, 10), padx=20, anchor="w")

        self.sep = ctk.CTkLabel(self.left_frame, text="────────────────────────", text_color="gray")
        self.sep.pack(padx=20, anchor="w")

        # Sol paneldeki metin satırlarını özel yardımcı fonksiyonumuz (create_stat_label) ile oluşturuyoruz
        self.lbl_cpu = self.create_stat_label(self.left_frame, "CPU Sıcaklığı:", "Yükleniyor...")
        self.lbl_gpu = self.create_stat_label(self.left_frame, "GPU Sıcaklığı:", "Yükleniyor...")
        self.lbl_fan = self.create_stat_label(self.left_frame, "Sistem Fan Hızı:", "Yükleniyor...")
        self.lbl_lim = self.create_stat_label(self.left_frame, "CPU Throttling:", "Yükleniyor...")

        self.net_title = ctk.CTkLabel(self.left_frame, text="🌐 BAĞLANTI DURUMU", font=ctk.CTkFont(size=14, weight="bold"), text_color="#1f538d")
        self.net_title.pack(pady=(30, 5), padx=20, anchor="w")

        self.lbl_eth = self.create_stat_label(self.left_frame, "Ethernet:", "Yükleniyor...")
        self.lbl_wifi = self.create_stat_label(self.left_frame, "Wi-Fi:", "Yükleniyor...")
        self.lbl_bt = self.create_stat_label(self.left_frame, "Bluetooth:", "Yükleniyor...")

        # --- SAĞ PANEL (MATPLOTLIB GRAFİKLERİ) ---
        self.right_frame = ctk.CTkFrame(self, corner_radius=15, fg_color="transparent")
        self.right_frame.pack(side="right", fill="both", expand=True, padx=(0, 20), pady=(20, 5))

        # Matplotlib ile 2 Satır, 4 Sütun (Toplam 8 Adet) grafik alanı (Axes) oluşturulur
        self.fig, self.axs = plt.subplots(2, 4, figsize=(9, 4.5), facecolor='#ebebeb')
        self.fig.tight_layout(pad=2.0) # Grafikler arası boşluğu ayarlar
        self.axes_flat = self.axs.flatten() # 2D grafikleri tek boyutlu listeye çevirir (Kolay erişim için)
        
        # Matplotlib figürünü Tkinter arayüzünün içine Canvas (Tuval) olarak gömeriz
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def create_stat_label(self, parent, text, placeholder):
        """Tekrar eden satır kodlarını azaltmak için tasarlanmış, başlık ve değer içeren UI oluşturucu."""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=20, pady=6)
        
        # Sol taraftaki başlık kısmı (Örn: "CPU Sıcaklığı:")
        lbl_title = ctk.CTkLabel(frame, text=text, font=ctk.CTkFont(size=13))
        lbl_title.pack(side="left")
        
        # Sağ taraftaki değişen değer kısmı (Örn: "65 °C")
        lbl_val = ctk.CTkLabel(frame, text=placeholder, font=ctk.CTkFont(size=13, weight="bold"), text_color="#1f77b4")
        lbl_val.pack(side="right")
        
        # Sadece değer kısmı sürekli güncelleneceği için onu geri döndürüyoruz
        return lbl_val

    def draw_gauge(self, ax, value, max_value, title, color, unit=""):
        """Matplotlib'in pasta grafiğini (Pie Chart) modifiye ederek Gauge (Hız Göstergesi) tasarımı yaratır."""
        ax.clear() # Grafiği temizle (Üst üste binmemesi için)
        
        # Değerlerin sınırları aşmasını engelleme mantığı
        val = min(float(value), float(max_value))
        val = max(0.0, val)
        rem = max_value - val # Boşta kalan (gri olacak) kısım

        # Pasta grafiğini çizme: colors=[Dolu Renk, Boş Renk], width ile simit (donut) görünümü verilir
        ax.pie([val, rem], colors=[color, '#d9d9d9'], startangle=90, counterclock=False, 
               wedgeprops=dict(width=0.25, edgecolor='white'))
        
        # Grafiğin üst başlığı
        ax.set_title(title, fontsize=6, fontweight='bold', color='#333333', pad=-5)
        
        # Değeri formatlayarak ortasına yazdırma işlemi
        if isinstance(value, float): display_val = f"{value:.1f}"
        else: display_val = str(value)
            
        ax.text(0, 0, f"{display_val}\n{unit}", ha='center', va='center', fontsize=6, fontweight='bold', color=color)

    def fetch_data_loop(self):
        """Arka planda sonsuz bir döngüde donanım sensörlerini ve ağ paketlerini okuyan ana motor."""
        
        # Ağ hızını hesaplayabilmek için önceki anın paket miktarlarını değişkene alıyoruz
        last_net_io = psutil.net_io_counters(pernic=True)
        last_eth = last_net_io.get(self.eth_interface, type('obj', (object,), {'bytes_recv': 0, 'bytes_sent': 0}))
        last_wifi = last_net_io.get(self.wifi_interface, type('obj', (object,), {'bytes_recv': 0, 'bytes_sent': 0}))
        last_time = time.time()

        while True:
            # 1. SMC Donanım Verileri (Sıcaklık ve Fan)
            pm_out = ""
            if self.sudo_pwd: # Eğer kullanıcı şifre girdiyse
                # Sudo komutuna şifreyi dışarıdan (echo ile) borulayarak (pipe) sessizce gönderiyoruz (-S parametresi ile)
                pm_cmd = f"echo '{self.sudo_pwd}' | sudo -S powermetrics -n 1 --samplers smc"
                pm_out = self.run_cmd(pm_cmd)

            # Çıkan devasa metin içinden Regex ile sadece bize lazım olan sayıları yakalıyoruz
            c_match = re.search(r"CPU die temperature:\s+([\d.]+)", pm_out)
            g_match = re.search(r"GPU die temperature:\s+([\d.]+)", pm_out)
            f_match = re.search(r"Fan:\s+(\d+)", pm_out)
            p_match = re.search(r"CPU Plimit:\s+([\d.]+)", pm_out)

            # Bulunan değerleri dictionary (sözlük) içine atıyoruz
            if c_match: self.current_data["c_temp"] = float(c_match.group(1))
            if g_match: self.current_data["g_temp"] = float(g_match.group(1))
            if f_match: 
                self.current_data["fan_rpm"] = int(f_match.group(1))
                self.current_data["fan_str"] = f"{f_match.group(1)} RPM"
            if p_match: self.current_data["plimit"] = float(p_match.group(1))

            # Şifre yanlışsa veya boşsa değerleri sıfırlayarak uyarı verdiriyoruz
            if not self.sudo_pwd or not c_match:
                self.current_data["c_temp"] = 0.0
                self.current_data["g_temp"] = 0.0
                self.current_data["fan_str"] = "Şifre Eksik"

            # 2. Ağ Bağlantı Durumu Kontrolleri (ifconfig kullanarak)
            eth_out = self.run_cmd(f"ifconfig {self.eth_interface}")
            self.current_data["eth"] = "Bağlı ✅" if "status: active" in eth_out else "Kablo Yok ❌"

            wifi_out = self.run_cmd(f"ifconfig {self.wifi_interface}")
            if "status: active" in wifi_out:
                # Wi-Fi ağ ismini (SSID) öğreniyoruz
                ssid_out = self.run_cmd(f"networksetup -getairportnetwork {self.wifi_interface}")
                if "Current Wi-Fi Network" in ssid_out:
                    ssid = ssid_out.split(": ")[1].strip()
                    self.current_data["wifi"] = f"{ssid} 📶"
                else:
                    self.current_data["wifi"] = "Bağlı (Gizli) 📶"
            else:
                self.current_data["wifi"] = "Bağlı Değil ❌"

            # Bluetooth açık mı kontrolü
            bt_out = self.run_cmd("system_profiler SPBluetoothDataType")
            self.current_data["bt"] = "Açık 🔵" if "State: On" in bt_out or "State: Enabled" in bt_out else "Kapalı ⚪"

            # 3. Anlık Ağ Hızları (Download ve Upload Hesaplaması)
            current_net_io = psutil.net_io_counters(pernic=True)
            current_time = time.time()
            time_diff = current_time - last_time # İki okuma arasındaki geçen süreyi buluyoruz
            
            # Mevcut byte miktarlarını çekiyoruz
            cur_eth = current_net_io.get(self.eth_interface, type('obj', (object,), {'bytes_recv': 0, 'bytes_sent': 0}))
            cur_wifi = current_net_io.get(self.wifi_interface, type('obj', (object,), {'bytes_recv': 0, 'bytes_sent': 0}))
            
            # Byte cinsinden olan farkı önce zamana bölüp saniyedeki hızı, sonra 1048576'ya bölerek MB/s cinsine çeviriyoruz
            self.current_data["eth_dl"] = round(((cur_eth.bytes_recv - last_eth.bytes_recv) / time_diff) / 1048576, 2)
            self.current_data["eth_ul"] = round(((cur_eth.bytes_sent - last_eth.bytes_sent) / time_diff) / 1048576, 2)
            self.current_data["wifi_dl"] = round(((cur_wifi.bytes_recv - last_wifi.bytes_recv) / time_diff) / 1048576, 2)
            self.current_data["wifi_ul"] = round(((cur_wifi.bytes_sent - last_wifi.bytes_sent) / time_diff) / 1048576, 2)
            
            # Bir sonraki döngüde karşılaştırma yapabilmek için son durumu kaydediyoruz
            last_eth = cur_eth
            last_wifi = cur_wifi
            last_time = current_time

            # CPU'yu yormamak ve dengeli bir arayüz akışı sağlamak için thread'i 0.5 saniye uyutuyoruz
            time.sleep(0.5)

    def update_gui(self):
        """Arka planda güncellenen current_data sözlüğündeki verileri alıp arayüzdeki label ve grafiklere yazar."""
        d = self.current_data

        # --- SOL PANEL METİN GÜNCELLEMELERİ ---
        # 80 dereceden sıcaksa kırmızı, değilse yeşil renk ile uyarı veriyoruz
        self.lbl_cpu.configure(text=f"{d['c_temp']} °C" if d['c_temp'] > 0 else "Şifre Bekleniyor", text_color="#d62728" if d['c_temp'] > 80 else "#2ca02c")
        self.lbl_gpu.configure(text=f"{d['g_temp']} °C" if d['g_temp'] > 0 else "Şifre Bekleniyor")
        self.lbl_fan.configure(text=d['fan_str'])
        
        self.lbl_lim.configure(text=f"Sınırda! ({d['plimit']})" if d['plimit'] > 0 else "Normal (0.00)", text_color="red" if d['plimit'] > 0 else "#2ca02c")

        self.lbl_eth.configure(text=d['eth'])
        self.lbl_wifi.configure(text=d['wifi'])
        self.lbl_bt.configure(text=d['bt'])

        # --- SAĞ PANEL GRAFİK GÜNCELLEMELERİ ---
        # Draw_gauge metoduna sırasıyla: Eksen numarası, Mevcut Değer, Maksimum Limit, Başlık, Renk kodu, Birim gönderiyoruz.
        self.draw_gauge(self.axes_flat[0], d['c_temp'], 100, "CPU Sıcaklık", "#ff4d4d", "°C")
        self.draw_gauge(self.axes_flat[1], d['g_temp'], 100, "GPU Sıcaklık", "#3399ff", "°C")
        self.draw_gauge(self.axes_flat[2], d['fan_rpm'], 2700, "Sistem Fanı", "#ff9933", "RPM")
        self.draw_gauge(self.axes_flat[3], d['plimit'], 10, "Throttling", "#e60000" if d['plimit'] > 0 else "#2ca02c", "Limit")

        self.draw_gauge(self.axes_flat[4], d['eth_dl'], 125, "ETH Download", "#2ca02c", "MB/s")
        self.draw_gauge(self.axes_flat[5], d['eth_ul'], 125, "ETH Upload", "#9467bd", "MB/s")
        self.draw_gauge(self.axes_flat[6], d['wifi_dl'], 125, "WIFI Download", "#17becf", "MB/s")
        self.draw_gauge(self.axes_flat[7], d['wifi_ul'], 125, "WIFI Upload", "#e377c2", "MB/s")

        # Çizilen yeni grafikleri ekrana renderlıyoruz
        self.canvas.draw()
        
        # after() metodu Tkinter'ın kendi zamanlayıcısıdır. Bu fonksiyonun kendini 500ms (0.5 saniye) sonra tekrar çağırmasını sağlar.
        self.after(500, self.update_gui)


# Ana çalıştırma bloğu: Eğer bu dosya doğrudan çalıştırılmışsa uygulamayı başlatır.
if __name__ == "__main__":
    app = MacStatApp()
    app.mainloop() # Ana pencere döngüsünü (Event Loop) başlatır