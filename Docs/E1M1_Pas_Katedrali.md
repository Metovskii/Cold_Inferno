# Bölüm Tasarımı: Pas Katedrali (E1M1)

Canlı belge: <https://claude.ai/artifact/5sg7nLpkYE9jdw8UNBFwGz>

## Özet ve tasarım hedefleri

Pas Katedrali, Cold Inferno'nun ilk bölümü: 6–8 dakikalık ilk oynanışta oyuncuya tüm temel sistemleri tanıtıp sonda bir mini-boss ile sınar. Ton, gotik-endüstriyel bir savaş katedrali; düşmanlar kalabalık, çatışmalar hızlı, oyuncu ağır zırhlı bir savaşçı. Tüm isim ve tasarımlar özgündür.

**Hedefler**

1. **Öğret:** Hareket, nişan, zırh, can, ability ve anahtar-kapı mantığını yazı göstermeden, mekânla öğret.
2. **Hissettir:** Oyuncu ilk 30 saniyede güçlü hissetsin; zayıf düşman kalabalığını biçmek Boltgun hissinin özü.
3. **Döndür:** Bölüm, anahtarı aldıktan sonra açılan bir kısayolla başlangıç bölgesine geri bağlansın (loop). Böylece küçük bir alan büyük hissettirir.
4. **Ödüllendir:** Keşfeden oyuncu 3 gizli alanla ödüllensin.
5. **Sına:** Final arenası, öğretilen her şeyi bir arada kullanmayı gerektirsin.

**Hedef süre:** İlk oynanış 6–8 dakika, hızlı oynayan için 3 dakika civarı.

## Bölüm haritası

![Pas Katedrali bölüm haritası](img/E1M1_harita.png)

Yol önce yukarı ve sağa, Çan Kulesi'ne çıkar. Anahtar alınınca kesik çizgili kısayol Avlu'ya iner ve kırmızı kapı Ana Nef'e açılır; oradan Sunak ve çıkış gelir.

## Oda oda akış

| # | Alan | Ne olur | Ne öğretir |
| --- | --- | --- | --- |
| 1 | İniş Rampası | Oyuncu çıkarma gemisinden iner. Uzakta bariyer arkasında 3 kültist görünür, oyuncuyu fark etmezler. | Hareket ve nişan; ilk ölümler kolay ve tatmin edici. |
| 2 | Avlu | Yerde 6 kültist, balkonda 2 tüfekçi. Ortada bir zırh paketi var, almak için açığa çıkmak gerekir. | Dikey nişan, zırhın değeri, risk-ödül. |
| 3 | Dökümhane Koridoru | Dar ve sıcak koridor. Patlayan varillerle dolu, koşucular iki yandan gelir. Sonunda tek başına bir ağır zırhlı bekler. | Kalabalığı çevreyle yok etme, hızlı düşmana tepki, ağır düşmanı güvenli ortamda tanıma. |
| 4 | Çan Kulesi | Spiral rampayla yukarı çıkılır. Tepedeki kırmızı anahtar alınınca ışıklar söner ve pusu başlar. Pusudan sonra Avlu'ya geri inen kısayol açılır. | Dikey hareket, pusu, ability kullanımı. |
| 5 | Ana Nef | Kırmızı kapıyla açılan büyük arena. Üç dalga çatışma, son dalgada tüm düşman tipleri birlikte gelir. | Hedef önceliği ve kaynak yönetimi. |
| 6 | Sunak | Mini-boss Pas Rahibi. Ölünce sunağın arkasındaki çıkış kapısı açılır. | Boss kalıplarını okuma; sonra bölüm bitişi. |

**Görüş hattı:** Çan Kulesi'nin tepesi oyuncunun ilk adımdan itibaren görülebilir; oyuncu nereye gideceğini harita olmadan bilir.

**Kısayol döngüsü:** 1 → 2 → 3 → 4 yolu bir kez yürünür. Anahtar alındıktan sonra 4'ten Avlu'ya kısayol açılır, oyuncu Avlu'dan geçip Ana Nef'in kırmızı kapısına gider. Geri dönüşte Avlu'ya 3–4 yeni kültist eklemek, boş yürümeyi önler.

## Düşman ve karşılaşma tasarımı

