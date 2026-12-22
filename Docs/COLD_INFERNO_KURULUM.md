# Cold Inferno: silahlar, sesler, menüler ve çevre asset'leri

Bu paket projeye bir C++ modülü, 67 doku, 29 ses ve bir kurulum scripti ekler. Mevcut Blueprint'lerin hiçbirini değiştirmez. Sadece `BP_DoomlikeGameMode` içindeki **Player Controller Class** ayarı, kurulum scriptiyle `CIPlayerController` olarak değiştirilir.

## Neler eklendi

| Özellik | Ayrıntı |
| --- | --- |
| Silahlar | Doom gibi ekranın ortasında, ileri bakan klasik modeller; ekranda el ve kabza yok, silah ekranın altına yaslanır: 1 Glock tipi tabanca, 2 Çift namlulu kesik av tüfeği (8 saçma), 3 UZI tipi makineli (seri), 4 Plazma tabancası (patlayıcı mermi, alan hasarı) |
| Ateş mekaniği | Işın (hitscan) atış, saçılma, ateş hızı, geri tepme, mermi türleri (mermi, fişek, hücre), mermi bitince otomatik silah değiştirme |
| Animasyonlar | Ekrandaki silahın ateş ve geri tepme kareleri, yürürken sallanma (bob), silah değiştirirken indirip kaldırma, isabet ve patlama efektleri |
| Can ve zırh | Oyuncuya runtime'da eklenir. Zırh hasarın yarısını emer. Ölünce bölüm 3 saniye sonra yeniden başlar |
| Pickup'lar | Can, büyük can, zırh, ağır zırh, mermi, fişek, hücre ve dört silah (tabanca, kesik namlu, makineli, plazma; yandan görünüşlü sprite'lar) |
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
| 1-4 | Silah seç |
| Fare tekerleği | Sonraki / önceki silah |
| Esc veya P | Pause menüsü |

Editörde oynarken (PIE) Esc oyunu durdurur. Pause menüsünü orada **P** ile aç.

## Bilinmesi gerekenler

- **Eski tabanca:** `MAP_1`'deki `BP_WeaponPickup` hâlâ eski tabancayı verir. Onu alırsan iki silah aynı anda çizilir. Eski pickup'ı level'dan silmeni öneririm; yeni sistem tabancayla başlıyor. Yerine `CIPickup` koyup Type = Pistol seçebilirsin.
- **Düşmanların oyuncuya hasarı:** Can sistemi `ApplyDamage` ile gelen her hasarı dinler. `BP_Enemy` saldırırken oyuncuya `Apply Damage` çağırıyorsa can düşer. Çağırmıyorsa saldırı anında bir `Apply Damage` düğümü ekle (hedef: oyuncu, hasar: örneğin 10).
- **Düşman saldırı sesi:** `S_Enemy_Attack` hazır, ama saldırı anını Blueprint'ten bilemiyorum. İstersen `BP_Enemy`'nin saldırı anına bir `Play Sound at Location` düğümü ekle.
- **Ayar ince ayarları:** Silah değerleri (hasar, ateş hızı, saçılma, mermi) `CIWeaponComponent.cpp` içindeki kurucu fonksiyonda tek yerde duruyor.
- **Asset'leri yeniden üretmek:** `Tools/ColdInfernoUretici` içinde `python build_art.py` ve `python sounds.py` komutları dokuları ve sesleri yeniden üretir (Pillow, numpy ve scipy gerekir). Ekrandaki silahlar ve silah pickup'ları `doomweapons.py` ile çizilir. Sonra kurulum scriptini tekrar çalıştır.

## Sorun giderme

| Belirti | Çözüm |
| --- | --- |
| Silah ekranda görünmüyor | Kurulum scripti çalıştı mı? `/Game/ColdInferno/Textures/Weapons` dolu olmalı |
| Sprite'lar siyah kare | `M_CI_Sprite` materyali yok veya derlenmedi: script'i tekrar çalıştır |
| Ateş etmiyor, HUD yok | `BP_DoomlikeGameMode` → Player Controller Class = `CIPlayerController` olmalı |
| Fare hassasiyeti etkisiz | Ayarlar → Uygula'ya bas; değer kalıcı olarak kaydedilir |
| Duvarlarda doku gerilmiş | `M_CI_Surface` dünya hizalı (WorldAlignedTexture) çalışır; Output Log'da "basit UV" uyarısı varsa bana yaz |

