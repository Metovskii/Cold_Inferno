# Cold Inferno

Unreal Engine 5 ve Paper2D ile yapılan, Doom ve Boltgun tarzı bir boomer shooter. Oyuncu, iblislerin istila ettiği turkuaz-mavi bir gotik dünyada ilerler.

Bölüm tasarım belgesi (E1M1: Pas Katedrali): <https://claude.ai/artifact/5sg7nLpkYE9jdw8UNBFwGz>

## Projeyi açmak

`Doomlike.uproject` dosyasını Unreal Engine 5 ile aç. Proje Blueprint tabanlıdır; derleme gerekmez. `Intermediate`, `Saved` ve `DerivedDataCache` klasörleri depoda yoktur, editör ilk açılışta yeniden oluşturur.

## Klasörler

| Klasör | İçerik |
| --- | --- |
| `Content/Doomlike/` | Oyunun Unreal asset'leri: Blueprint'ler, flipbook'lar, haritalar, materyaller, dokular |
| `Config/` | Proje ayarları |
| `SourceArt/Sprites/` | Paper2D'ye aktarılacak ham sprite sheet'ler. `Mavi/` asıl set, `Kirmizi/` ilk sürüm, `Onizleme/` sadece önizleme |
| `Scripts/Unreal/` | `pas_katedrali_graybox.py`: E1M1 bölümünü editörde kutularla kuran Python scripti |
| `Tools/SpriteUretici/` | Sprite'ları üreten Python kodu (Pillow gerekir) |
| `Docs/KURULUM.md` | Sprite'ları Paper2D'ye aktarma ve graybox'ı çalıştırma adımları |

## Düşmanlar (SourceArt)

| Düşman | Kare boyutu | Animasyonlar |
| --- | --- | --- |
| Kültist | 32 × 48 | Yürüme 4, saldırı 3, hasar 1, ölüm 4 |
| Koşucu İblis | 32 × 48 | Yürüme 4, saldırı 3, hasar 1, ölüm 4 |
| Pas Devi | 48 × 64 | Yürüme 4, ezme 3, hasar 1, ölüm 4 |
| Pas Rahibi (boss) | 48 × 64 | Süzülme 4, çağırma 2, ışın 2, hasar 1, ölüm 4 |
