# Cold Inferno

Unreal Engine 5.3 ve Paper2D ile yapılan, Doom ve Boltgun tarzı bir boomer shooter. Oyuncu, iblislerin istila ettiği turkuaz-mavi bir gotik dünyada ilerler.

Bölüm tasarım belgesi (E1M1: Pas Katedrali): `Docs/E1M1_Pas_Katedrali.md` (canlı sürüm: <https://claude.ai/artifact/5sg7nLpkYE9jdw8UNBFwGz>)

## Projeyi açmak

Proje artık bir C++ modülü içeriyor. İlk açılışta Visual Studio 2022 ("Game development with C++") ile derlenmesi gerekir. Adımlar `Docs/COLD_INFERNO_KURULUM.md` dosyasında. `Binaries`, `Intermediate`, `Saved` ve `DerivedDataCache` klasörleri depoda yoktur; editör bunları yeniden oluşturur.

## Klasörler

| Klasör | İçerik |
| --- | --- |
| `Content/Doomlike/` | Oyunun Unreal asset'leri: Blueprint'ler, flipbook'lar, haritalar, materyaller, dokular |
| `Content/ColdInferno/` | Kurulum scriptinin içe aktardığı dokular, sesler, materyaller ve `MAP_MainMenu` |
| `Source/Doomlike/` | C++: silah sistemi, can/zırh, pickup'lar, mermi, HUD, ana menü, pause, ayarlar, düşman sesleri |
| `Config/` | Proje ayarları |
| `SourceArt/ColdInferno/` | Ham PNG dokular ve WAV sesler (Unreal'a aktarılmadan önceki hali) |
| `SourceArt/Sprites/` | Düşman sprite sheet'leri. `Mavi/` asıl set, `Kirmizi/` ilk sürüm, `Onizleme/` sadece önizleme |
| `Scripts/Unreal/` | `cold_inferno_setup.py` (asset kurulumu) ve `pas_katedrali_graybox.py` (E1M1 graybox) |
| `Tools/` | Sprite, doku ve sesleri yeniden üreten Python araçları |
| `Docs/` | Bölüm tasarım belgesi, kurulum rehberleri |

## Kontroller

Sol tık ateş, 1-5 silah seçimi, fare tekerleği silah değiştirme, Esc/P pause menüsü (editörde P).
