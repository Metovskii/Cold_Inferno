# Cold Inferno — Epizodik Bellek

Bu dosya, v0.10 geliştirme sürecinin olay olay kaydıdır: ne istendi, ne yapıldı, neden öyle karar verildi, nerede
takılındı. Amaç, projeye sonradan dönen birinin (insan ya da yapay zekâ asistanı) bağlamı baştan çıkarmak zorunda
kalmadan kaldığı yerden devam edebilmesi.

- Proje: Unreal Engine 5.3, C++ (`Source/Doomlike`), harita ve varlıklar Python betikleriyle üretiliyor.
- Dal: `v0.10` (`main` v0.9.5'te, `f2414af`).
- Oyun dili Türkçe; metinler `CILoc` üzerinden TR/EN/ES/DE.

---

## Bölüm 1 — İnceleme ve v0.10'un başlangıcı

**İstek:** Oyunu incele, rapor ver; sonra haritaları, silahları ve düşmanları Blender ile yeniden üret.

**Yapılan:**
- Silahlar `Tools/Blender/ci_weapons.py` ile modellendi, `Tools/Blender/ci_pixelize.py weapons` ile piksel sprite'a
  çevrildi. Düşmanlar için `ci_enemies.py` + `ci_pixelize.py enemies`.
- Haritalar `Scripts/Unreal/cold_inferno_v10.py` ile genişletildi (bölüm başına ölçek `MAPS10`), modüler yapı kiti
  (`SM_CI_*`) eklendi.
- Bir GPU çökmesi çözüldü: `Config/DefaultEngine.ini` içinde `r.Shadow.Virtual.Enable=0`.

**Commit:** `da483b6` — v0.10 WIP.

## Bölüm 2 — Silah pozları, büyük düşmanlar, arena siperleri

**İstek:** Namlular aşağı değil karşıya baksın; düşmanlar büyüsün ve detaylansın; haritalar daha komplike olsun;
oyuncuyu sıkmayan bir döngü; ikmal/zorluk dengesi; bug taraması.

**Kararlar ve nedenleri:**
- Düşmanlar `GROW=1.2` (bosslar `1.1`) ile büyütüldü; vuruş kutuları ve süzülme yüksekliği de aynı oranda
  ölçekleniyor (`grow()`), yoksa isabet hissi bozuluyordu.
- Arenalara siper eklendi (`dress_arenas`): sütun, alçak duvar, kırık kütük. Kural: arena merkezinden `CLEAR=480`
  açıklık, siperler arası `COVER_GAP=750`.
- Düşmanların takılması: aynı katta değilse navmesh ile kovala, yol yoksa doğrudan oyuncuya yürü.

**Takılınan yerler:**
- MAP_06'da zemin çeşmenin üstünde algılandı, siper çıkmadı. Çözüm: `_arena_floor` örnek halkalarındaki en sık
  zemin yüksekliğini alıyor.
- MAP_05'te hendek buzu engel sayıldı. Çözüm: yatay engel yoklamaları zeminin 100 cm üstünde.

**Commit:** `167e1a1` — v0.10.1.

## Bölüm 3 — Kabus dengesi, tek atan silah, optimizasyon, masaüstü paketi

**İstek:** Kabus'ta düşman canı artsın; bazı bölümlerde düşmanlar üstümüze gelmiyor; ilk arenadaki 4. silah
(plazma) Normal'de tek atıyor; optimize et; masaüstünden oynanabilir paket.

**Yapılan:**
- Plazma: hasar 42, alan hasarı 30 / yarıçap 300. Hücre ikmali ×1.6 ile telafi edildi.
- Takılan düşman kontrolü: 2.5 sn'de bir; ilerlemiyorsa ve uzaktaysa oyuncunun görüş alanı dışında, navmesh
  üstünde bir noktaya ışınlanıyor (`ACIEnemy::Regroup`).
- Ölen düşmanın hareket bileşeni kapatılıyor, tick aralığı 0.05.
- Yansımalar SSR'ye alındı (`r.ReflectionMethod=2`), `r.Lumen.TraceMeshSDFs=0`.
- Shipping paketi `Packaged/Windows/Doomlike.exe`, masaüstü kısayolu "Cold Inferno".

## Bölüm 4 — Doom akıcılığı, keçi rahibi, başarımlar (v0.10.2)

**Değerlendirme:** Eski Doom oyunlarına göre oyun yavaştı: oyuncu 600 hızla yürüyordu, düşman mermileri oyuncudan
hızlıydı (yana kaçarak sıyrılmak mümkün değildi), dalga araları 6–8 sn, arenalar arası yürüyüş boştu.

**İstek:** Önerilerin hepsini yap; keçi düşmanı (Pas Rahibi) daha zor saldırsın ve ölene kadar ikişer düşman
çağırsın; başarımları 1–1.5 saatte bitecek, ödüllendirici şekilde yeniden düzenle; 100 ve 500 öldürme ekle.

**Yapılan:**
- Oyuncu: `MaxWalkSpeed 950`, `MaxAcceleration 9000`, `BrakingDecelerationWalking 7000`
  (`ACIPlayerController::OnPossess`).
- Mermi hızları oyuncunun altına çekildi: Kultist 800, Pas Rahibi 850, boss salvosu 1150, spiral 900.
- Tempo: dalga arası 2.5–3 sn, ilk dalga 1.5 sn, doğma aralığı 0.4 sn (`pace_directors`).
- Harita ölçekleri 1.0–1.1'e indirildi (daha sıkı).
- Pusular (`place_ambushes`): arena yarıçapı dışında, başlangıçtan 1800 cm uzakta, ikmal ve dekor noktalarının
  çevresine 3–5 uyuyan düşman. Arenanın içine konmuyor; yoksa yönetici dalgayı bitirmek için onları bekler.
  MAP_08 ve MAP_09'da uygun nokta çıkmadı.
- Kabus artık sadece "daha sağlam" değil, "daha hızlı": can ×1.25, hız ×1.2 (`EnemySpeedScale`), saldırı sıklığı ×1.3
  (`EnemyAggroScale`).
- Pas Rahibi (`bPatternAttacks`): sırayla 5'li yelpaze → öne nişan alan 4'lü seri → 2 güdümlü küre. Her 9 sn'de 2
  yardımcı çağırıyor (Kultist/Koşucu), aynı anda en fazla 6, yardımcıların düşürme şansı ×0.4.
  Alanlar `HelperTypes/HelperCount/HelperInterval/HelperMax`; `Summon*` adı `ACIBoss` ile çakıştığı için
  kullanılmadı (UHT gölgeleme hatası).
- Başarımlar 12 → 20. 0–11 sırası korunuyor (kayıtlardaki bit maskesi bozulmasın). Yeniler: 100 / 500 öldürme,
  75 kafa vuruşu, 25 parçalama, 10 kristal, 15 Pas Rahibi, 100'den az hasarla bölüm, 5 silahın hepsi. Eşikler
  düşürüldü: yıldız 12/24, gizli alan 8, yetenekle öldürme 50.
  Sayaçla açılanlar anında açılıyor (`CIProgress::CheckLiveAchievements`) ve ödül veriyor: +25 can, +25 zırh,
  sahip olunan silahlara deponun ¼'ü kadar cephane.
- Yeni ikonlar `Tools/ColdInfernoUretici/v10/ui10.py` içinde (16×16 piksel), çeviriler `loc_table.py` içinde.

**Denge (Kabus, ikmal / düşman canı oranı):** 1.29 – 2.00 aralığında; her bölüm 1.0'ın üstünde.

## Bölüm 5 — Trailer kurgusu, elle pusular, uykuda doğan düşmanlar (22 Aralık 2026)

**Yapılan:**
- Trailer yeniden kurgulandı ve commit edildi (`Marketing/ColdInferno_Trailer.mp4`, 50 sn).
- MAP_08 ve MAP_09'a elle pusu: `HAND_AMBUSHES` (`cold_inferno_v10.py`), haritalarda 4'er grup, 16 ve 18 düşman.
  Bu iki harita tek arena olduğu için yönetici (`RemainingEnemies`) artık uyuyan düşmanları dalgadan saymıyor.
- Pas Rahibi'nin çağırma sayacı uyandığı anda başlıyor (`ACIEnemy::WakeUp`): ilk çağrı 4.5 sn sonra.
- **Hata düzeltmesi:** `bStartAwake`, `SpawnActor`'dan sonra atanıyordu; `BeginPlay` o sırada bitmiş olduğundan dalga
  düşmanları ve yardımcılar uykuda doğuyor, oyuncuyu görmeden (4000 cm) saldırmıyordu. Artık `WakeUp()` çağrılıyor.
  Dalgalar bu yüzden eskisinden daha saldırgan; zorluk hissi oynanarak denenmeli.

## Bölüm 6 — v1.0.0 (22 Aralık 2026)

**Yapılan:** Sonsuz Arena, kontrol noktaları, katmanlı müzik, OYNANIŞ ayarları, yükleme ekranı, yeni yazı tipi, yeni
karakter, silah ve dekor görselleri. Ayrıntı: `COLD_INFERNO_KURULUM.md` v1.0.0 bölümü.

**Tuzaklar:**
- `Scripts/Unreal/cold_inferno_arena.py` modül olarak içe aktarılınca bütün kurulumu çalıştırıyordu; artık `__main__`
  koruması var.
- Yazı tipi içe aktarımı commandlet'te çöker (Slate yok). Tam editörle çalıştır: `-ExecutePythonScript=... -nullrhi`.
- Shipping derlemesi dosyaları birleştirir (unity build). Genel değişken adları dosyalar arasında çakışırsa paket düşer.
- `PlayerTick` duraklatmada çalışmaz; duraklatmada da işlemesi gereken kod `TickActor` içinde.
- Blender GPU render'ı sürerken iki oyun kaydı birden açma: ekran kartı zaman aşımına düşer, kayıt kilitlenir.

## Bölüm 7 — Demo bölümü ve yol ağı (22 Aralık 2026)

**Yapılan:** `MAP_Demo` (Buz Kıyameti), menü düğmesi, demo modu (`FCIRun::bShowcase`), `showcase`, `paths` ve `view`
testleri. Ayrıntı: `COLD_INFERNO_KURULUM.md` "Demo bölümü".

**Tuzaklar:**
- `DirectoriesToAlwaysCook` haritaları pakete katmaz (`MapsToCook` doluyken). Yeni harita `MapsToCook` listesine yazılır;
  yoksa `OpenLevel` sessizce ana menüye döner. Shipping, komut satırındaki harita adını yok sayar.
- Commandlet navmesh kuramaz: `Nav->Build()` orada 0,01 saniyede biter ve ağ boş kalır. Ağ oyun açılışında
  `ACIPlayerController::BuildNavigation` içinde kurulur. Harita değişince `ci_game_tests.ps1 -Batch 3,4` çalıştır.
- Merdiven basamakları 40 cm. Varsayılan ağ (35 cm tırmanma, 19 cm hücre) onları uçurum sayar; 45 cm ve 10 cm kullanılıyor.
- `paths` testi balkonların yarısından azı kopuksa geçer; kopuk noktaları yine satırında yazar.
- `-script=` yoluna argüman eklenirse yol düz eğik çizgiyle yazılmalı (`\167` sekizli kaçış sayılıyor).

---

## Çalışma notları (tekrar eden tuzaklar)

- **Satır sonları:** Dosyalar karışık (CRLF/LF). Python ile düzenlerken baytları oku, `\n`'e normalize et, dosya
  CRLF ise geri çevir. Yoksa bütün dosya değişmiş görünür. Kontrol: `git cat-file -p HEAD:<dosya> | head -1 | od -c`.
- **Derleme:** UnrealEditor-Cmd çalışırken derleme yapma.
  `Build.bat DoomlikeEditor Win64 Development -Project=<uproject> -WaitMutex`
- **Harita üretimi:**
  `UnrealEditor-Cmd.exe <uproject> -run=pythonscript "-script=Scripts/Unreal/cold_inferno_v10.py ci_v10_run maps" -unattended -nop4 -nosplash -NullRHI`
  (`maps` sprite'ları atlar; sonuna sayı eklenirse yalnız o harita, ör. `maps 8`). `-script=` yolu mutlak ve boşluksuz
  olmalı (8.3 kısa yol). Betik kit/UI/pickup asset'lerini de yeniden kaydeder; değişmediyse onları commit etme. Sonra `ci_v10_check.py` + `python Tools/ci_place_check.py` ("toplam 0 sorun" olmalı).
- **Denge:** `ci_balance_dump.py` → `python Tools/ci_balance.py`. Zorluk çarpanları `CIGameSettings.h` ile
  `Tools/ci_balance.py` `DIFFICULTY` tablosunda birlikte güncellenmeli.
- **Çeviri:** Yeni Türkçe metin → `Tools/ColdInfernoUretici/loc_table.py` içine (TR, EN, ES, DE) satırı → betiği
  çalıştır → `CILocTable.inl` yeniden üretilir (LF satır sonu).
- **Paket:** `RunUAT.bat BuildCookRun ... -clientconfig=Shipping ... -archivedirectory=<proje>/Packaged`, ~3 dk.
- **Git kimliği:** Depoda kimlik ayarlı değil; commit `-c user.name=... -c user.email=...` ile atılıyor, global
  ayar değiştirilmiyor.

## Açık işler

- Kampanya zorluğu: düşmanlar artık duvarların çevresinden dolaşıyor, Bölüm 4-10 elle oynanıp denenmeli.
- Bölüm 4, 5, 7, 8, 9: kopuk balkon merdivenleri yol ağına bağlanmalı.
- Oyun içi deneme: keçi seri atışının zorluğu, Kabus'ta 950 hızın hissi, artık uyanık doğan dalgaların zorluğu,
  MAP_08 / MAP_09 pusuları.
