<div align="center">
  <h1>🎵 Kwanx Soundpad Pro</h1>
  <p><b>Gelişmiş Çift Çıkışlı (Dual-Output) Oyuncu Soundpad Uygulaması</b></p>
</div>

Kwanx Soundpad Pro, oyun oynarken veya sesli sohbet uygulamalarında (Discord, TeamSpeak vb.) arka planda ses efektleri ve şarkılar çalmanızı sağlayan açık kaynaklı, profesyonel bir ses panosu (soundpad) yazılımıdır. 

Sesi hem sizin kulaklığınıza hem de "Sanal Kablo (Virtual Cable)" aracılığıyla karşı tarafa mikrofonunuzdan eşzamanlı olarak iletme yeteneğine sahiptir.

## ✨ Özellikler

- **Çift Cihaz Çıkışı (Dual-Output):** Çaldığınız sesi aynı anda iki farklı donanım cihazına gönderebilirsiniz.
- **Kesintisiz Alt İşlem Mimarisi (IPC):** Şarkılar ana programı dondurmaz. Arka planda çalışır ve anında duraklatılabilir/devam ettirilebilir.
- **Oyun İçi Kısayol Tuşları (Hotkeys):** Seçtiğiniz tuşlara basarak oyunu alta almadan sesleri tetikleyebilirsiniz.
- **Dinamik Ses Kontrolü:** Şarkı çalarken bile anlık olarak sesi kısıp açabilirsiniz.
- **Akıllı Geçiş:** Bir şarkı çalarken yenisine basıldığında eski şarkı otomatik susar, sesler birbirine karışmaz.
- **Otomatik Ayar Kaydı:** Cihaz ve tuş atamalarınız uygulamayı kapatsanız bile otomatik olarak hatırlanır.
- **Hafif ve Modern Arayüz:** CustomTkinter ile tasarlanmış karanlık mod (dark-theme) arayüz.

## 🚀 Kurulum

Uygulamanın Discord'a ses iletebilmesi için ses kartınıza sanal bir mikrofon kablosu eklemeniz gerekmektedir.

1. **VB-Audio Virtual Cable Kurulumu:**
   - [VB-Audio Resmi Sitesine Git](https://vb-audio.com/Cable/)
   - Windows için olan sürümü indirin ve kurun. (Bu işlem bilgisayarınıza `CABLE Input` ve `CABLE Output` adında iki sanal donanım ekler).

2. **Discord Ayarları:**
   - Discord'u açın: `Kullanıcı Ayarları > Ses ve Görüntü`
   - **Giriş Aygıtı (Mikrofon)** olarak `CABLE Output` seçeneğini seçin.

3. **Uygulamayı Çalıştırma:**
   - Paylaşılan `.exe` dosyasını çalıştırın veya kaynak kodundan başlatmak için gerekli Python kütüphanelerini kurun:
   ```bash
   pip install customtkinter pygame keyboard
   python main.py
   ```

## 🎯 Uygulama İçi Ayarlar

Uygulama arayüzünde üstte bulunan 2 cihaz seçeneğini şu şekilde ayarlayın:
- **Discord Cihazı:** `CABLE Input`
- **Senin Duyacağın Cihaz:** `Kendi Kulaklığın/Hoparlörün`

Bu ayarları bir kez yapmanız yeterlidir, uygulama bunları hafızasına kaydedecektir.

## 🛠️ Derleme (.exe Yapma)
Uygulamayı bağımsız bir çalıştırılabilir dosya (.exe) haline getirmek için:
```bash
pip install pyinstaller
pyinstaller --noconsole --onefile --name="KwanxSoundpad" main.py
```

---
*Bu proje Kwanx (Umut) tarafından geliştirilmiştir.*