## Arena ve yeni düşmanlar (v0.2)

C++ derlendikten sonra editör konsolunda:

```
py "C:/Users/user/Documents/Unreal Projects/Doomlike/Scripts/Unreal/cold_inferno_arena.py"
```

- **Düşmanlar** (`/Game/ColdInferno/Enemies`): `SourceArt/ColdInferno/Art/Enemies` sheet'leri Paper2D sprite + flipbook'a bölünür, her biri için `BP_Enemy_<Ad>` (CIEnemy çocuğu) oluşur. Değerler BP'nin Class Defaults'unda düzenlenebilir.

| BP | Saldırı | Can | Not |
|---|---|---|---|
| BP_Enemy_Kultist | Ateş topu | 50 | Mesafe korur |
| BP_Enemy_Kosucu | Yakın dövüş | 70 | Hızlı |
| BP_Enemy_PasDevi | Yer sarsma (alan hasarı) | 320 | Yavaş, iri |
| BP_Enemy_PasRahibi | 3'lü ateş topu | 180 | Süzülür |

- **Pickup BP'leri** (`/Game/ColdInferno/Pickups`): `BP_Pickup_Shotgun`, `_MachineGun`, `_Plasma` ve can/zırh/mermi. Sahneye sürükle bırak.
- **MAP_Arena "Buzlu Çukur"**: sekizgen arena, 4 basamaklı orta sunak (tepesinde plazma), 4 rün sütunu, rampalı iki balkon (makineli ve büyük zırh), siperler. `Arena_Yonetici` 5 dalga yönetir; dalgalar `Waves` dizisinde `Kultist:3, Kosucu:1` biçiminde, `/Game/Doomlike/Blueprints/BP_Enemy` gibi tam yol da olur. Doğma noktaları `CISpawn` etiketli Target Point'ler.
- Ana menüdeki "Yeni Oyun" artık MAP_Arena'yı açar. Müzik kaldırıldı.

## v0.3 güncellemesi

- **Arena büyüdü:** 8000 × 8000 birim; 5 basamaklı sunak, 8 sütunlu iç halka, iki yan balkon + kuzey balkonu (rampalı), 7 siper, 17 doğma noktası.
- **Toplanabilirler azaldı:** 22 → 13. Pompalı başlangıçta, makineli doğu balkonunda, plazma sunağın tepesinde, ağır zırh kuzey balkonunda.
- **Kalabalık dalgalar:** 7 dalga, 8'den 24 düşmana kadar.
- **Silah sesleri:** yerdeki her silah kendi uğultusunu çıkarır (yaklaşınca duyulur); alma ve kuşanma sesleri silaha özel (`Tools/ColdInfernoUretici/weapon_sounds.py`).
- **Düşman hasarı (türe göre):**

| Düşman | Hasar | Geri itme |
|---|---|---|
| Kültist | Ateş topu 8 (+ alan) | — |
| Koşucu İblis | Pençe 9, hızlı | Hafif |
| Pas Devi | Yer sarsma 28, 380 birim alan | Güçlü, havaya fırlatır |
| Pas Rahibi | 3 × 11 ateş topu | — |
| Orijinal BP_Enemy | Temas ısırığı 10 / 1,1 sn | Orta |

## v0.4 — Kale giriş salonu ve boss

- **Akış:** Arena 1 (5 dalga) temizlenince sunağın tepesinde portal açılır → **Kalenin Giriş Salonu**'na ışınlar (aynı haritada, X=+20000). Salonda 5 dalga, sonuncusu boss. Boss ölünce çıkış portalı ana menüye götürür.
- **Checkpoint:** Salona girdikten sonra ölürsen salonun girişinde, sahip olduğun silah ve cephaneyle yeniden başlarsın.
- **Salon:** 9000 × 3000, 1600 yüksek tavan; 12 sütunlu nef, iki yan galeri (merdivenli), avize ışıkları, sonda 3 basamaklı taht kürsüsü.
- **Gizli oda:** Batı duvarında duvar gibi görünen taş kapı. Doğu galerisinin ucundaki **rün taşına bakıp E** (veya F) bas → kapı yere kayar. İçinde büyük can, ağır zırh, hücre ve fişek.
- **Boss — Soğuk Kardinal** (4000 can, `BP_Enemy_Boss`, sınıf `CIBoss`):
  - Desenler sırayla: nişanlı 5'li yaylım, **boşluklu ateş halkası** (boşluktan geç), **2 kollu sarmal**, yakındaysan **yer çarpması** (750 birim, havaya fırlatır).
  - **Horde:** 15 sn'de bir 4 Koşucu/Kültist çağırır (en fazla 10).
  - **%50 altında öfkelenir:** daha hızlı saldırır, çift halka, 3 kollu sarmal, 6'lı çağırma. Can barı mora döner.
  - Ölünce minyonları da ölür; büyük can, ağır zırh, hücre ve fişek düşürür.
