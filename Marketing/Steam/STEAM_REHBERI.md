# Cold Inferno Steam sayfası: ne nereye girilecek

Hazırlanma: 22.12.2026. Kurallar aynı gün Steamworks belgelerinden okundu. Sayfanın nasıl duracağını görmek için `onizleme.html` dosyasını tarayıcıda aç.

## 1. Hesap ve ücret (yalnızca sen yapabilirsin)

1. https://partner.steamgames.com adresinde Steamworks hesabı aç, sözleşmeleri imzala.
2. Oyun başına 100 USD ücreti öde. İade edilmez. Oyun 1.000 USD gelire ulaşınca geri kazanılır.
3. Banka, vergi ve kimlik bilgilerini gir. Vergi doğrulaması 30 güne kadar sürebilir.

Takvim:

| Şart | Süre |
| --- | --- |
| Ücret ödendikten sonra çıkışa kadar bekleme | en az 21 gün |
| "Çok yakında" sayfasının yayında kalması | en az 2 hafta |
| Sayfanın incelemeye gönderilmesi | yayına almak istediğin günden en az 7 iş günü önce |

## 2. Basic Info

| Alan | Değer |
| --- | --- |
| Ad | Cold Inferno |
| Geliştirici, yayıncı | Eye Bridge Studios (`Config/DefaultGame.ini` içinden; sözleşmedeki adla uyumunu kontrol et) |
| Tür | Action, Indie |
| Platform | Windows |
| Oyuncu | Single-player |
| Gamepad | Partial Controller Support (menüler gamepad ile denenmedi) |
| Diller | English, Turkish, Spanish - Spain, German: yalnızca **Interface**. Oyunda seslendirme yok |

**İşaretleme:** Steam Achievements, Steam Cloud, Trading Cards. Oyunda Steam bağlantısı yok; 20 başarım ve kayıtlar yalnızca oyunun içinde. İşaretlersen sayfa yanlış bilgi verir.

**Etiketler** (bu sırayla): Boomer Shooter, FPS, Retro, Fast-Paced, Gothic, Dark Fantasy, Action, Shooter, Pixel Graphics, Gore, Demons, Old School, Arena Shooter, First-Person, Singleplayer, Atmospheric, 3D, Difficult, Violent, Indie. Listede çıkmayanı atla; en az 5 etiket şart.

## 3. Description

`metin/` içinde dört dilin kısa ve uzun açıklaması var. `[h2]`, `[list]`, `[b]` Steam'in biçim etiketleridir, olduğu gibi yapıştır. `<<< about/... >>>` satırlarının yerine o videoyu editörün medya aracıyla ekle. Metinlere tarih, link ya da "şimdi al" gibi çağrı ekleme; Steam reddeder. İspanyolca ve Almancayı yayından önce anadili olan birine okut.

## 4. Sistem gereksinimleri

**Bu tablo tahmindir.** Oyun yalnızca RTX 4060 Laptop ve 16 GB RAM olan bir bilgisayarda çalıştırıldı. En düşük değeri yayından önce zayıf bir bilgisayarda dene.

| | Minimum | Önerilen |
| --- | --- | --- |
| OS | Windows 10 64-bit | Windows 11 64-bit |
| Processor | Intel Core i5-8400 / AMD Ryzen 5 2600 | Intel Core i5-11400 / AMD Ryzen 5 5600 |
| Memory | 8 GB RAM | 16 GB RAM |
| Graphics | NVIDIA GTX 1060 6 GB / AMD RX 580 8 GB | NVIDIA RTX 3060 / AMD RX 6600 XT |
| DirectX | Version 12 | Version 12 |
| Storage | 2 GB | 2 GB |

## 5. Graphical Assets

| Steamworks alanı | Dosya |
| --- | --- |
| Header Capsule | `magaza/header_capsule_920x430.png` |
| Small Capsule | `magaza/small_capsule_462x174.png` |
| Main Capsule | `magaza/main_capsule_1232x706.png` |
| Vertical Capsule | `magaza/vertical_capsule_748x896.png` |
| Page Background | `magaza/page_background_1438x810.png` |
| Screenshots | `ekran_goruntuleri/` (10 adet, 1920x1080, oynanmamış oyun karesi) |
| Library Capsule | `kutuphane/library_capsule_600x900.png` |
| Library Header | `kutuphane/library_header_920x430.png` |
| Library Hero | `kutuphane/library_hero_3840x1240.png` (yazısız olmak zorunda) |
| Library Logo | `kutuphane/library_logo_1280.png`, konum: sol alt |
| Shortcut Icon | `simge/shortcut_icon_512x512.png` |
| App Icon | `simge/app_icon_184x184.jpg` |
| Trailer | `trailer/ColdInferno_Trailer_1080p.mp4`, küçük resim: `trailer/kucuk_resim_1920x1080.jpg` |

En az dört ekran görüntüsünü "her yaşa uygun" işaretlemen gerekir. Kansız olanlar: 01, 04, 06, 07.

## 6. Content Survey

Yanıtlar onaydan sonra ancak Steam Support ile değişir. Aşağıdakiler taslaktır; doğruluğundan sen sorumlusun.

**Şiddet:** sık, stilize. Açıklama metni:

> The game contains frequent stylised, pixel-art violence. Enemies (demons, cultists and undead) bleed, are dismembered and can be frozen and shattered. The setting shows skulls, coffins, corpses and occult imagery. There is no sexual content and no nudity.

**Yapay zekâ:** Steam, oyunla gelen ve yapay zekâ yardımıyla üretilmiş görsel, ses, metin ve çeviriyi soruyor. Bu projede üretim scriptleri, çeviriler ve mağaza metinleri Claude ile hazırlandı, bu yüzden "Pre-Generated" bölümü işaretlenmeli. Taslak:

> AI tools (an AI coding assistant) were used during development. The assistant helped write the scripts that generate the game's sprites, textures, 3D models, sound effects and music, and helped write and translate the in-game text and store page. No AI content is generated while the game is running.

Kendi elinle yaptığın ya da başka kaynaktan aldığın içerik varsa metni ona göre düzelt.

## 7. Sıra

1. Yukarıdaki alanları doldur, "Mark as ready for review" de.
2. Onaydan sonra sayfayı "Coming Soon" olarak yayınla; istek listesi o gün toplamaya başlar.
3. Fiyatı ve oyun yapısını (build) ayrıca gir. Yapının da incelemeden geçmesi gerekir.

## Yeniden üretmek

`Tools/Blender/ci_keyart.py` (kapak sahnesi), sonra `Tools/ColdInfernoUretici/v10/` içinde `steam_assets.py`, `steam_media.py`, `steam_page.py`. Her dosyanın başında komutu yazar.
