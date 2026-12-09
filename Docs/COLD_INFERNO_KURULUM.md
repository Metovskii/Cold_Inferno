# Cold Inferno: silahlar, sesler, menüler ve çevre asset'leri

Bu paket projeye bir C++ modülü, 67 doku, 29 ses ve bir kurulum scripti ekler. Mevcut Blueprint'lerin hiçbirini değiştirmez. Sadece `BP_DoomlikeGameMode` içindeki **Player Controller Class** ayarı, kurulum scriptiyle `CIPlayerController` olarak değiştirilir.

## Neler eklendi

| Özellik | Ayrıntı |
| --- | --- |
| Silahlar | Doom gibi ekranın ortasında, ileri bakan ve tek sağ elle tutulan klasik modeller: 1 Savaş Bıçağı (yakın dövüş), 2 Glock tipi tabanca, 3 Çift namlulu kesik av tüfeği (8 saçma), 4 UZI tipi makineli (seri), 5 Plazma tabancası (patlayıcı mermi, alan hasarı) |
| Ateş mekaniği | Işın (hitscan) atış, saçılma, ateş hızı, geri tepme, mermi türleri (mermi, fişek, hücre), mermi bitince otomatik silah değiştirme |
| Animasyonlar | Açık buğday tenli el ve kol, ekrandaki silahın ateş ve geri tepme kareleri, yürürken sallanma (bob), silah değiştirirken indirip kaldırma, isabet ve patlama efektleri |
| Can ve zırh | Oyuncuya runtime'da eklenir. Zırh hasarın yarısını emer. Ölünce bölüm 3 saniye sonra yeniden başlar |
| Pickup'lar | Can, büyük can, zırh, ağır zırh, mermi, fişek, hücre, pompalı, makineli, plazma |
| Sesler | Silahlar, isabetler, pickup'lar, oyuncu, düşman (homurtu, acı, ölüm), kapı, menü sesleri |
| Müzik | Ana menü, ortam ve çatışma müziği döngüleri. Çatışmada müzik kendiliğinden çatışma moduna geçer |
| Düşman sesleri | `BP_Enemy`'ye dokunmadan, adında "Enemy" geçen her aktöre otomatik eklenir |
| Ana menü | Logo, katedral arka planı, Yeni Oyun / Ayarlar / Çıkış |
| Pause menüsü | Esc veya P ile açılır: Devam / Ayarlar / Ana Menü / Masaüstüne Çık |
| Ayarlar | Ana ses, müzik, efektler, fare hassasiyeti, FOV, çözünürlük, ekran modu, grafik kalitesi, VSync. Ayarlar kalıcı olarak kaydedilir |
| Çevre | 64×64 turkuaz dokular (tuğla, metal panel, zemin, ızgara, tavan, rünlü duvar, altın şerit, kapılar) ve dekorlar (mavi alevli mangal, mum, kafatası, sancak, kristal) |

## Kurulum

### 1. Visual Studio 2022

C++ kodunu derlemek için gerekli. Visual Studio Installer'da **Game development with C++** iş yükünü seç. Sağ taraftaki seçeneklerden **Unreal Engine installer** ve bir **Windows 10/11 SDK** işaretli olmalı.

### 2. Dosyaları projeye kopyala

Zip'in içeriğini `Doomlike` proje klasörüne çıkar. `Doomlike.uproject` dosyasının üzerine yazılmasına izin ver; bu dosya artık C++ modülünü ve gerekli eklentileri listeliyor.

### 3. Derle

`Doomlike.uproject` dosyasına çift tıkla. "Missing modules... rebuild?" sorusuna **Yes** de; derleme birkaç dakika sürer.

Hata alırsan şunu dene: `.uproject` dosyasına sağ tıkla → **Generate Visual Studio project files** → oluşan `Doomlike.sln` dosyasını aç → **Development Editor / Win64** seç → **Build**. Hata çıkarsa Output penceresindeki ilk hatayı bana gönder.