- **Denge ve hitbox:**

| Düşman | Can | Hasar | Düşürme şansı |
|---|---|---|---|
| Kültist | 60 | ateş topu 8 | %30 |
| Koşucu İblis | 90 | pençe 10 | %25 |
| Pas Devi | 600 | yer sarsma 30 | %80 |
| Pas Rahibi | 280 | 3 × 10 | %60 |
| Orijinal BP_Enemy | tek vuruş | ısırık 10 | %30 |
| Soğuk Kardinal | 4000 | 7–25 (desene göre) | garantili 4 eşya |

  Hitbox'lar artık sprite'tan otomatik ölçülüyor (`bAutoHitbox`, `HitboxWidthShare`). Dost ateşi yok: düşman mermileri düşmanlara işlemez.
- **Düşürmeler:** ölen düşman bazen küçük mermi/fişek/hücre, can veya zırh bırakır.
- **Silah sesleri yeniden tasarlandı:** tabanca (metalik çınlama + sürgü), pompalı (derin patlama, yankı, pompa ve yere düşen kovan), makineli (kısa, mekanizma tıkırtısı), plazma (FM zap + şarj vınlaması), plazma patlaması (buz kırılması). Ayrıca portal, ışınlanma, rün ve boss sesleri (`Tools/ColdInfernoUretici/weapon_fire_sounds.py`).
- Yerdeki silah görselleri küçültüldü (genişliğe göre ölçekleniyor).

## v0.5 — Cephane ve denge

- **Makineli şeridi** ayrı cephane: tabanca `Mermi` (en fazla 150), makineli `Şerit` (en fazla 300). Yeni pickup `BP_Pickup_Belt`.
- **Daha çok düşme:** Kültist %70, Koşucu %65, Pas Rahibi 2 zar (%100), Pas Devi 3 zar (%100). Düşenlerin %90'ı cephane; en az kalan cephane türü daha sık çıkar.
- **Dalga arası ikmal:** her temizlenen dalgadan sonra arenanın ortasına 4 cephane kutusu (normalin 2 katı) iner.
- **Arena 1:** 5. dalga silindi, 4 dalga. Salon dalgaları hafifletildi; boss 3200 can, en fazla 8 minyon.
- **Vuruş tespiti:** mermi izi artık görünmez tetikleyicilerden (pickup'lar, kapalı portal), uçan ateş toplarından ve cesetlerden geçiyor; ince küre izi sprite kenarını da sayıyor.
- **Serbest bakış:** fareyle yukarı/aşağı bakılır (±85°), nişan da bakış yönünü izler.
- Projenin eski `BP_Enemy`'si ve çizimleri silindi (MAP_1'deki 2 kopyası dahil).

## v0.6

- **Dalga takılması düzeltildi:** dalga, arenadaki tüm canlı düşmanları sayar. Dünyanın dışına düşen düşman ölür. 18 sn kimse ölmezse (en fazla 5 kalmışsa) kalanlar sana yakın bir doğma noktasına ışınlanıp saldırıya geçer; 3 denemeden sonra hâlâ bitmezse ölürler. 3 ve daha az düşman kalınca ekranda "KALAN DÜŞMAN: n" yazar.
- **Büyük düşman hitbox'ı:** Pas Devi, Pas Rahibi ve boss için sprite'la birlikte dönen düz bir vuruş kutusu (`ShotBox`). Kutu çizimin gerçek sınırlarından ölçüldü; hareket kapsülü daralttı, böylece dar yerlerde takılmıyorlar. Küçük düşmanlar değişmedi.
- **Düşürme oranı düşürüldü:** Kültist %12, Koşucu %10, Pas Rahibi %30, Pas Devi %50 (tek eşya). Asıl cephane kaynağı dalga sonu ikmali.

## v0.7

