import os
import sys

# Pygame başlangıç mesajını gizle (En üstte olmalı)
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"

# --- ALT İŞLEM (SUBPROCESS) MANTIĞI (.exe İÇİN UYUMLU) ---
def play_helper_logic():
    import pygame
    import threading
    import time
    
    if len(sys.argv) < 5:
        sys.exit(0)
    
    file_path = sys.argv[2]
    volume = float(sys.argv[3])
    device_name = sys.argv[4]
    
    pygame.mixer.pre_init(44100, -16, 2, 512)
    
    if device_name == "Varsayılan Cihaz" or device_name == "Yok":
        pygame.mixer.init()
    else:
        try:
            pygame.mixer.init(devicename=device_name)
        except:
            pygame.mixer.init()
            
    try:
        sound = pygame.mixer.Sound(file_path)
        channel = sound.play()
        channel.set_volume(volume)
        
        # Anlık komutları (ses, duraklatma vb.) okuyan dinleyici iş parçacığı
        def listen_stdin():
            for line in sys.stdin:
                cmd = line.strip()
                if cmd == "PAUSE":
                    pygame.mixer.pause()
                elif cmd == "RESUME":
                    pygame.mixer.unpause()
                elif cmd == "STOP":
                    pygame.mixer.stop()
                    sys.exit(0)
                elif cmd.startswith("VOL:"):
                    try:
                        v = float(cmd.split(":")[1])
                        channel.set_volume(v)
                    except: pass

        t = threading.Thread(target=listen_stdin, daemon=True)
        t.start()
        
        while channel.get_busy() or pygame.mixer.get_init():
            time.sleep(0.1)
            
    except Exception as e:
        with open("error_log.txt", "a", encoding="utf-8") as f:
            f.write(f"Hata ({device_name}): {e}\n")
            
    sys.exit(0)

if len(sys.argv) > 1 and sys.argv[1] == "--play":
    play_helper_logic()

# --- ANA UYGULAMA MANTIĞI ---
import json
import threading
import subprocess
import webbrowser
import tkinter as tk
from tkinter import filedialog
import customtkinter as ctk
import pygame._sdl2.audio as sdl2_audio
import pygame
import keyboard

SETTINGS_FILE = "kwanxsound_settings.json"
pygame.init()

class SoundpadApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Kwanx Soundpad Pro")
        self.geometry("900x750")
        self.minsize(800, 600)
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.sounds = {}  
        self.waiting_for_key = None
        self.stop_hotkey = None
        self.stop_hotkey_cb = None
        
        self.prev_hotkey = None
        self.prev_hotkey_cb = None
        self.next_hotkey = None
        self.next_hotkey_cb = None
        
        self.active_processes = []
        self.current_playing_name = None 
        self.is_paused = False
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        self.setup_ui()
        self.load_settings()
        
        # Uygulama açıldıktan kısa süre sonra sanal kabloyu kontrol et
        self.after(1000, self.check_virtual_cable)
        
    def setup_ui(self):
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(pady=10, fill="x")
        
        self.header_label = ctk.CTkLabel(header_frame, text="Kwanx Soundpad Pro", font=ctk.CTkFont(size=28, weight="bold"))
        self.header_label.pack(side="top")
        
        btn_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        btn_frame.pack(side="top", pady=5)
        
        self.help_btn = ctk.CTkButton(btn_frame, text="❓ Nasıl Kullanılır", width=180, fg_color="#17a2b8", hover_color="#138496", command=self.show_help)
        self.help_btn.pack(side="left", padx=5)
        
        self.uninstall_btn = ctk.CTkButton(btn_frame, text="🗑️ Tamamen Kaldır", width=180, fg_color="#dc3545", hover_color="#c82333", command=self.show_uninstall_guide)
        self.uninstall_btn.pack(side="left", padx=5)

        self.device_frame = ctk.CTkFrame(self)
        self.device_frame.pack(pady=10, padx=20, fill="x")
        
        ctk.CTkLabel(self.device_frame, text="Discord Cihazı\n(CABLE Input seçin)", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, padx=10, pady=5)
        ctk.CTkLabel(self.device_frame, text="Senin Duyacağın Cihaz\n(Kendi Kulaklığınızı seçin)", font=ctk.CTkFont(weight="bold")).grid(row=0, column=1, padx=10, pady=5)
        
        devices = self.get_audio_devices()
        
        self.device1_var = ctk.StringVar(value=devices[0] if devices else "Varsayılan Cihaz")
        self.device1_dropdown = ctk.CTkOptionMenu(self.device_frame, values=devices, variable=self.device1_var, command=self.save_settings, width=350)
        self.device1_dropdown.grid(row=1, column=0, padx=10, pady=10)
        
        self.device2_var = ctk.StringVar(value=devices[0] if devices else "Varsayılan Cihaz")
        self.device2_dropdown = ctk.CTkOptionMenu(self.device_frame, values=devices, variable=self.device2_var, command=self.save_settings, width=350)
        self.device2_dropdown.grid(row=1, column=1, padx=10, pady=10)

        self.device_frame.grid_columnconfigure(0, weight=1)
        self.device_frame.grid_columnconfigure(1, weight=1)

        self.buttons_frame = ctk.CTkScrollableFrame(self, width=800, height=350)
        self.buttons_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        self.controls_frame = ctk.CTkFrame(self)
        self.controls_frame.pack(pady=20, padx=20, fill="x")
        
        self.add_btn = ctk.CTkButton(self.controls_frame, text="+ Yeni Ses Ekle", command=self.add_sound, fg_color="#28a745", hover_color="#218838", font=ctk.CTkFont(weight="bold"))
        self.add_btn.pack(side="left", padx=10, pady=10)

        self.prev_btn = ctk.CTkButton(self.controls_frame, text="⏪ Önceki", width=70, command=self.play_prev, fg_color="#17a2b8", hover_color="#138496", font=ctk.CTkFont(weight="bold"))
        self.prev_btn.pack(side="left", padx=(5, 0), pady=10)
        self.prev_hotkey_btn = ctk.CTkButton(self.controls_frame, text="⌨", width=30, command=lambda: self.listen_for_key("PREV_SONG"), fg_color="#6c757d", hover_color="#5a6268")
        self.prev_hotkey_btn.pack(side="left", padx=(2, 5), pady=10)

        self.next_btn = ctk.CTkButton(self.controls_frame, text="Sonraki ⏩", width=70, command=self.play_next, fg_color="#17a2b8", hover_color="#138496", font=ctk.CTkFont(weight="bold"))
        self.next_btn.pack(side="left", padx=(5, 0), pady=10)
        self.next_hotkey_btn = ctk.CTkButton(self.controls_frame, text="⌨", width=30, command=lambda: self.listen_for_key("NEXT_SONG"), fg_color="#6c757d", hover_color="#5a6268")
        self.next_hotkey_btn.pack(side="left", padx=(2, 5), pady=10)
        
        self.stop_btn = ctk.CTkButton(self.controls_frame, text="Tümünü Durdur (■)", command=self.stop_all, fg_color="#dc3545", hover_color="#c82333", font=ctk.CTkFont(weight="bold"))
        self.stop_btn.pack(side="left", padx=10, pady=10)

        self.stop_hotkey_btn = ctk.CTkButton(self.controls_frame, text="Durdurma Tuşu Ata", command=lambda: self.listen_for_key("STOP_ALL"), fg_color="#ffc107", text_color="black", hover_color="#e0a800", font=ctk.CTkFont(weight="bold"))
        self.stop_hotkey_btn.pack(side="left", padx=10, pady=10)

        self.volume_slider = ctk.CTkSlider(self.controls_frame, from_=0, to=1, command=self.change_volume)
        self.volume_slider.set(0.5)
        self.volume_slider.pack(side="right", padx=20, pady=10)
        self.vol_label = ctk.CTkLabel(self.controls_frame, text="Ses: %50", font=ctk.CTkFont(weight="bold"))
        self.vol_label.pack(side="right", pady=10)

    def get_audio_devices(self):
        try:
            is_capture = False
            devices = sdl2_audio.get_audio_device_names(is_capture)
            device_list = ["Yok", "Varsayılan Cihaz"]
            if devices:
                device_list.extend(devices)
            return device_list
        except Exception as e:
            return ["Yok", "Varsayılan Cihaz"]

    def check_virtual_cable(self):
        # VB-Cable kurulu mu kontrol et
        devices = self.get_audio_devices()
        has_cable = any("CABLE" in d.upper() or "VIRTUAL" in d.upper() for d in devices)
        
        if not has_cable:
            dialog = ctk.CTkToplevel(self)
            dialog.title("Uyarı: Sanal Ses Kablosu Eksik")
            dialog.geometry("450x200")
            dialog.resizable(False, False)
            dialog.attributes("-topmost", True)
            
            lbl = ctk.CTkLabel(dialog, text="Sesleri Discord'a aktarabilmeniz için\n'VB-Audio Virtual Cable' sürücüsü bilgisayarınızda kurulu değil.\n\nKurulum sayfasına gitmek ister misiniz?", font=ctk.CTkFont(weight="bold"))
            lbl.pack(pady=20)
            
            def open_site():
                webbrowser.open("https://vb-audio.com/Cable/")
                dialog.destroy()
                
            btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
            btn_frame.pack()
            
            btn1 = ctk.CTkButton(btn_frame, text="Evet, İndirme Sayfasını Aç", command=open_site, fg_color="#28a745", hover_color="#218838")
            btn1.pack(side="left", padx=10)
            
            btn2 = ctk.CTkButton(btn_frame, text="Daha Sonra", command=dialog.destroy, fg_color="#6c757d", hover_color="#5a6268")
            btn2.pack(side="left", padx=10)

    def show_help(self):
        help_win = ctk.CTkToplevel(self)
        help_win.title("Kwanx Soundpad Pro - Yardım")
        help_win.geometry("600x500")
        help_win.attributes("-topmost", True)
        
        txt = ctk.CTkTextbox(help_win, wrap="word", font=ctk.CTkFont(size=14))
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        
        help_text = """🎵 KWANX SOUNDPAD PRO KULLANIM REHBERİ 🎵

1. İLK KURULUM (DİSCORD İÇİN ZORUNLU)
• Uygulamanın sesleri Discord'a aktarabilmesi için bilgisayarınızda ücretsiz "VB-Audio Virtual Cable" sürücüsü kurulu olmalıdır.
• Uygulamadaki 'Discord Cihazı' kutusundan 'CABLE Input' seçeneğini seçin.
• Discord'u açın: Ayarlar > Ses ve Görüntü > Giriş Aygıtı (Mikrofon) kısmını 'CABLE Output' yapın.
• Kendi kulaklığınızı ise 'Senin Duyacağın Cihaz' kutusundan seçin. Böylece hem sen hem karşı taraf sesi duyar!

2. SES EKLEME VE ÇALMA
• '+ Yeni Ses Ekle' butonuna basarak bilgisayarınızdaki şarkıları ekleyin.
• Çal butonuna veya atadığınız kısayol tuşuna basarak sesi başlatın.
• Çalan sese tekrar tıklayarak duraklatabilir, tekrar tıklayarak devam ettirebilirsiniz.

3. KISAYOL TUŞLARI (HOTKEYS)
• Seslerin yanındaki 'Tuş Ata' butonlarına tıklayarak o sese özel tuş atayabilirsiniz (Örn: Numpad tuşları).
• Uygulamanın altındaki ⏪ Önceki ve Sonraki ⏩ butonlarının yanındaki klavye (⌨) ikonlarına tıklayarak şarkı atlama tuşları belirleyebilirsiniz. Bu tuşlar siz oyun oynarken de çalışır.
• 'Durdurma Tuşu Ata' butonu acil durumlar içindir. Basıldığında çalan tüm sesleri anında susturur.

4. İPUÇLARI
• Ses Dosyaları: Şarkıların bilgisayarınızdaki yerini değiştirirseniz uygulama bulamayabilir, böyle bir durumda uygulamadan silip tekrar ekleyin.
• Anlık Ses: Alttaki ses çubuğu müziğin sesini çalarken anlık olarak kısmanızı sağlar.
"""
        txt.insert("0.0", help_text)
        txt.configure(state="disabled")

    def show_uninstall_guide(self):
        un_win = ctk.CTkToplevel(self)
        un_win.title("Nasıl Tamamen Kaldırılır?")
        un_win.geometry("600x450")
        un_win.attributes("-topmost", True)
        
        txt = ctk.CTkTextbox(un_win, wrap="word", font=ctk.CTkFont(size=14))
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        
        un_text = """🗑️ KWANX SOUNDPAD - TAMAMEN KALDIRMA REHBERİ 🗑️

Eğer programı bilgisayarınızdan tamamen silmek istiyorsanız aşağıdaki 2 adımı uygulayın:

ADIM 1: UYGULAMAYI SİLMEK
Bu program bilgisayarınıza kayıt defteri vb. çöpler bırakmaz. Şu an bulunduğunuz klasörü (ve KwanxSoundpad.exe'yi) seçip doğrudan "Sil" demeniz yeterlidir. Başka hiçbir şey yapmanıza gerek kalmaz.

ADIM 2: SANAL KABLOYU (VB-CABLE) KALDIRMAK
Discord'a ses iletmek için kurduğunuz sanal ses sürücüsünü 2 farklı yöntemle silebilirsiniz:

Yöntem 1 (Kurulum Dosyasıyla - Önerilen):
Kurarken kullandığınız "VBCABLE_Setup_x64.exe" dosyasına tekrar tıklayın. Bu kez karşınıza kurulum (Install) yerine "Remove Driver" (Sürücüyü Kaldır) seçeneği çıkacaktır. Basıp anında silebilirsiniz.

Yöntem 2 (Aygıt Yöneticisinden):
1. Windows Başlat menüsüne (sol alt) SAĞ tıklayın ve "Aygıt Yöneticisi"ni (Device Manager) açın.
2. "Ses, video ve oyun denetleyicileri" bölümünü bulun ve genişletin.
3. Listeden "VB-Audio Virtual Cable"ı bulun, SAĞ tıklayın ve "Cihazı Kaldır" seçeneğini seçin.
4. Ekrana çıkan uyarıda "Bu cihazın sürücü yazılımını sil" kutucuğunu da İŞARETLEYİP onaylayın.

NOT: Discord > Ayarlar > Ses ve Görüntü > Giriş Aygıtı (Mikrofon) kısmını tekrar kendi kulaklığınız/mikrofonunuz olarak seçmeyi unutmayın!
"""
        txt.insert("0.0", un_text)
        txt.configure(state="disabled")

    def add_sound(self):
        file_paths = filedialog.askopenfilenames(title="Ses Dosyası Seç", filetypes=[("Audio Files", "*.mp3 *.wav *.ogg")])
        for file_path in file_paths:
            if file_path:
                name = os.path.basename(file_path)
                if name not in self.sounds:
                    self.sounds[name] = {"path": file_path, "hotkey": None, "hotkey_cb": None}
                    self.create_sound_row(name)
        self.save_settings()
            
    def create_sound_row(self, name):
        row_frame = ctk.CTkFrame(self.buttons_frame, fg_color="transparent")
        row_frame.pack(fill="x", pady=5, padx=5)
        
        name_label = ctk.CTkLabel(row_frame, text=name, anchor="w", font=ctk.CTkFont(size=14))
        name_label.pack(side="left", padx=10, pady=10)
        
        delete_btn = ctk.CTkButton(row_frame, text="Sil", width=50, fg_color="transparent", border_width=1, text_color="#dc3545", border_color="#dc3545", hover_color="#33181a", command=lambda r=row_frame, n=name: self.delete_sound(r, n))
        delete_btn.pack(side="right", padx=5)

        play_btn = ctk.CTkButton(row_frame, text="▶ Çal", width=90, fg_color="#007bff", hover_color="#0056b3", font=ctk.CTkFont(weight="bold"), command=lambda n=name: self.play_sound(n))
        play_btn.pack(side="right", padx=5)

        hotkey_text = "Tuş Ata"
        if self.sounds[name].get("hotkey"):
            hotkey_text = f"Tuş: {self.sounds[name]['hotkey'].upper()}"

        hotkey_btn = ctk.CTkButton(row_frame, text=hotkey_text, width=80, fg_color="#6c757d", hover_color="#5a6268", font=ctk.CTkFont(weight="bold"), command=lambda n=name: self.listen_for_key(n))
        hotkey_btn.pack(side="right", padx=5)
        
        self.sounds[name]["hotkey_btn"] = hotkey_btn
        self.sounds[name]["play_btn"] = play_btn
        self.sounds[name]["frame"] = row_frame

    def reset_all_play_buttons(self):
        for name, info in self.sounds.items():
            info["play_btn"].configure(text="▶ Çal", fg_color="#007bff", hover_color="#0056b3")

    def play_prev(self):
        names = list(self.sounds.keys())
        if not names: return
        if self.current_playing_name in names:
            idx = names.index(self.current_playing_name)
            new_idx = (idx - 1) % len(names)
        else:
            new_idx = 0
        self.play_sound(names[new_idx])

    def play_next(self):
        names = list(self.sounds.keys())
        if not names: return
        if self.current_playing_name in names:
            idx = names.index(self.current_playing_name)
            new_idx = (idx + 1) % len(names)
        else:
            new_idx = 0
        self.play_sound(names[new_idx])
        
    def play_sound(self, name):
        if name not in self.sounds:
            return
            
        file_path = self.sounds[name]["path"]
        if not os.path.exists(file_path):
            return

        self.active_processes = [p for p in self.active_processes if p.poll() is None]

        if self.current_playing_name == name and len(self.active_processes) > 0:
            if self.is_paused:
                for p in self.active_processes:
                    try:
                        p.stdin.write(b"RESUME\n")
                        p.stdin.flush()
                    except: pass
                self.is_paused = False
                self.sounds[name]["play_btn"].configure(text="⏸ Duraklat", fg_color="#ffc107", hover_color="#e0a800", text_color="black")
            else:
                for p in self.active_processes:
                    try:
                        p.stdin.write(b"PAUSE\n")
                        p.stdin.flush()
                    except: pass
                self.is_paused = True
                self.sounds[name]["play_btn"].configure(text="▶ Devam Et", fg_color="#28a745", hover_color="#218838", text_color="white")
            return
            
        self.stop_all()
        
        self.current_playing_name = name
        self.is_paused = False
        
        self.sounds[name]["play_btn"].configure(text="⏸ Duraklat", fg_color="#ffc107", hover_color="#e0a800", text_color="black")
        
        vol = str(self.volume_slider.get())
        dev1 = self.device1_var.get()
        dev2 = self.device2_var.get()
        
        CREATE_NO_WINDOW = 0x08000000
        
        if dev1 != "Yok":
            p1 = subprocess.Popen([sys.executable, "--play", file_path, vol, dev1], stdin=subprocess.PIPE, creationflags=CREATE_NO_WINDOW)
            self.active_processes.append(p1)
        
        if dev2 != "Yok":
            p2 = subprocess.Popen([sys.executable, "--play", file_path, vol, dev2], stdin=subprocess.PIPE, creationflags=CREATE_NO_WINDOW)
            self.active_processes.append(p2)
            
    def stop_all(self):
        for p in self.active_processes:
            try:
                p.stdin.write(b"STOP\n")
                p.stdin.flush()
                p.terminate()
            except:
                pass
        self.active_processes = []
        self.current_playing_name = None
        self.is_paused = False
        self.reset_all_play_buttons()
        
    def delete_sound(self, frame, name):
        frame.destroy()
        if name in self.sounds:
            if self.sounds[name].get("hotkey_cb"):
                try: keyboard.remove_hotkey(self.sounds[name]["hotkey_cb"])
                except: pass
            del self.sounds[name]
            
            if self.current_playing_name == name:
                self.stop_all()
                
            self.save_settings()
            
    def listen_for_key(self, name):
        self.waiting_for_key = name
        if name == "STOP_ALL":
            self.stop_hotkey_btn.configure(text="Bekliyor...", fg_color="#17a2b8")
        elif name == "PREV_SONG":
            self.prev_hotkey_btn.configure(text="...", fg_color="#17a2b8")
        elif name == "NEXT_SONG":
            self.next_hotkey_btn.configure(text="...", fg_color="#17a2b8")
        else:
            self.sounds[name]["hotkey_btn"].configure(text="Tuş Bekleniyor...", fg_color="#17a2b8")
            
        threading.Thread(target=self._start_listen, daemon=True).start()

    def _start_listen(self):
        key_event = keyboard.read_event()
        while key_event.event_type != keyboard.KEY_DOWN:
            key_event = keyboard.read_event()
            
        key_name = key_event.name
        self.after(0, lambda: self.on_key_press(key_name))

    def on_key_press(self, key_name):
        name = self.waiting_for_key
        if not name: return

        if key_name in ["backspace", "delete", "esc"]:
            if name == "STOP_ALL":
                if self.stop_hotkey_cb:
                    try: keyboard.remove_hotkey(self.stop_hotkey_cb)
                    except: pass
                self.stop_hotkey = None
                self.stop_hotkey_cb = None
                self.stop_hotkey_btn.configure(text="Durdurma Tuşu Ata", fg_color="#ffc107")
            elif name == "PREV_SONG":
                if self.prev_hotkey_cb:
                    try: keyboard.remove_hotkey(self.prev_hotkey_cb)
                    except: pass
                self.prev_hotkey = None
                self.prev_hotkey_cb = None
                self.prev_hotkey_btn.configure(text="⌨", fg_color="#6c757d")
            elif name == "NEXT_SONG":
                if self.next_hotkey_cb:
                    try: keyboard.remove_hotkey(self.next_hotkey_cb)
                    except: pass
                self.next_hotkey = None
                self.next_hotkey_cb = None
                self.next_hotkey_btn.configure(text="⌨", fg_color="#6c757d")
            elif name in self.sounds:
                if self.sounds[name].get("hotkey_cb"):
                    try: keyboard.remove_hotkey(self.sounds[name]["hotkey_cb"])
                    except: pass
                self.sounds[name]["hotkey"] = None
                self.sounds[name]["hotkey_cb"] = None
                self.sounds[name]["hotkey_btn"].configure(text="Tuş Ata", fg_color="#6c757d")
            self.waiting_for_key = None
            self.save_settings()
            return

        if name == "STOP_ALL":
            if self.stop_hotkey_cb:
                try: keyboard.remove_hotkey(self.stop_hotkey_cb)
                except: pass
            self.stop_hotkey_cb = keyboard.add_hotkey(key_name, self.stop_all)
            self.stop_hotkey = key_name
            self.stop_hotkey_btn.configure(text=f"Durdur: {key_name.upper()}", fg_color="#ffc107")
        elif name == "PREV_SONG":
            if self.prev_hotkey_cb:
                try: keyboard.remove_hotkey(self.prev_hotkey_cb)
                except: pass
            self.prev_hotkey_cb = keyboard.add_hotkey(key_name, self.play_prev)
            self.prev_hotkey = key_name
            self.prev_hotkey_btn.configure(text=f"{key_name.upper()}", fg_color="#6c757d")
        elif name == "NEXT_SONG":
            if self.next_hotkey_cb:
                try: keyboard.remove_hotkey(self.next_hotkey_cb)
                except: pass
            self.next_hotkey_cb = keyboard.add_hotkey(key_name, self.play_next)
            self.next_hotkey = key_name
            self.next_hotkey_btn.configure(text=f"{key_name.upper()}", fg_color="#6c757d")
        elif name in self.sounds:
            if self.sounds[name].get("hotkey_cb"):
                try: keyboard.remove_hotkey(self.sounds[name]["hotkey_cb"])
                except: pass
            
            cb = keyboard.add_hotkey(key_name, lambda n=name: self.play_sound(n))
            self.sounds[name]["hotkey"] = key_name
            self.sounds[name]["hotkey_cb"] = cb
            self.sounds[name]["hotkey_btn"].configure(text=f"Tuş: {key_name.upper()}", fg_color="#6c757d")
            
        self.waiting_for_key = None
        self.save_settings()

    def change_volume(self, value):
        self.vol_label.configure(text=f"Ses: %{int(value*100)}")
        vol_cmd = f"VOL:{value}\n".encode("utf-8")
        for p in self.active_processes:
            try:
                p.stdin.write(vol_cmd)
                p.stdin.flush()
            except:
                pass
        self.save_settings()

    def save_settings(self, *args):
        data = {
            "volume": self.volume_slider.get(),
            "device1": self.device1_var.get(),
            "device2": self.device2_var.get(),
            "stop_hotkey": self.stop_hotkey,
            "prev_hotkey": self.prev_hotkey,
            "next_hotkey": self.next_hotkey,
            "sounds": {}
        }
        for name, info in self.sounds.items():
            data["sounds"][name] = {
                "path": info["path"],
                "hotkey": info.get("hotkey")
            }
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def load_settings(self):
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                vol = data.get("volume", 0.5)
                self.volume_slider.set(vol)
                self.vol_label.configure(text=f"Ses: %{int(vol*100)}")
                
                dev1 = data.get("device1", "Varsayılan Cihaz")
                if dev1 in self.device1_dropdown.cget("values"):
                    self.device1_var.set(dev1)
                    
                dev2 = data.get("device2", "Varsayılan Cihaz")
                if dev2 in self.device2_dropdown.cget("values"):
                    self.device2_var.set(dev2)

                stop_hotkey = data.get("stop_hotkey")
                if stop_hotkey:
                    self.stop_hotkey = stop_hotkey
                    self.stop_hotkey_cb = keyboard.add_hotkey(stop_hotkey, self.stop_all)
                    self.stop_hotkey_btn.configure(text=f"Durdur: {stop_hotkey.upper()}", fg_color="#ffc107")

                prev_hotkey = data.get("prev_hotkey")
                if prev_hotkey:
                    self.prev_hotkey = prev_hotkey
                    self.prev_hotkey_cb = keyboard.add_hotkey(prev_hotkey, self.play_prev)
                    self.prev_hotkey_btn.configure(text=f"{prev_hotkey.upper()}", fg_color="#6c757d")

                next_hotkey = data.get("next_hotkey")
                if next_hotkey:
                    self.next_hotkey = next_hotkey
                    self.next_hotkey_cb = keyboard.add_hotkey(next_hotkey, self.play_next)
                    self.next_hotkey_btn.configure(text=f"{next_hotkey.upper()}", fg_color="#6c757d")

                saved_sounds = data.get("sounds", {})
                for name, info in saved_sounds.items():
                    path = info.get("path")
                    if os.path.exists(path):
                        self.sounds[name] = {"path": path, "hotkey": info.get("hotkey"), "hotkey_cb": None}
                        self.create_sound_row(name)
                        
                        hotkey = info.get("hotkey")
                        if hotkey:
                            cb = keyboard.add_hotkey(hotkey, lambda n=name: self.play_sound(n))
                            self.sounds[name]["hotkey_cb"] = cb
            except Exception as e:
                pass

    def on_closing(self):
        self.stop_all()
        self.destroy()
        sys.exit(0)

if __name__ == "__main__":
    app = SoundpadApp()
    app.mainloop()