### 4. Kurulum scriptini çalıştır

Editör açılınca açık level'ı kaydet, sonra **Tools → Execute Python Script...** ile `Scripts/Unreal/cold_inferno_setup.py` dosyasını seç.

Script şunları yapar:
- Doku ve sesleri içe aktarır.
- Materyalleri oluşturur.
- Game mode'u bağlar.
- `MAP_MainMenu` haritasını oluşturur.
- Açık level'da Pas Katedrali graybox'ı varsa pickup, silah ve dekorları yerleştirir, duvarlara turkuaz dokuları giydirir.

Script'i tekrar çalıştırmak güvenli.

### 5. Ayarlar (bir kerelik, elle)

- **Project Settings → Maps & Modes → Game Default Map** = `MAP_MainMenu`. Paketlenmiş oyun ana menüyle açılır.
- **Project Settings → Packaging → Additional Asset Directories to Cook** listesine `/Game/ColdInferno` ekle. Kod bu asset'leri isimle yüklediği için paketlemede bu ayar şart.

## Kontroller

| Tuş | İşlev |
| --- | --- |
| Sol tık (basılı tut) | Ateş |
| 1-5 | Silah seç |
| Fare tekerleği | Sonraki / önceki silah |
| Esc veya P | Pause menüsü |

Editörde oynarken (PIE) Esc oyunu durdurur. Pause menüsünü orada **P** ile aç.

## Bilinmesi gerekenler

- **Eski tabanca:** `MAP_1`'deki `BP_WeaponPickup` hâlâ eski tabancayı verir. Onu alırsan iki silah aynı anda çizilir. Eski pickup'ı level'dan silmeni öneririm; yeni sistem tabancayla başlıyor.
- **Düşmanların oyuncuya hasarı:** Can sistemi `ApplyDamage` ile gelen her hasarı dinler. `BP_Enemy` saldırırken oyuncuya `Apply Damage` çağırıyorsa can düşer. Çağırmıyorsa saldırı anında bir `Apply Damage` düğümü ekle (hedef: oyuncu, hasar: örneğin 10).
- **Düşman saldırı sesi:** `S_Enemy_Attack` hazır, ama saldırı anını Blueprint'ten bilemiyorum. İstersen `BP_Enemy`'nin saldırı anına bir `Play Sound at Location` düğümü ekle.
- **Ayar ince ayarları:** Silah değerleri (hasar, ateş hızı, saçılma, mermi) `CIWeaponComponent.cpp` içindeki kurucu fonksiyonda tek yerde duruyor.
- **Asset'leri yeniden üretmek:** `Tools/ColdInfernoUretici` içinde `python build_art.py` ve `python sounds.py` komutları dokuları ve sesleri yeniden üretir (Pillow, numpy ve scipy gerekir). Ekrandaki silahlar `doomweapons.py` ile çizilir; ten rengi oradaki `SKIN` listesinden değiştirilebilir. Silah pickup'ları `realweapons.py` ile, `SourceArt/ColdInferno/Reference/temp_pistol.png` (Mutantleg, CC0) referansıyla üretilir. Sonra kurulum scriptini tekrar çalıştır.

## Sorun giderme

| Belirti | Çözüm |
| --- | --- |
| Silah ekranda görünmüyor | Kurulum scripti çalıştı mı? `/Game/ColdInferno/Textures/Weapons` dolu olmalı |
| Sprite'lar siyah kare | `M_CI_Sprite` materyali yok veya derlenmedi: script'i tekrar çalıştır |
| Ateş etmiyor, HUD yok | `BP_DoomlikeGameMode` → Player Controller Class = `CIPlayerController` olmalı |
| Fare hassasiyeti etkisiz | Ayarlar → Uygula'ya bas; değer kalıcı olarak kaydedilir |
| Duvarlarda doku gerilmiş | `M_CI_Surface` dünya hizalı (WorldAlignedTexture) çalışır; Output Log'da "basit UV" uyarısı varsa bana yaz |