- **Zıplama:** Space (zıplama hızı 560, havada kontrol 0.45).
- **Son ekranlar:** Ölünce "ÖLDÜN" ekranı (Tekrar Başla = son checkpoint, Ana Menüye Dön). Boss'tan sonra çıkış portalına girince "ZAFER!" ekranı (Tekrar Oyna = baştan, Ana Menüye Dön). İkisinde de süre, öldürülen düşman ve ölüm sayısı yazar.
- **Kale salonu büyütüldü:** 11000 × 3800, tavan 1900; 14 sütun, daha geniş galeriler, 14 doğma noktası.
- **Gizli oda düzeltmesi:** batı duvarının altın süpürgeliği (60 birim) kapı eşiğinden geçiyordu, karakter üstüne çıkamıyordu; artık kapıda kesiliyor. (`cold_inferno_arena.py` yeniden çalıştırılınca haritaya işlenir.)

## v0.8 — İç Kule, zorluk, rekorlar

- **Zorluk** (ana menü): Kolay / Normal / Kabus. Hasar ×0.6/1/1.5, düşman canı ×0.8/1/1.25, ikmal ×1.5/1/0.7. `CISettings` slotuna kaydedilir.
- **En iyi 5 süre** ana menünün sağında (`CIScores` slotu). Zafer ekranı: gizli alan sayısı, zorluk, 3 yıldız (tüm gizli alanlar / hiç ölmeden / 20 dk altı), sıra.
- **Gizli alanlar (6)**: Buzlu Çukur'da KD köşe duvarındaki çatlak ve batı balkonundaki sandık→raf zıplaması; Kale'de rün taşıyla açılan oda ve doğu galerideki sancağın arkasındaki oyuk; Kule'de 2. kat güney duvar çatlağı (sancak arkası) ve 3. kattaki sandık→raf.
- **Kriyo topu (5)**: Hücre kullanır, 2.5 sn dondurur. Donmuş düşman +%50 hasar alır, ölünce parçalanır. Kale gizli odasında ve Kule'nin 2. katında.
- **Geri bildirim**: ekran sarsıntısı, isabet işareti, öldürme sesi, hasar yönü kenarları.
- **Anahtarlar**: mavi (Kule 2. kat) mavi kapıyı, kırmızı (3. kat) zirve rampasını açar. Kapıya **E** ile.
- **Patlayan buz kristalleri** (turuncu çekirdek): vurunca 380 birim yarıçapta 140 hasar; düşmanları da vurur.
- **Yarasa**: uçan, hızlı, zayıf sürü düşmanı. Boss da çağırır.
- **Pas Devi** ölünce 5 küçük can iksiri saçar.
- **İç Kule (Arena 3)**: Kale salonunun son dalgasından sonra açılan portal. 4 kat, duvar boyu rampalar, ortada boşluk; her kat rampanın tepesinde başlar. Zirvede Soğuk Kardinal; yenince zafer portalı.
- Haritayı yeniden kurmak: `py ".../Scripts/Unreal/cold_inferno_arena.py"`.

## v0.9 — 10 bölüm, yetenekler, yeni bosslar

**Yeni bilgisayara kurulum**
1. Unreal Engine **5.3** (Epic Games Launcher) ve Visual Studio 2022 ("Game development with C++" iş yükü) kur.
2. Repoyu klonla: `git clone https://github.com/Metovskii/Cold_Inferno.git`
3. `Doomlike.uproject`'e çift tıkla → "Missing modules… rebuild?" → **Yes** (C++ derlenir).
4. Editör açılınca alttaki konsola (Cmd) sırayla:
   - `py "<proje>/Scripts/Unreal/cold_inferno_setup.py"` (materyaller, oyun modu — ilk kurulumda)
   - `py "<proje>/Scripts/Unreal/cold_inferno_arena.py"` (1–3. bölümler, MAP_Arena)
   - `py "<proje>/Scripts/Unreal/cold_inferno_maps.py"` (v0.9 varlıkları + MAP_04 … MAP_10; tek harita: sonuna ` 6` gibi numara ekle)

**Bölümler:** 1 Buzlu Çukur (3 dalga) · 2 Kale Salonu (4) · 3 İç Kule (Soğuk Kardinal → Buz Novası) · 4 Kale Şehri (kar, Buz Bombacısı) · 5 Donmuş Surlar · 6 Kraliyet Meydanı (Kar Kolosu → Çığ Hücumu) · 7 Kemik Mahzenleri (karanlık, Gölge) · 8 Kara Su Sarnıcı · 9 Gölge Katedrali (Gölge Rahibe → Buz Meteoru) · 10 Kış Kralının Tahtı (uzun yol + sonsuz takviyeli arena).

