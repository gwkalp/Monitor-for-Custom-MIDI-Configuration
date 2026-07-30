import customtkinter as ctk
import mido
import threading
import time
import queue

# --- ARAYÜZ AYARLARI ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class StageMonitor(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Dorian Stage Monitor")
        
        # --- EKRANI TAM ORTAYA SABİTLEME MANTIĞI ---
        pencere_genislik = 1800
        pencere_yukseklik = 900
        
        ekran_genislik = self.winfo_screenwidth()
        ekran_yukseklik = self.winfo_screenheight()
        
        x_koordinati = int((ekran_genislik / 2) - (pencere_genislik / 2)) 
        y_koordinati = int((ekran_yukseklik / 2) - (pencere_yukseklik / 2)) - 30
        
        self.geometry(f"{pencere_genislik}x{pencere_yukseklik}+{x_koordinati}+{y_koordinati}")
        self.resizable(False, False) 
        
        # --- MIDI MESAJ KUYRUĞU ---
        self.midi_kuyrugu = queue.Queue()
        
        # --- MIDI PORT SEÇİCİ ---
        self.port_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.port_frame.pack(pady=10)
        
        self.port_label = ctk.CTkLabel(self.port_frame, text="MIDI Port:", font=("Arial", 14))
        self.port_label.pack(side="left", padx=10)
        
        self.available_ports = mido.get_input_names()
        port_list = self.available_ports if self.available_ports else ["Cihaz Bulunamadı"]
        
        self.port_selector = ctk.CTkComboBox(self.port_frame, values=port_list, width=250, command=self.baglan)
        self.port_selector.pack(side="left")
        
        # --- DEVASA AMFİ EKRANI ---
        self.amp_label = ctk.CTkLabel(self, text="BEKLENIYOR...", font=("Impact",220), text_color="#555555")
        self.amp_label.pack(expand=True, pady=20)

        # --- EFEKT DURUMLARI (3 SÜTUNLU YAPI) ---
        self.fx_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.fx_frame.pack(pady=10, fill="x", padx=100)

        # 1. Sütun: DRIVE
        self.drive_label = ctk.CTkLabel(self.fx_frame, text="DRIVE: \n KAPALI", font=("Arial", 50, "bold"), text_color="gray")
        self.drive_label.pack(side="left", expand=True)

        # 2. Sütun: CHORUS / WAH
        self.mod_label = ctk.CTkLabel(self.fx_frame, text="CHORUS: \n KAPALI", font=("Arial", 50, "bold"), text_color="gray")
        self.mod_label.pack(side="left", expand=True)

        # 3. Sütun: DELAY
        self.delay_label = ctk.CTkLabel(self.fx_frame, text="DELAY: \n KAPALI", font=("Arial", 50, "bold"), text_color="gray")
        self.delay_label.pack(side="left", expand=True)

        # --- CANLI WAH BARI ---
        self.wah_label = ctk.CTkLabel(self, text="WAH KONTROL", font=("Arial", 16))
        self.wah_label.pack()
        
        self.wah_bar = ctk.CTkProgressBar(self, width=800, height=30, fg_color="#333333", progress_color="#ff9900")
        self.wah_bar.set(0)
        self.wah_bar.pack(pady=20)

        self.inport = None
        self.is_listening = False
        
        self.after(16, self.arayuzu_guncelle)
        
        if self.available_ports:
            self.port_selector.set(self.available_ports[0])
            self.baglan(self.available_ports[0])

    def baglan(self, port_name):
        if self.inport:
            self.inport.close()
            
        try:
            self.inport = mido.open_input(port_name)
            self.amp_label.configure(text="HAZIR", text_color="#00ffcc")
            
            if not self.is_listening:
                self.is_listening = True
                threading.Thread(target=self.midi_dinle, daemon=True).start()
                
        except Exception as e:
            self.amp_label.configure(text="HATA", text_color="red")
            print(f"Bağlantı hatası: {e}")

    def midi_dinle(self):
        while self.is_listening and self.inport:
            try:
                for msg in self.inport.iter_pending():
                    self.midi_kuyrugu.put(msg)
                time.sleep(0.002) 
            except Exception:
                pass

    def arayuzu_guncelle(self):
        islenen_mesaj = 0
        while not self.midi_kuyrugu.empty() and islenen_mesaj < 20:
            msg = self.midi_kuyrugu.get_nowait()
            self.mesaji_isle(msg)
            islenen_mesaj += 1
            
        self.after(16, self.arayuzu_guncelle)

    def mesaji_isle(self, msg):
        # ---------------- PROGRAM CHANGE (AMFİLER) ----------------
        if msg.type == 'program_change':
            amfiler = {0: "CLEAN+", 1: "EDGE OF\nBREAKUP", 2: "5150", 3: "SOLDANO"}
            renkler = {0: "#00bfff", 1: "#ff3333", 2: "#ffcc00", 3: "#cc33ff"} 
            
            if msg.program in amfiler:
                self.amp_label.configure(text=amfiler[msg.program], text_color=renkler[msg.program])
                
                # Tüm efektleri varsayılan KAPALI konumuna çek
                self.drive_label.configure(text="DRIVE: \nKAPALI", text_color="gray")
                self.delay_label.configure(text="DELAY: \nKAPALI", text_color="gray")
                self.wah_bar.set(0) 

                if msg.program == 0:
                    self.mod_label.configure(text="CHORUS: \nKAPALI", text_color="gray")
                else:
                    self.mod_label.configure(text="WAH: \nKAPALI", text_color="gray")

        # ---------------- CONTROL CHANGE (EFEKTLER) ----------------
        elif msg.type == 'control_change':
            
            # 1. DRIVE KONTROLÜ (CC: 21, 23, 25, 27) - MANTIĞI TERS ÇEVRİLDİ
            if msg.control in [21, 23, 25, 27]:
                if msg.value == 0:
                    self.drive_label.configure(text="DRIVE: \nAÇIK", text_color="#ff5555") 
                else:
                    self.drive_label.configure(text="DRIVE: \nKAPALI", text_color="gray")
            
            # 2. CHORUS & WAH TOGGLE KONTROLÜ (CC: 20, 22, 24, 26)
            elif msg.control in [20, 22, 24, 26]:
                if msg.control == 20:
                    # CHORUS: MANTIĞI TERS ÇEVRİLDİ
                    if msg.value == 0:
                        self.mod_label.configure(text="CHORUS: \nKAPALI", text_color="gray")
                    else:
                        
                        self.mod_label.configure(text="CHORUS: \nAÇIK", text_color="#00bfff")
                else:
                    # WAH: NORMAL MANTIKTA BIRAKILDI
                    if msg.value > 0:
                        self.mod_label.configure(text="WAH: \nAÇIK", text_color="#ff9900")
                    else:
                        self.mod_label.configure(text="WAH: \nKAPALI", text_color="gray")
            
            # 3. DELAY KONTROLÜ (Boost Tuşları CC: 40, 41, 42, 43, 50) - MANTIĞI TERS ÇEVRİLDİ
            elif msg.control in [40, 41, 42, 43, 50]:
                if msg.value == 0:
                    self.delay_label.configure(text="DELAY: \nAÇIK", text_color="#00ffcc") 
                else:
                    self.delay_label.configure(text="DELAY: \nKAPALI", text_color="gray")
            
            # 4. CANLI WAH BARI (Dokunulmadı)
            elif msg.control == 51:
                oran = (msg.value - 40) / (127 - 40)
                oran = max(0.0, min(1.0, oran))
                self.wah_bar.set(oran)

if __name__ == "__main__":
    app = StageMonitor()
    app.mainloop()