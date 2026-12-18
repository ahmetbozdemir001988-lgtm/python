# İstanbul Boğaz Turu — 60 sn video

**Çıktı:** `../istanbul_bogaz_turu.mp4` (1920×1080, 30 fps, H.264 High + AAC 192 kbps, tam 60,0 sn)

## Kurgu (9 klip, 0,7 sn yumuşak geçiş)

| # | Zaman | Klip | İçerik |
|---|-------|------|--------|
| 1 | 0,0–5,2 sn | 11307 | Vapur güvertesinden Boğaz ve kıyı + açılış başlığı (0,9–4,7 sn; fade-in 0,9–1,7, fade-out 3,9–4,7) |
| 2 | 4,5–10,5 sn | 44906 | Boğaz sularında tekneler (hızlandırılmış) |
| 3 | 9,8–17,2 sn | 39193 | Boğaz köprüsü |
| 4 | 16,5–23,7 sn | 29009 | İstanbul'a ilerleyen tekneler |
| 5 | 23,0–30,5 sn | 15709 | Kız Kulesi + "KIZ KULESİ / Salacak, İstanbul" etiketi (24,4–29,0 sn; fade-in 24,4–25,0, fade-out 28,4–29,0) |
| 6 | 29,8–37,7 sn | 35390 | Yolcu vapuru |
| 7 | 37,0–44,2 sn | 15639 | Kıyıdan geçen tekneler |
| 8 | 43,5–51,1 sn | 39192 | Kruvaziyer gemisi |
| 9 | 50,4–60,0 sn | 15575 | İstanbul üzerinde gün batımı (58,5'ten sonra karartma) |

## "Kadın olmasın" kontrolü

Tüm aday klipler (İstanbul/Boğaz etiketli 63 Mixkit videosundan başlığına göre insan içermesi muhtemel olanlar elenerek 24'ü) indirildi ve OpenCV ile kare kare tarandı:

- **YuNet yüz tespiti** (0,4 sn aralık, eşik 0,55) — tüm klipler
- **HOG kişi (insan) tespiti** (1,0 sn aralık) — tüm klipler
- Seçilen 9 klip ayrıca kullanılan zaman aralıklarında **0,15 sn aralık + 0,30 düşük eşikle** yeniden tarandı.

Sonuç: Seçilen 9 klibin kullanılan bölümlerinde yüz tespiti yok; düşük eşikte çıkan birkaç küçük kutu (≤ 26 px, skor ≤ 0,46) tek karelik yanlış pozitif olup insan/kadın içermez. İnsan silueti (HOG) tespiti yok. Kız Kulesi klibinin ilk 6 saniyesi (uzakta küçük ziyaretçi figürleri) kullanılmadı; kullanılan 6,1–13,6 sn aralığı yalnızca kule, deniz ve martıları içerir. Gün batımı klibinin insan silueti tespit edilen son 10 saniyesi (16,3 sn sonrası) kullanılmadı; kullanılan 6,0–15,6 sn aralığında tespit yok.

İlk taramada yüz/insan çıkan klipler (11995, 11998, 15571, 29018, 29020, 29022, 29025, 29026, 29033, 35445, 35481, 39173, 39186, 39189) hiç kullanılmadı.

**Nihai video taraması** (`scan_output.py`): 60 saniyenin tamamı 0,2 sn aralıkla YuNet (eşik 0,45) ve 0,5 sn aralıkla HOG ile tarandı. Sonuç: HOG insan tespiti yok; YuNet yalnızca tek bir örnekte küçük bir kutu verdi (t = 10,2 sn, skor 0,46, 1280 px ölçeğinde 16×21 px ≈ 1080p'de 24×32 px). Bu kare, 44906 ve 39193 kliplerinin crossfade ile harmanlandığı geçiş anına denk gelir; iki kaynak klipte de o anlarda tespit yoktur — harmanlama kaynaklı yanlış pozitiftir, kişi/kadın içermez.

## Gerçekçilik

- Tüm sahneler gerçek İstanbul/Boğaz çekimleri (yapay zekâ üretimi değil), doğal ışık ve renklerle; aşırı renk/efekt oynaması yapılmadı.
- Yalnızca hafif keskinleştirme (`unsharp 0.35`), 1080p Lanczos ölçekleme, 30 fps'e dönüşüm ve sade beyaz tipografi katmanları eklendi.
- Sert kesme yok; sahneler 0,7 sn crossfade ile bağlandı, giriş/çıkış karartmaları var.

## Doğrulama özeti (`verify.py`)

- Süre **60,000 sn**, **1800 kare**, 1920×1080, 30/1 fps, H.264 High @ ~9,5 Mbps, AAC 192 kbps 48 kHz stereo, `faststart` (moov başta), dosya ~72,9 MB.
- Kare farkı analizi: maksimum 10,4 — sert kesme yok; sahne geçişleri yumuşak.
- 25 fps kaynaklı kliplerde 30 fps'e dönüşüm nedeniyle tekrar eden kareler normaldir (25→30 dönüşümü); donma/bozuk kare yoktur.
- Katmanlar: başlık 0,9–1,7 fade-in, 3,9–4,7 fade-out; etiket 24,4–25,0 fade-in, 28,4–29,0 fade-out (kare bazında parlaklık ölçümüyle doğrulandı).
- Ses (müzik + ortam): −15,1 LUFS integrated, LRA 6,0 LU, true peak −1,1 dBFS (web için uygun seviye).
- `storyboard.jpg`: 9 sahneden 3×3 önizleme (2,5 / 7 / 13 / 20 / 26,5 / 34 / 40,5 / 47 / 54,5 sn).

## Ses

Miks üç katmandan oluşur: **müzik + deniz dalgası yatağı + vapur motoru + martı sesleri**. Tüm katmanlar `amix` (normalize=0) ile kazançları korunarak birleştirilir; master kazancı +5,0 dB, limiter −1 dBFS. **Ortam önde, müzik yatak seviyesinde:** müzik −4,5 dB, dalga −12 dB, vapur motorları −9 / −17,5 dB, martılar −14,5…+8,5 dB.

### Müzik
- Mixkit **"Valley Sunset"** — Alejandro Magaña (A. M.), `music/127.mp3` (Mixkit Stock Music Free License). 0,6–60,6 sn aralığı, 1,2 sn fade-in, 3,5 sn fade-out, **−4,5 dB** (ortamı öne çıkarmak için kısıldı; önceki sürümde 0 dB idi).

### Doğal ortam katmanı (yeni)

| Zaman | Katman | Kaynak | Kazanç | Not |
|-------|--------|--------|--------|-----|
| 0–60 sn | Deniz dalgası yatağı | Mixkit SFX 1189 *"Sea waves ambience"* (8–68 sn) | −12,0 dB | 1,4 sn fade-in, 3,0 sn fade-out; kesintisiz zemin |
| 1,0–11,0 sn | Vapur güvertesi: motor + su | Mixkit SFX 1183 *"Motorboat on the sea"* (6–16,6 sn) | −9,0 dB | açılış güverte sahnesi; 1,6 sn fade-in, 2,0 sn fade-out |
| 29,9–51,2 sn | Yolcu vapuru / kruvaziyer: alçak motor uğultusu | Mixkit SFX 3077 *"Ship engine loop"* (döngü, 420 Hz alçak geçiren) | −17,5 dB | 1,8 sn fade-in, 2,3 sn fade-out |
| 4,6 sn | Martı (sol yakın) | Commons *Gull 1.ogg*, 6,4 sn'den 2,9 sn | −11 dB | güverte |
| 10,6 sn | Martı (sağ yakın) | Commons *Gull 2.ogg*, 0–4,3 sn | −11,5 dB | köprü |
| 17,4 sn | Martı sürüsü (uzak) | Commons *XC707075 Herring Gull*, 1,5–9,0 sn | −3,5 dB | tekneler |
| 23,9 sn | Martı (sağ) | *Gull 1.ogg*, 10,8 sn'den 2,2 sn | −14,5 dB | Kız Kulesi geçişi |
| 25,4 sn | Tek martı çığlığı (sağ) | *Gull 2.ogg*, 0–2,0 sn | −11,5 dB | Kız Kulesi |
| 27,3 sn | Martı (sol) | *Gull 1.ogg*, 0,1–3,3 sn | −13,5 dB | Kız Kulesi |
| 32,0 sn | Martı sürüsü (sağ) | *XC707075 Herring Gull*, 29–35 sn | −1,5 dB | vapur |
| 38,6 sn | Martı (sol yakın) | *Gull 2.ogg*, 0–3,6 sn | −13,5 dB | kıyı tekneleri |
| 44,6 sn | Martı sürüsü (sol) | *XC707075 Herring Gull*, 1,5–9,0 sn | −5,5 dB | kruvaziyer |
| 50,2 sn | Uzak martı sürüsü | Commons *Gulls above the street at dawn.ogg*, 31–40 sn | +8,5 dB | gün batımı |

Her martı olayı stereo panoramaya yerleştirilir (sol/sağ katsayıları), 60 ms giriş / 300 ms çıkış fade'i vardır.

**Ses kaynakları ve lisanslar**
- Mixkit SFX (Mixkit Sound Effects Free License): 1189 *Sea waves ambience*, 1183 *Motorboat on the sea*, 3077 *Ship engine loop*.
- Wikimedia Commons: *Gull 1.ogg* (avphillips, **kamu malı**), *Gull 2.ogg* (avphillips, **kamu malı**), *Gulls above the street at dawn.ogg* (earthcalling, **kamu malı**), *XC707075 – European Herring Gull – Larus argentatus.mp3* (Sonothèque ADVL, **CC0**).
- Atıf gerektiren (CC BY-SA) hiçbir ses kullanılmadı.

**Seviye dengesi** (`--stem` ile ölçüldü): 2–57 sn ortalamasında müzik −18,9 dB, ortam katmanı −21,2 dB; ortam müziğin **2,4 dB altında** (önceki sürümde 8,4 dB altındaydı). Martı/vapur olaylarında ortam öne geçer: 6. sn'de eşit (−18,4 / −18,5 dB), 34. sn'de +2,1 dB, 49–51. sn'de −1,5…−2 dB. Miks: **−15,1 LUFS** integrated, LRA 6,0 LU, true peak **−1,1 dBFS** (limiter −1 dBFS).

Kliplerin kendisinde ses yok (Mixkit 720p dosyaları sessizdir); tüm işitsel doku yukarıdaki katmanlardan gelir.

## Lisans notu

Video klipleri ve müzik Mixkit'in ücretsiz lisansları kapsamındadır (ticari kullanımda atıf gerekmez; kliplerin yeniden satışı/dağıtımı yasaktır). Kaynak: mixkit.co

## Yeniden üretme

```
python bogaz_turu\make_overlays.py            # başlık/etiket PNG'leri
python bogaz_turu\build_video.py              # videoyu (görüntü + ses) render eder
python bogaz_turu\build_video.py --stem       # sadece ses: miks + müzik/ortam stem'leri (seviye ölçümü)
python bogaz_turu\build_video.py --ses-only   # sadece ses miksi (mix_test.wav)
python bogaz_turu\verify.py                   # teknik doğrulama
python bogaz_turu\scan_output.py              # nihai videoyu yüz/insan için tarar
```

Katman seviyeleri `build_video.py` başındaki `MUSIC_DB`, `MASTER_DB`, `WAVES_DB`, `ENGINE1_DB`, `ENGINE2_DB` sabitleri ve `GULLS` listesindeki kazançlarla ayarlanır.

Kaynak klipler, ses efektleri, müzik, indirme/tarama betikleri ve ara çıktılar geçici klasörde: `%TEMP%\opencode\bosphorus\`
(`assets\` klipler, `sfx\` ortam sesleri, `music\` müzik, `stem_music.wav` / `stem_amb.wav` / `mix_test.wav` ses ölçüm dosyaları, `ambient_check.py`, `stem_stats.py` ölçüm betikleri).