**Yetenekler (60 sn):** Q Buz Novası · F Çığ Hücumu · R Buz Meteoru. Kış Kralı'nın kalkanı yalnızca yeteneklerle kırılır. E = kullan. Test için konsolda `CIAllAbilities`.

Bölümler arası silah/cephane/can/zırh/yetenek taşınır; ölünce bölüm başından devam edilir.

## v0.9.1 — Bölüm seçimi ve diller

- **Bölüm seç** (ana menü): 10 bölümden birinden başla. Bölüm 1–3 `MAP_Arena` içinde: 2 = kale salonu, 3 = iç kule
  (portallar `CIChapter2` / `CIChapter3` etiketli). Her bölüm o noktaya uygun silah, cephane, zırh ve yetenekle başlar
  (Nova 4+, Çığ Hücumu 7+, Meteor 10). Bölüm 1 dışından başlayan koşular rekor tablosuna yazılmaz.
- **Dil** (ana menü düğmesi ve Ayarlar → Dil / Language): Türkçe, English, Español, Deutsch. Menüde değişince menü yeniden açılır.
- Çeviriler `Tools/ColdInfernoUretici/loc_table.py` içinde (anahtar = Türkçe metin). Yeni metin eklersen tabloya satır ekle ve
  `python Tools/ColdInfernoUretici/loc_table.py` çalıştır → `Source/Doomlike/CILocTable.inl` yeniden üretilir, sonra derle.
  Kodda sabit metin `CILoc::T(TEXT("..."))`, biçimli metin `CILoc::Printf(TEXT("... %d"), ...)` ile yazılır; HUD mesajları ve
  harita betiklerindeki mesajlar otomatik çevrilir.

## v0.9.2 — Kayıt yuvaları, bölüm görevleri, başarımlar

- **Yeni Oyun → Kayıt yuvaları (3 adet).** Boş yuvada "Yeni Oyun" o anki zorlukla yeni kayıt açar. Dolu yuvada:
  *Devam et* (kalınan bölüm, son bölümün sonundaki silah/cephane/yeteneklerle), *Bölümler* (sadece açılmış bölümler;
  yıldızlar ve en iyi süre görünür), *Başarımlar* (12 adet), *Sil* (iki kez tıklanınca siler).
  Ana menüdeki **Devam et** son oynanan yuvayı açar. Kayıtlar `Saved/SaveGames/CI_Slot0..2.sav`.
- Kayda yazılanlar: toplam süre, leş, ölüm, gizli alan, yetenek leşi, kristal, boss leşi, bölüm başına en iyi süre /
  yıldız / gizli alan / leş / en az ölüm, başarımlar. Ölümde, ana menüye dönüşte ve her bölüm sonunda kaydedilir.
- **Her bölümün 3 farklı görevi var** (yıldız): süre, ölmeden, tüm gizli alanlar, en fazla hasar, yetenekle leş,
  kristal patlatma, yetenek kullanımı, bossu X saniyede devirme, canın X altına düşmemesi. Tablo: `CIProgress.cpp` (Missions).
  Bölüm başında HUD'da bölüm adı ve görevler, sağ üstte "GİZLİ x / y" görünür.
- **Bölüm sonu ekranı:** bölüm istatistikleri, görevler (yıldızlar tek tek yanar), rekor, kaydın genel toplamları ve
  yeni başarımlar. Enter / Boşluk / "Devam et" ile sonraki bölüme geçilir.
- MAP_Arena'daki gizli alanlar bölüme göre etiketli (`CISecretCh1..3`).
- UI sanatı: `Tools/ColdInfernoUretici/v10/ui10.py` → `SourceArt/ColdInferno/Art/UI` (çerçeve, düğme, şerit, ayraç,
  kilit, 12 başarım ikonu). Harita betiği içe aktarır.
- Gamepad: sağ tetik ateş, LB/RB silah, X kullan, A zıpla, Y Nova, sol tetik Çığ Hücumu, B Meteor, Menu duraklat.
- Test konsol komutları (oyun içi): `CIAllAbilities`, `CIDropScore <sıra>` (rekor tablosundan kayıt siler).