| Arketip | Rolü | Oyuncuyu neye zorlar | İlk göründüğü yer |
| --- | --- | --- | --- |
| Kültist | Yem; yavaş, az canlı, yakın saldırı | Hiçbir şeye: güç hissi verir | 1 – İniş Rampası |
| Tüfekçi | Uzaktan ateş, yüksekte durur | Siper almaya ve yukarı nişan almaya | 2 – Avlu |
| Koşucu (Koşucu İblis) | Çok hızlı yakın saldırı | Geri çekilip hareket etmeye | 3 – Dökümhane Koridoru |
| Ağır zırhlı (Pas Devi) | Yavaş, çok dayanıklı, güçlü saldırı | Hedef önceliğine ve güçlü silah kullanmaya | 3 – koridorun sonunda, tek başına |
| Pas Rahibi (mini-boss) | Diğerlerini çağırır, alan saldırısı yapar | Önce çağrılanları mı, rahibi mi öldüreceğine karar vermeye | 6 – Sunak |

**Tanıtım kuralı:** Her yeni düşman ilk kez güvenli bir ortamda, tek başına ya da zayıf düşmanlarla görünür. Bir sonraki karşılaşmada başka tiplerle karışır.

**Ana Nef dalgaları**

1. **Dalga 1:** 10 kültist + 2 tüfekçi. Isınma.
2. **Dalga 2:** 4 koşucu + 6 kültist, iki yandan aynı anda.
3. **Dalga 3:** 2 ağır zırhlı + 2 tüfekçi + 8 kültist. Arenanın ortasında can ve zırh belirir.

**Tempo:** Yoğun çatışmalar arasında 20–40 saniyelik sakin anlar olsun.

**Pas Rahibi kalıpları:** Alan patlaması (kaçınılır), düşman çağırma (2 kültist + 1 koşucu) ve uzun hazırlıklı ışın saldırısı (siper gerektirir). Canı yarıya inince saldırılar hızlanır.

## Kaynak ekonomisi

| Alan | Can | Zırh | Mermi | Yerleşim mantığı |
| --- | --- | --- | --- | --- |
| 1 – İniş Rampası | – | – | 1 küçük | Oyuncu tam kaynakla başlar. |
| 2 – Avlu | 1 küçük | 1 orta (ortada, açıkta) | 2 küçük | Zırhı almak risk ister. |
| 3 – Dökümhane Koridoru | 2 küçük | – | 1 büyük (ağır zırhlıdan önce) | Ağır düşman için hazırlan. |
| 4 – Çan Kulesi | 1 büyük (pusudan sonra) | 1 küçük | 2 küçük | Pusu sonrası toparlanma. |
| 5 – Ana Nef | 2 küçük + dalga 3'te 1 büyük | 1 büyük (dalga 3) | 3 küçük + 1 büyük | Dalga aralarında kenarlarda, son dalgada ortada. |
| 6 – Sunak | 2 küçük (kenarlarda) | – | 2 küçük | Boss çağrıları öldürülünce kaynak bırakır. |

**Kontrol:** Oyuncu Ana Nef'e girdiğinde canının ortalama %60–80 arasında olması hedeflenir.

## Gizli alanlar

| Gizli alan | Yer | İpucu | Ödül |
| --- | --- | --- | --- |
| Çatlak Duvar | Dökümhane Koridoru, yan duvar | Farklı renkte çatlak doku; arkasından buhar sesi | Büyük zırh |
| Çatı Çıkıntısı | Avlu, balkonun üstü | Kısayoldan inerken çatıda bir mermi kutusu görülür; sandıklardan zıplanarak çıkılır | Mermi + ability şarjı |
| Org Boruları | Sunak, org borularının arkası | Borulardan biri farklı çalar; ateş edince açılır | Maksimum canı kalıcı artıran eşya |

## Atmosfer ve ses

- **Renk dili:** Turkuaz/camgöbeği ışık = ilerlenecek yol. Yeşil = düşman bölgesi. Kırmızı = anahtar ve kilitli kapı.
- **Landmark:** Dev çan her yerden görülür; anahtar alınınca çalar.
- **Düşman sesleri:** Her düşmanın görünmeden önce duyulan ayrı bir sesi var.
- **Müzik:** Keşifte ortam döngüsü, çatışmada çatışma döngüsü otomatik devreye girer.

## Unreal'da kurulum

`Scripts/Unreal/pas_katedrali_graybox.py` bölümü kutularla kurar; `Scripts/Unreal/cold_inferno_setup.py` graybox'a pickup, silah, dekor ve turkuaz dokuları ekler. Ayrıntılar: `Docs/COLD_INFERNO_KURULUM.md`.

## Playtest soruları

- [ ] Hiç kayboldun mu? Nerede?
- [ ] Hangi düşman en sinir bozucuydu, neden?
- [ ] Ana Nef'e girdiğinde canın ne kadardı?
- [ ] Kısayolu fark ettin mi?
- [ ] Kaç gizli alan buldun?
- [ ] Pas Rahibi'nin saldırılarını okuyabildin mi?
