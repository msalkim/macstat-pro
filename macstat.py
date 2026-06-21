#!/usr/bin/env python3
import os
import sys
import subprocess
import re
import threading
import time
import psutil
import webbrowser
import tkinter as tk
from tkinter import simpledialog  # Güvenli yerleşik şifre penceresi için ekledik
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

# Arayüz Teması (Aydınlık / Ferah)
ctk.set_appearance_mode("light")  
ctk.set_default_color_theme("blue")

class MacStatApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Pencere Ayarları
        self.title("macStat Pro - System & Network Monitor")
        self.geometry("1150x700") 
        self.resizable(False, False)

        # Anlık Veri Taşıyıcısı
        self.current_data = {
            "c_temp": 0.0, "g_temp": 0.0, "fan_rpm": 0, "fan_str": "N/A", "plimit": 0.0,
            "eth": "Kontrol Ediliyor...", "wifi": "Kontrol Ediliyor...", "bt": "Kontrol Ediliyor...",
            "eth_dl": 0.0, "eth_ul": 0.0,
            "wifi_dl": 0.0, "wifi_ul": 0.0
        }

        # Port isimlerini başlatırken bir kere bul
        self.find_network_ports()

        # Arayüzü İnşa Et
        self.setup_ui()

        # Pencere ekrana çizildikten hemen sonra şifreyi iste (Kilitlenmeyi önler)
        self.update_idletasks()
        self.sudo_pwd = self.ask_mac_password()
        
        # Veri çekme döngüsü (Arka planda sessizce çalışır)
        self.update_thread = threading.Thread(target=self.fetch_data_loop, daemon=True)
        self.update_thread.start()
        
        # Arayüz güncelleme döngüsü
        self.update_gui()

    def ask_mac_password(self):
        """Uygulamanın tam ortasında macOS güvenliğine takılmayan yerleşik şifre penceresi açar"""
        # show='*' yazılan şifrenin ekranda gizlenmesini sağlar.
        pwd = simpledialog.askstring(
            "macStat Pro - Yetkilendirme", 
            "SMC sensör verilerini (Sıcaklık/Fan) okuyabilmek için sistem (sudo) şifrenizi girin:", 
            show='*', 
            parent=self
        )
        return pwd if pwd else ""

    def run_cmd(self, cmd):
        """Standart komut çalıştırıcı"""
        try:
            return subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode('utf-8')
        except:
            return ""

    def find_network_ports(self):
        hw_ports = self.run_cmd("networksetup -listallhardwareports")
        wifi_port = re.search(r"Hardware Port: Wi-Fi\nDevice: (\w+)", hw_ports)
        self.wifi_interface = wifi_port.group(1) if wifi_port else "en1"
        
        eth_port = re.search(r"Hardware Port: Ethernet\nDevice: (\w+)", hw_ports)
        self.eth_interface = eth_port.group(1) if eth_port else "en0"

    def setup_ui(self):
        # --- EN ALT İMZA (TIKLANABİLİR LİNK) ---
        self.footer = ctk.CTkLabel(
            self, 
            text="Hazırlayan: Mehmet SALKIM", 
            font=ctk.CTkFont(size=13, weight="bold", underline=True), 
            text_color="#1f538d", 
            cursor="hand2"
        )
        self.footer.pack(side="bottom", pady=10)
        self.footer.bind("<Button-1>", lambda e: webbrowser.open("https://www.mehmetsalkim.com.tr"))

        # --- SOL PANEL: METİNSEL VERİLER ---
        self.left_frame = ctk.CTkFrame(self, width=330, corner_radius=15)
        self.left_frame.pack(side="left", fill="both", expand=False, padx=20, pady=(20, 5))

        self.title_label = ctk.CTkLabel(self.left_frame, text="⚡ macStat OsX", font=ctk.CTkFont(size=22, weight="bold"))
        self.title_label.pack(pady=(20, 10), padx=20, anchor="w")

        self.sep = ctk.CTkLabel(self.left_frame, text="────────────────────────", text_color="gray")
        self.sep.pack(padx=20, anchor="w")

        self.lbl_cpu = self.create_stat_label(self.left_frame, "CPU Sıcaklığı:", "Yükleniyor...")
        self.lbl_gpu = self.create_stat_label(self.left_frame, "GPU Sıcaklığı:", "Yükleniyor...")
        self.lbl_fan = self.create_stat_label(self.left_frame, "Sistem Fan Hızı:", "Yükleniyor...")
        self.lbl_lim = self.create_stat_label(self.left_frame, "CPU Throttling:", "Yükleniyor...")

        self.net_title = ctk.CTkLabel(self.left_frame, text="🌐 BAĞLANTI DURUMU", font=ctk.CTkFont(size=14, weight="bold"), text_color="#1f538d")
        self.net_title.pack(pady=(30, 5), padx=20, anchor="w")

        self.lbl_eth = self.create_stat_label(self.left_frame, "Ethernet:", "Yükleniyor...")
        self.lbl_wifi = self.create_stat_label(self.left_frame, "Wi-Fi:", "Yükleniyor...")
        self.lbl_bt = self.create_stat_label(self.left_frame, "Bluetooth:", "Yükleniyor...")

        # --- SAĞ PANEL: PROFESYONEL PASTA (GAUGE) GRAFİKLER ---
        self.right_frame = ctk.CTkFrame(self, corner_radius=15, fg_color="transparent")
        self.right_frame.pack(side="right", fill="both", expand=True, padx=(0, 20), pady=(20, 5))

        # 2 Satır, 4 Sütun (Toplam 8 Gösterge)
        self.fig, self.axs = plt.subplots(2, 4, figsize=(9, 4.5), facecolor='#ebebeb')
        self.fig.tight_layout(pad=2.0)
        self.axes_flat = self.axs.flatten()
        
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def create_stat_label(self, parent, text, placeholder):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", padx=20, pady=6)
        
        lbl_title = ctk.CTkLabel(frame, text=text, font=ctk.CTkFont(size=13))
        lbl_title.pack(side="left")
        
        lbl_val = ctk.CTkLabel(frame, text=placeholder, font=ctk.CTkFont(size=13, weight="bold"), text_color="#1f77b4")
        lbl_val.pack(side="right")
        return lbl_val

    def draw_gauge(self, ax, value, max_value, title, color, unit=""):
        ax.clear()
        
        val = min(float(value), float(max_value))
        val = max(0.0, val)
        rem = max_value - val

        ax.pie([val, rem], colors=[color, '#d9d9d9'], startangle=90, counterclock=False, 
               wedgeprops=dict(width=0.25, edgecolor='white'))
        
        ax.set_title(title, fontsize=6, fontweight='bold', color='#333333', pad=-5)
        
        if isinstance(value, float):
            display_val = f"{value:.1f}"
        else:
            display_val = str(value)
            
        ax.text(0, 0, f"{display_val}\n{unit}", ha='center', va='center', fontsize=6, fontweight='bold', color=color)

    def fetch_data_loop(self):
        last_net_io = psutil.net_io_counters(pernic=True)
        last_eth = last_net_io.get(self.eth_interface, type('obj', (object,), {'bytes_recv': 0, 'bytes_sent': 0}))
        last_wifi = last_net_io.get(self.wifi_interface, type('obj', (object,), {'bytes_recv': 0, 'bytes_sent': 0}))
        last_time = time.time()

        while True:
            # 1. SMC Verileri (Şifre varsa arka planda sessizce beslenir)
            pm_out = ""
            if self.sudo_pwd:
                pm_cmd = f"echo '{self.sudo_pwd}' | sudo -S powermetrics -n 1 --samplers smc"
                pm_out = self.run_cmd(pm_cmd)

            c_match = re.search(r"CPU die temperature:\s+([\d.]+)", pm_out)
            g_match = re.search(r"GPU die temperature:\s+([\d.]+)", pm_out)
            f_match = re.search(r"Fan:\s+(\d+)", pm_out)
            p_match = re.search(r"CPU Plimit:\s+([\d.]+)", pm_out)

            if c_match: self.current_data["c_temp"] = float(c_match.group(1))
            if g_match: self.current_data["g_temp"] = float(g_match.group(1))
            if f_match: 
                self.current_data["fan_rpm"] = int(f_match.group(1))
                self.current_data["fan_str"] = f"{f_match.group(1)} RPM"
            if p_match: self.current_data["plimit"] = float(p_match.group(1))

            # Şifre girilmezse veya yanlışsa grafiklerin sıfırlanması
            if not self.sudo_pwd or not c_match:
                self.current_data["c_temp"] = 0.0
                self.current_data["g_temp"] = 0.0
                self.current_data["fan_str"] = "Şifre Eksik"

            # 2. Bağlantı Durumları
            eth_out = self.run_cmd(f"ifconfig {self.eth_interface}")
            self.current_data["eth"] = "Bağlı ✅" if "status: active" in eth_out else "Kablo Yok ❌"

            wifi_out = self.run_cmd(f"ifconfig {self.wifi_interface}")
            if "status: active" in wifi_out:
                ssid_out = self.run_cmd(f"networksetup -getairportnetwork {self.wifi_interface}")
                if "Current Wi-Fi Network" in ssid_out:
                    ssid = ssid_out.split(": ")[1].strip()
                    self.current_data["wifi"] = f"{ssid} 📶"
                else:
                    self.current_data["wifi"] = "Bağlı (Gizli) 📶"
            else:
                self.current_data["wifi"] = "Bağlı Değil ❌"

            bt_out = self.run_cmd("system_profiler SPBluetoothDataType")
            self.current_data["bt"] = "Açık 🔵" if "State: On" in bt_out or "State: Enabled" in bt_out else "Kapalı ⚪"

            # 3. Ağ Hızları
            current_net_io = psutil.net_io_counters(pernic=True)
            current_time = time.time()
            time_diff = current_time - last_time
            
            cur_eth = current_net_io.get(self.eth_interface, type('obj', (object,), {'bytes_recv': 0, 'bytes_sent': 0}))
            cur_wifi = current_net_io.get(self.wifi_interface, type('obj', (object,), {'bytes_recv': 0, 'bytes_sent': 0}))
            
            self.current_data["eth_dl"] = round(((cur_eth.bytes_recv - last_eth.bytes_recv) / time_diff) / 1048576, 2)
            self.current_data["eth_ul"] = round(((cur_eth.bytes_sent - last_eth.bytes_sent) / time_diff) / 1048576, 2)
            self.current_data["wifi_dl"] = round(((cur_wifi.bytes_recv - last_wifi.bytes_recv) / time_diff) / 1048576, 2)
            self.current_data["wifi_ul"] = round(((cur_wifi.bytes_sent - last_wifi.bytes_sent) / time_diff) / 1048576, 2)
            
            last_eth = cur_eth
            last_wifi = cur_wifi
            last_time = current_time

            time.sleep(0.5)

    def update_gui(self):
        d = self.current_data

        # Sol Metinleri Güncelle
        self.lbl_cpu.configure(text=f"{d['c_temp']} °C" if d['c_temp'] > 0 else "Şifre Bekleniyor", text_color="#d62728" if d['c_temp'] > 80 else "#2ca02c")
        self.lbl_gpu.configure(text=f"{d['g_temp']} °C" if d['g_temp'] > 0 else "Şifre Bekleniyor")
        self.lbl_fan.configure(text=d['fan_str'])
        
        self.lbl_lim.configure(text=f"Sınırda! ({d['plimit']})" if d['plimit'] > 0 else "Normal (0.00)", text_color="red" if d['plimit'] > 0 else "#2ca02c")

        self.lbl_eth.configure(text=d['eth'])
        self.lbl_wifi.configure(text=d['wifi'])
        self.lbl_bt.configure(text=d['bt'])

        # --- SAĞ TARAF GRAFİKLER ---
        self.draw_gauge(self.axes_flat[0], d['c_temp'], 100, "CPU Sıcaklık", "#ff4d4d", "°C")
        self.draw_gauge(self.axes_flat[1], d['g_temp'], 100, "GPU Sıcaklık", "#3399ff", "°C")
        self.draw_gauge(self.axes_flat[2], d['fan_rpm'], 2700, "Sistem Fanı", "#ff9933", "RPM")
        self.draw_gauge(self.axes_flat[3], d['plimit'], 10, "Throttling", "#e60000" if d['plimit'] > 0 else "#2ca02c", "Limit")

        self.draw_gauge(self.axes_flat[4], d['eth_dl'], 125, "ETH Download", "#2ca02c", "MB/s")
        self.draw_gauge(self.axes_flat[5], d['eth_ul'], 125, "ETH Upload", "#9467bd", "MB/s")
        self.draw_gauge(self.axes_flat[6], d['wifi_dl'], 125, "WIFI Download", "#17becf", "MB/s")
        self.draw_gauge(self.axes_flat[7], d['wifi_ul'], 125, "WIFI Upload", "#e377c2", "MB/s")

        self.canvas.draw()
        self.after(500, self.update_gui)

if __name__ == "__main__":
    app = MacStatApp()
    app.mainloop()