## v0.9.3 — Ayarlar, tuşlar, müzik, detaylı çizimler

- **Ayarlar dört sekmeli:** GENEL (ana ses, müzik, efektler, fare, FOV), GÖRÜNTÜ (çözünürlük, ekran modu, kalite, VSync;
  her değer `<` `>` ile kendi kutusunda), TUŞLAR (12 eylem yeniden atanabilir; tuşa tıkla → yeni tuşa bas, Esc vazgeçer,
  aynı tuş iki işe atanmaz, VARSAYILAN sıfırlar), DİL (listeden seç; ekran hemen o dile geçer). Uzun yazılar kutusuna
  sığacak kadar küçülür. Ana menüdeki DİL düğmesi bu sekmeyi açar.
- Yürüme / bakış eski "axis" eşlemelerinden geliyor; tuş ataması bunları da günceller (gamepad çubukları da eklendi).
- **Bölüm sonu ekranı:** arkada ana menünün hareketli kış manzarası, `S_Music_Review` ortam müziği
  (`Tools/ColdInfernoUretici/v10/music10.py`, kesintisiz döngü). Müzik sesi ayarlardan.
- **Kafadan vuruş:** isabet kutusunun üst %27'si kafa: x2 hasar (bosslarda x1.5), altın vuruş işareti.
- **Ganimet düşer:** yüksekte ölen düşmanın bıraktığı eşyalar zemine düşer.
- **Uçurum koruması:** oyuncu haritadan düşerse son sağlam yere döner (10 hasar). Bölüm 10'un başına buz duvar eklendi.
- **Takılan dalgalar:** bir süre kimse ölmezse kalan düşmanlar (kaç tane olursa olsun) oyuncuya doğru getirilir.
- **Gizli alanlar:** süreli kapılar artık kapanmıyor; kırılan duvarlar patlamalarla (kristal, plazma, meteor) ve
  yeteneklerle gerçekten kırılıyor (önceden radyal hasar duvarı hiç bulamıyordu).
- Bölüm 7–9 daha aydınlık. Uzun duvarlara kaide ve payandalar eklendi.
- **Çizimler:** `Tools/ColdInfernoUretici/v10/detail10.py` çevre dokularını, dekorları ve düşman sayfalarını iki kat
  çözünürlüğe çıkarır, ışık / gölge / doku ekler (kaynak: `v10/base`). Düşman hücreleri bu yüzden 2 kat, `body_scale` yarı.


## v0.9.4 — Tam ekran düzeltmesi, plazma alan hasarı, başlangıç ekranı, menü müziği

- **Tam ekran:** "Tam ekran" artık kenarlıksız tam ekran (masaüstü çözünürlüğü). Eski "özel tam ekran" ayarı kayıtlıysa
  ana menü açılırken otomatik çevrilir. `DefaultEngine.ini` → `bAllowHighDPIInGameMode=True`; Windows ölçeklemesi
  (%125/%150) yüzünden tıklama alanlarının aşağı kayması bitti.
