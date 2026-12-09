# Pas Katedrali: sprite'lar ve graybox kurulumu

## Dosyalar

| Dosya | İçerik | Kare boyutu |
| --- | --- | --- |
| `kultist_sheet.png` | Satır 1 yürüme (4), satır 2 saldırı (3), satır 3 hasar (1), satır 4 ölüm (4) | 32 × 48 |
| `pickup_sheet.png` | Can, zırh, mermi, kırmızı anahtar | 24 × 24 |
| `patlama_sheet.png` | Patlama, 6 kare | 48 × 48 |
| `kosucu_iblis_sheet.png` | Yürüme (4), saldırı (3), hasar (1), ölüm (4) | 32 × 48 |
| `pas_devi_sheet.png` | Yürüme (4), ezme (3), hasar (1), ölüm (4) | 48 × 64 |
| `pas_rahibi_sheet.png` | Süzülme (4), çağırma (2), ışın (2), hasar (1), ölüm (4) | 48 × 64 |
| `yesil_ates_topu_sheet.png` | Pas Rahibi'nin mermisi, 4 kare döngü | 16 × 16 |
| `pas_katedrali_graybox.py` | Bölümü Unreal'da kuran script | – |

## Mavi tema

Karakter sheet'lerinin mavi-mor-koyu yeşil sürümleri `SourceArt/Sprites/Mavi/` klasöründe; kare düzeni ve boyutlar aynı. `SourceArt/Sprites/Onizleme/Mavi/okunabilirlik_testi.png` her karakteri üç turkuaz zemin üzerinde gösterir. Graybox scripti artık turkuaz zemin/duvar materyalleri ve camgöbeği ışıklar kullanıyor; kırmızı anahtar/kapılar ve altın gizli duvarlar sıcak kaldı ki öne çıksın.

## Sprite'ları Paper2D'ye almak

1. PNG'leri Content Browser'a sürükle (örneğin `Content/PasKatedrali/Sprites`).
2. Her dokuya sağ tıkla → **Sprite Actions → Apply Paper2D Texture Settings**. Bu, filtrelemeyi kapatır; pikseller bulanıklaşmaz.
3. Dokuya sağ tıkla → **Sprite Actions → Extract Sprites**. **Sprite Extract Mode: Grid** seç ve hücre boyutunu yukarıdaki tabloya göre gir (kültist için 32 × 48).
4. Aynı animasyonun karelerini seç → sağ tık → **Create Flipbook**. Önerilen hızlar: yürüme 8 fps, saldırı 10 fps, ölüm 8 fps (döngü kapalı), patlama 14 fps (döngü kapalı).
5. Sprite'ın oyuncuya hep dönük durması için düşman Blueprint'inde flipbook bileşenini her karede kameraya döndür (yalnızca Yaw ekseninde). Doom/Boltgun tarzı "billboard" bu.

**Pivot:** Kültist kareleri ayaklar en alt piksellerde olacak şekilde çizildi. Extract sonrası pivotu **Bottom Center** yap ki düşman zemine otursun.

## Graybox'ı kurmak

1. **Edit → Plugins** menüsünde **Python Editor Script Plugin** ve **Editor Scripting Utilities**'i aç, editörü yeniden başlat.
2. **File → New Level → Basic** ile boş bir test level'ı aç.
3. **Tools → Execute Python Script...** ile `pas_katedrali_graybox.py` dosyasını seç.

Script şunları kurar: 6 alan, koridorlar, kısayol döngüsü, 3 gizli oda, 61 düşman spawn noktası, 28 pickup noktası, 7 tetikleyici, kapılar, ışıklar, PlayerStart ve NavMesh. Her şey Outliner'da **PasKatedrali** klasörüne gider. Script'i tekrar çalıştırırsan önceki kurulumu silip yeniden kurar. Tek bir Ctrl+Z tümünü geri alır.

**İsimlendirme:** Spawn noktaları `Spawn_<Tip>_<Alan>_<No>` (örnek: `Spawn_Kosucu_D2_5_AnaNef_03`), pickup'lar `Pickup_<Tip>_<Alan>_<No>`, tetikleyiciler `Trigger_...`, kapılar `Kapi_...` adını taşır. Kendi spawner'ın bu noktaları isim önekiyle bulup ilgili düşmanı doğurabilir. `D1`, `D2` ve `D3` ön ekleri Ana Nef dalgalarını gösterir.

**Sonra yapılacaklar:** Kapı kutularını kendi kapı Blueprint'inle değiştir, `Trigger_BolumSonu`'yu bölüm bitişi sistemine bağla ve viewport'ta **P** tuşuyla NavMesh'i kontrol et. Kırmızı silindirler patlayıcı varillerin yerini gösterir.