- **Silah hasarları (iyi silah daha sert vurur):** Tabanca 15 · Pompalı 8 saçma × 11 · Makineli 13 (0.085 sn) ·
  Plazma 75 + **alan hasarı 80 / 480 yarıçap** (merkezden kenara %33'e düşer) · Kriyo topu 140 + alan 60 / 320.
  Patlama efekti alan yarıçapına göre büyür.
- **Başlangıç ekranı:** oyun açılınca "BAŞLAMAK İÇİN TIKLA" (tıklama veya herhangi bir tuş). Oturum başına bir kez.
- **Ana menü müziği:** `S_Music_Menu` — uğuldayan kış rüzgarı, altında yumuşak Am pad, derin drone, uzak çanlar
  (63 sn kesintisiz döngü). Üretici: `Tools/ColdInfernoUretici/v10/menumusic10.py`.
- Sadece sesleri yeniden içe aktarmak için: `cold_inferno_maps.py` içindeki `import_audio()`.
- **Performans:** harita ışıklarına çizim mesafesi (uzakta yumuşakça söner), titreyen ışıklar yalnız görünürken
  güncellenir, dekor sprite'ları 30 Hz / durağansa hiç tick etmez, HUD yazıları yalnız değişince yenilenir.
  Bölüm 4'te kare süresi 22.4 → 16.5 ms (ışık 144 → 5, çizim çağrısı 1010 → 306).
- **Mağaza görselleri:** `Marketing/` (kapak, Steam/itch boyutları, ekran görüntüleri);
  üretici `Tools/ColdInfernoUretici/v10/cover10.py`.

## v0.9.6 — Paketleme, FPS göstergesi, mağaza paketi

- **Paketleme:** Platforms → Windows → Package Project (Shipping, `Packaged/` klasörüne). Proje adı "Cold Inferno",
  sürüm 0.9.6, exe simgesi `Build/Windows/Application.ico`. Paket ~330 MB. Shipping derlemesini bozan editöre özel
  `InsertChildAt` çağrısı kaldırıldı.
- **FPS göstergesi:** Ayarlar → GÖRÜNTÜ → "FPS göstergesi" (sol üst köşe, yarım saniyelik ortalama).
- **Test komutları (yalnız geliştirme):** `CIArm <silah 0-4>`, `CIFire 1/0`, `CISpawn <Düşman> <mesafe> <açı>`.
- Plazma patlama efekti alan yarıçapının yarısına indirildi (büyük boyutta piksel deseni bozuluyordu).
- **Mağaza:** `Marketing/Screenshots` aksiyonlu 8 görüntü + ana menü; `ColdInferno_Teaser.mp4` (30 sn,
  üretici `Tools/ColdInfernoUretici/v10/teaser10.py`).

## v0.9.7 (derlenmedi) — Menü sadeleşti, trailer kaydedici

- Ana menü altı yalnız sürüm (v0.9.6); başlıktaki alt yazı kaldırıldı.
- `-CIDemo` trailer kaydedici (`Source/Doomlike/CIDemo.cpp`, `Tools/record_trailer.bat`), kurgu ve müzik:
  `Tools/ColdInfernoUretici/v10/trailer/`. yeni kapak `Marketing/ColdInferno_Cover_1920x1080.png` (eski piksel kapaklar `Marketing/PixelArt/`).
- Not: bu sürüm laptop bağlantısı koptuğu için derlenmeden push'landı; ilk iş editörü derleyip hataları düzeltmek.

## v1.0.0 — Sonsuz Arena, kontrol noktaları, katmanlı müzik

- **Sonsuz Arena:** ana menüden girilir. Dalgalar bitmez, her beşinci dalga boss dalgasıdır, rekor her zorluk için
  ayrı tutulur.
- **Kontrol noktası:** temizlenen her arenadan sonra alınır; ölünce bölüm başına değil oraya dönülür.
- **Müzik:** aynı tempoda üç katman (keşif, çatışma, boss) duruma göre birbirine geçer. Müzik ayarından kısılır.
  Üretici: `Tools/ColdInfernoUretici/v10/combat_music.py`.
- **Ayarlar → OYNANIŞ:** ekran sarsıntısı, silah sallanması, hasar parlaması, gamepad hassasiyeti, ters Y, nişangâh,
  ipuçları.
- **Diğer:** yükleme ekranı, emeği geçenler ekranı, pencere odağı kaybolunca duraklama, ilk açılışta sistem dili.
- **Yazı tipi:** Jersey 20 / Jersey 15 (OFL). Pixelify Sans kaldırıldı.
- **Dekor:** 59 sprite Blender'dan iki kat çözünürlükte üretilir: `Tools/Blender/ci_decor.py`, ardından
  `ci_pixelize.py decor`.
- **Testler:** `Tools/ci_game_tests.ps1` (Sonsuz Arena, kontrol noktası, müzik, demo bölümü, düşman yolları; yaklaşık beş dakika). Bütün ekranların
  görüntüsü için oyunu `-CITour` ile aç, çıktı `Saved/Tour` klasörüne yazılır.
- **Bilinen durum:** oyun açıkken laptop kapağı kapanıp uykuya geçilirse ekran kartı sürücüsü sıfırlanabilir ve oyun
  kapanır (12 ve 15 Aralık 2026 çökme kayıtları, Windows günlüğünde `nvlddmkm 153`).
- **Performans (22 Aralık 2026, RTX 4060 Laptop, 1920x1080, editör derlemesi, bölüm başlangıcı):** medyan kare süresi
  Bölüm 4 12,6 ms, Bölüm 9 9,4 ms, Bölüm 10 7,3 ms. Zayıf donanımda ölçülmedi.

## Demo bölümü — Buz Kıyameti

- **Giriş:** ana menüde DEMO BÖLÜMÜ düğmesi ya da doğrudan `MAP_Demo` haritası. Kayıt yuvasına ve rekor tablosuna yazmaz.
- **Başlangıç:** beş silah, üç yetenek, 200 can ve 200 zırh açık gelir. Yetenek bekleme süresi 12 saniyedir, cephane
  kendiliğinden dolar.
- **Akış:** Eşik (rune hedefi, buz kristalleri), Avlu (üç dalga), Mahzen (rune taşı, kırmızı anahtar), Katedral (üç dalga,
  mavi anahtar), Uçurum (kırık köprü, portal), Taht (düşman sürüsü ve boss). Yedi düşman türü, dört arena ve dört gizli
  alan vardır.
- **Boss:** Kış Kralı'nın Yansıması. Canı kampanyadaki kralın yüzde 55'idir.
- **Harita üretimi:** `Scripts/Unreal/cold_inferno_demo.py`; `cold_inferno_v10.py` içinden `maps 11` ile çalışır.
- **Performans (22 Aralık 2026, RTX 4060 Laptop, 1920x1080, editör derlemesi, çatışma sırasında):** medyan 11,6 ms,
  p95 13,8 ms, p99 15,0 ms.

### Yalnız demoyu içeren paket

`powershell -File Tools/ci_package_demo.ps1` içinde yalnız `MAP_MainMenu` ve `MAP_Demo` olan Shipping paketini üretir ve
tek dosyalık kurulum programına koyar: `PackagedDemo/ColdInferno_Demo_Setup.exe`. `-SetupOnly` son paketi yeniden sarar.

- Kurulum programı `Tools/Setup/Setup.cs`; Windows'un kendi C# derleyicisiyle derlenir, ek araç istemez. Yalnız kullanıcı
  için kurar (`%LOCALAPPDATA%\Programs\Cold Inferno Demo`), yönetici izni istemez, başlat menüsü ve masaüstü kısayolu
  koyar, Windows ayarlarındaki uygulama listesinden kaldırılır. Kaldırma yalnız kurduğu dosyaları siler; kayıtlar kalır.
- Oyunun istediği VC++ ve XInput dosyaları oyunun yanındadır, oyuncu başka bir şey kurmaz.
- Sessiz kurulum: `/S /D=<klasör> /NOSHORTCUTS`. Sessiz kaldırma: `Uninstall.exe /S`.
- Oyun kampanya haritalarının yokluğundan demo olduğunu anlar (`FCIRun::IsDemoBuild`); menüde yalnız OYNA, zorluk, dil,
  ayarlar, yapımcılar ve çıkış kalır. Editörde denemek için: `-CIDemoBuild`.
- Siteye koymak için site klasöründe: `python tools/demo.py <oyun projesi>`.
- Kampanya görselleri ve sesleri pakette durur, haritaları durmaz. Kurulum programı imzasızdır.

### Paket düzeltmesi

22 Aralık 2026 tarihli ilk v1.0.0 paketinde yalnız `MAP_MainMenu`, `MAP_1` ve `MAP_Arena` vardı; Bölüm 4-10 açılmıyor,
oyun ana menüye dönüyordu. Bütün haritalar artık `Config/DefaultGame.ini` içindeki `MapsToCook` listesinde. Yeni harita
eklenince oraya da yazılmalı. Paketi sınamak için oyunu `-CITour -CITest=showcase` ile aç: Bölüm 4-10'u gezer
(`5N_chapter.jpg`), demoyu sonuna kadar oynar (`41_demo_end.jpg`) ve kapanır (yaklaşık dört buçuk dakika). Resimler
`%LOCALAPPDATA%/Doomlike/Saved/Tour` klasöründedir.

### Düşman yolları düzeltmesi

v1.0.0'da Bölüm 4-10 haritalarının yol ağı (navmesh) neredeyse boştu; düşmanlar oyuncuya yalnız düz gidebiliyor, duvarın
çevresinden dolaşamıyordu. Yol ağı artık bölüm açılırken kurulur (editör derlemesinde 0,4-0,7 s). Bölüm 4, 5, 7, 8 ve 9'da
bazı balkonların merdiveni hâlâ yol ağına bağlı değildir; oralara yalnız uçan ve uzaktan saldıran düşmanlar konur.
Kampanya bu düzeltmeyle zorlaşmış olabilir, zorluk elle oynanarak denenmedi.
