# -*- coding: utf-8 -*-
"""Cold Inferno translations: Turkish source text -> English, Spanish, German.
Run this file to regenerate Source/Doomlike/CILocTable.inl (strings are matched exactly, format
specifiers like %d / %s / {0} must stay in the same order)."""
import os

T = [
    # ---- menus
    ("YENİ OYUN", "NEW GAME", "NUEVA PARTIDA", "NEUES SPIEL"),
    ("BÖLÜM SEÇ", "SELECT CHAPTER", "ELEGIR CAPÍTULO", "KAPITEL WÄHLEN"),
    ("AYARLAR", "SETTINGS", "AJUSTES", "EINSTELLUNGEN"),
    ("ÇIKIŞ", "QUIT", "SALIR", "BEENDEN"),
    ("GERİ", "BACK", "VOLVER", "ZURÜCK"),
    ("UYGULA", "APPLY", "APLICAR", "ÜBERNEHMEN"),
    ("ZORLUK: {0}", "DIFFICULTY: {0}", "DIFICULTAD: {0}", "SCHWIERIGKEIT: {0}"),
    ("DİL: {0}", "LANGUAGE: {0}", "IDIOMA: {0}", "SPRACHE: {0}"),
    ("Dil / Language", "Language", "Idioma", "Sprache"),
    ("KOLAY", "EASY", "FÁCIL", "LEICHT"),
    ("NORMAL", "NORMAL", "NORMAL", "NORMAL"),
    ("KABUS", "NIGHTMARE", "PESADILLA", "ALBTRAUM"),
    ("Düşmanlar daha az vurur, ikmal bol.", "Enemies hit softer, supplies are plentiful.", "Los enemigos golpean menos y hay muchos suministros.", "Gegner treffen schwächer, Nachschub ist reichlich."),
    ("Dengeli: tasarlandığı gibi.", "Balanced: as designed.", "Equilibrado: tal como se diseñó.", "Ausgewogen: wie vorgesehen."),
    ("Düşmanlar sert ve dayanıklı, ikmal kıt.", "Enemies are tough and hit hard, supplies are scarce.", "Enemigos duros y resistentes, pocos suministros.", "Gegner sind hart und zäh, Nachschub ist knapp."),
    ("EN İYİ SÜRELER", "BEST TIMES", "MEJORES TIEMPOS", "BESTZEITEN"),
    ("Henüz kayıt yok.\nKaleyi fethet!", "No records yet.\nConquer the castle!", "Aún no hay récords.\n¡Conquista el castillo!", "Noch keine Rekorde.\nErobere die Burg!"),
    ("%d.  %s   %s   %-6s  Leş:%d  Gizli:%d/%d", "%d.  %s   %s   %-6s  Kills:%d  Secrets:%d/%d", "%d.  %s   %s   %-6s  Bajas:%d  Secretos:%d/%d", "%d.  %s   %s   %-6s  Kills:%d  Geheim:%d/%d"),
    ("10 bölüm  ·  4 boss  ·  3 yetenek  ·  v0.9", "10 chapters  ·  4 bosses  ·  3 abilities  ·  v0.9", "10 capítulos  ·  4 jefes  ·  3 habilidades  ·  v0.9", "10 Kapitel  ·  4 Bosse  ·  3 Fähigkeiten  ·  v0.9"),
    ("Kalenin karlı surlarında buz cehennemi bekliyor...", "An icy hell awaits on the castle's snowy walls...", "Un infierno helado aguarda en las murallas nevadas...", "Auf den verschneiten Mauern wartet eine eisige Hölle..."),
    ("BÖLÜMLER", "CHAPTERS", "CAPÍTULOS", "KAPITEL"),
    ("Bir bölüm seç. Silahlar ve yetenekler o noktaya göre verilir.", "Pick a chapter. Weapons and abilities are given to match it.", "Elige un capítulo. Las armas y habilidades se ajustan a él.", "Wähle ein Kapitel. Waffen und Fähigkeiten werden passend vergeben."),
    ("DURAKLATILDI", "PAUSED", "PAUSA", "PAUSIERT"),
    ("DEVAM ET", "RESUME", "CONTINUAR", "FORTSETZEN"),
    ("ANA MENÜ", "MAIN MENU", "MENÚ PRINCIPAL", "HAUPTMENÜ"),
    ("MASAÜSTÜNE ÇIK", "QUIT TO DESKTOP", "SALIR AL ESCRITORIO", "ZUM DESKTOP"),
    # ---- chapters
    ("1 · Buzlu Çukur", "1 · Icy Pit", "1 · Foso Helado", "1 · Eisgrube"),
    ("2 · Kale Salonu", "2 · Castle Hall", "2 · Salón del Castillo", "2 · Burghalle"),
    ("3 · İç Kule", "3 · Inner Tower", "3 · Torre Interior", "3 · Innerer Turm"),
    ("4 · Kale Şehri", "4 · Castle Town", "4 · Ciudad del Castillo", "4 · Burgstadt"),
    ("5 · Donmuş Surlar", "5 · Frozen Ramparts", "5 · Murallas Heladas", "5 · Gefrorene Wälle"),
    ("6 · Kraliyet Meydanı", "6 · Royal Square", "6 · Plaza Real", "6 · Königsplatz"),
    ("7 · Kemik Mahzenleri", "7 · Bone Catacombs", "7 · Catacumbas de Hueso", "7 · Knochenkatakomben"),
    ("8 · Kara Su Sarnıcı", "8 · Black Water Cistern", "8 · Cisterna de Agua Negra", "8 · Schwarzwasserzisterne"),
    ("9 · Gölge Katedrali", "9 · Shadow Cathedral", "9 · Catedral de las Sombras", "9 · Schattenkathedrale"),
    ("10 · Kış Kralının Tahtı", "10 · Throne of the Winter King", "10 · Trono del Rey del Invierno", "10 · Thron des Winterkönigs"),
    # ---- settings
    ("Ana ses", "Master volume", "Volumen general", "Gesamtlautstärke"),
    ("Efektler", "Effects", "Efectos", "Effekte"),
    ("Fare hassasiyeti", "Mouse sensitivity", "Sensibilidad del ratón", "Mausempfindlichkeit"),
    ("Görüş açısı (FOV)", "Field of view (FOV)", "Campo de visión (FOV)", "Sichtfeld (FOV)"),
    ("Çözünürlük", "Resolution", "Resolución", "Auflösung"),
    ("Ekran modu", "Window mode", "Modo de pantalla", "Anzeigemodus"),
    ("Grafik kalitesi", "Graphics quality", "Calidad gráfica", "Grafikqualität"),
    ("Dikey senkron (VSync)", "Vertical sync (VSync)", "Sincronización vertical (VSync)", "Vertikale Synchronisation (VSync)"),
    ("Tam ekran", "Fullscreen", "Pantalla completa", "Vollbild"),
    ("Çerçevesiz pencere", "Borderless window", "Ventana sin bordes", "Randloses Fenster"),
    ("Pencere", "Windowed", "Ventana", "Fenster"),
    ("Düşük", "Low", "Baja", "Niedrig"),
    ("Orta", "Medium", "Media", "Mittel"),
    ("Yüksek", "High", "Alta", "Hoch"),
    ("Epik", "Epic", "Épica", "Episch"),
    ("Ayarlar kaydedildi", "Settings saved", "Ajustes guardados", "Einstellungen gespeichert"),
    # ---- HUD
    ("CAN %d", "HP %d", "VIDA %d", "LP %d"),
    ("ZIRH %d", "ARMOR %d", "ARMADURA %d", "RÜSTUNG %d"),
    ("ÖLDÜN", "YOU DIED", "HAS MUERTO", "DU BIST TOT"),
    ("   [KALKAN: Q · F · R]", "   [SHIELD: Q · F · R]", "   [ESCUDO: Q · F · R]", "   [SCHILD: Q · F · R]"),
    ("Kullan", "Use", "Usar", "Benutzen"),
    ("Kapıyı aç", "Open the door", "Abrir la puerta", "Tür öffnen"),
    ("Rün taşına dokun", "Touch the rune stone", "Tocar la piedra rúnica", "Runenstein berühren"),
    ("Tabanca", "Pistol", "Pistola", "Pistole"),
    ("Kesik Namlu", "Sawed-off", "Recortada", "Abgesägte"),
    ("Makineli", "Machine gun", "Ametralladora", "Maschinengewehr"),
    ("Plazma Topu", "Plasma cannon", "Cañón de plasma", "Plasmakanone"),
    ("Kriyo Topu", "Cryo cannon", "Cañón criogénico", "Kryokanone"),
    # ---- waves / arena
    ("DALGA %d / %d", "WAVE %d / %d", "OLEADA %d / %d", "WELLE %d / %d"),
    ("DALGA %d TEMİZLENDİ  ·  İkmal geldi", "WAVE %d CLEARED  ·  Supplies arrived", "OLEADA %d SUPERADA  ·  Llegan suministros", "WELLE %d GESCHAFFT  ·  Nachschub ist da"),
    ("KALAN DÜŞMAN: %d", "ENEMIES LEFT: %d", "ENEMIGOS RESTANTES: %d", "VERBLEIBENDE GEGNER: %d"),
    ("KALAN DÜŞMAN: %d  ·  sana doğru geliyorlar", "ENEMIES LEFT: %d  ·  they are coming for you", "ENEMIGOS RESTANTES: %d  ·  vienen a por ti", "VERBLEIBENDE GEGNER: %d  ·  sie kommen auf dich zu"),
    ("%s UYANDI!", "%s AWAKENS!", "¡%s DESPIERTA!", "%s ERWACHT!"),
    ("ARENA TEMİZLENDİ!", "ARENA CLEARED!", "¡ARENA DESPEJADA!", "ARENA GESÄUBERT!"),
    ("Bir portal açıldı!", "A portal has opened!", "¡Se ha abierto un portal!", "Ein Portal hat sich geöffnet!"),
    ("Portal açıldı!", "Portal opened!", "¡Portal abierto!", "Portal geöffnet!"),
    ("GİZLİ ALAN BULUNDU!  %d / %d", "SECRET FOUND!  %d / %d", "¡SECRETO ENCONTRADO!  %d / %d", "GEHEIMNIS GEFUNDEN!  %d / %d"),
    ("Tüm yetenekler açıldı (test)", "All abilities unlocked (test)", "Todas las habilidades desbloqueadas (prueba)", "Alle Fähigkeiten freigeschaltet (Test)"),
    # ---- abilities
    ("BUZ NOVASI", "FROST NOVA", "NOVA DE HIELO", "FROSTNOVA"),
    ("ÇIĞ HÜCUMU", "AVALANCHE CHARGE", "CARGA DE ALUD", "LAWINENANSTURM"),
    ("BUZ METEORU", "ICE METEOR", "METEORO DE HIELO", "EISMETEOR"),
    ("BUZ NOVASI!", "FROST NOVA!", "¡NOVA DE HIELO!", "FROSTNOVA!"),
    ("%s hazır değil  ·  %d sn", "%s not ready  ·  %d s", "%s no está lista  ·  %d s", "%s nicht bereit  ·  %d s"),
    ("%s HAZIR  [%s]", "%s READY  [%s]", "%s LISTA  [%s]", "%s BEREIT  [%s]"),
    ("YENİ YETENEK:  BUZ NOVASI  [Q]  ·  Çevrendeki her şeyi dondurur", "NEW ABILITY:  FROST NOVA  [Q]  ·  Freezes everything around you",
     "NUEVA HABILIDAD:  NOVA DE HIELO  [Q]  ·  Congela todo a tu alrededor", "NEUE FÄHIGKEIT:  FROSTNOVA  [Q]  ·  Friert alles um dich herum ein"),
    ("YENİ YETENEK:  ÇIĞ HÜCUMU  [F]  ·  İleri atıl, yolundakileri ez", "NEW ABILITY:  AVALANCHE CHARGE  [F]  ·  Dash forward and crush what's in your way",
     "NUEVA HABILIDAD:  CARGA DE ALUD  [F]  ·  Lánzate hacia delante y aplasta lo que haya", "NEUE FÄHIGKEIT:  LAWINENANSTURM  [F]  ·  Stürme vor und zermalme alles im Weg"),
    ("YENİ YETENEK:  BUZ METEORU  [R]  ·  Nişan aldığın yere meteor düşer", "NEW ABILITY:  ICE METEOR  [R]  ·  A meteor falls where you aim",
     "NUEVA HABILIDAD:  METEORO DE HIELO  [R]  ·  Cae un meteoro donde apuntas", "NEUE FÄHIGKEIT:  EISMETEOR  [R]  ·  Ein Meteor fällt, wohin du zielst"),
    # ---- bosses
    ("SOĞUK KARDİNAL", "THE COLD CARDINAL", "EL CARDENAL GÉLIDO", "DER KALTE KARDINAL"),
    ("KAR KOLOSU", "THE SNOW COLOSSUS", "EL COLOSO DE NIEVE", "DER SCHNEEKOLOSS"),
    ("GÖLGE RAHİBE", "THE SHADOW PRIESTESS", "LA SACERDOTISA SOMBRÍA", "DIE SCHATTENPRIESTERIN"),
    ("KIŞ KRALI", "THE WINTER KING", "EL REY DEL INVIERNO", "DER WINTERKÖNIG"),
    ("%s ÖFKELENDİ!", "%s IS ENRAGED!", "¡%s SE ENFURECE!", "%s WIRD RASEND!"),
    ("%s YOK EDİLDİ!", "%s DESTROYED!", "¡%s DESTRUIDO!", "%s VERNICHTET!"),
    ("%s KALKANINI KALDIRDI!  Sadece yetenekler kırar:  Q · F · R", "%s RAISES A SHIELD!  Only abilities break it:  Q · F · R",
     "¡%s ALZA UN ESCUDO!  Solo las habilidades lo rompen:  Q · F · R", "%s HEBT EINEN SCHILD!  Nur Fähigkeiten brechen ihn:  Q · F · R"),
    ("KALKAN KIRILDI!  Şimdi vur!", "SHIELD BROKEN!  Strike now!", "¡ESCUDO ROTO!  ¡Ataca ya!", "SCHILD GEBROCHEN!  Jetzt zuschlagen!"),
    ("KALKAN!  Silahlar işlemiyor  ·  yetenek kullan:  Q · F · R", "SHIELD!  Weapons don't work  ·  use an ability:  Q · F · R",
     "¡ESCUDO!  Las armas no sirven  ·  usa una habilidad:  Q · F · R", "SCHILD!  Waffen wirken nicht  ·  nutze eine Fähigkeit:  Q · F · R"),
    # ---- pickups
    ("İksir alındı", "Potion picked up", "Poción recogida", "Trank aufgenommen"),
    ("Büyük iksir alındı", "Big potion picked up", "Poción grande recogida", "Großer Trank aufgenommen"),
    ("Zırh alındı", "Armor picked up", "Armadura recogida", "Rüstung aufgenommen"),
    ("Ağır zırh alındı", "Heavy armor picked up", "Armadura pesada recogida", "Schwere Rüstung aufgenommen"),
    ("Mermi kutusu alındı", "Box of bullets", "Caja de balas", "Munitionskiste"),
    ("Fişek kutusu alındı", "Box of shells", "Caja de cartuchos", "Schrotpatronen"),
    ("Enerji hücresi alındı", "Energy cells", "Células de energía", "Energiezellen"),
    ("Kesik namlu alındı!", "Sawed-off shotgun!", "¡Escopeta recortada!", "Abgesägte Schrotflinte!"),
    ("Makineli alındı!", "Machine gun!", "¡Ametralladora!", "Maschinengewehr!"),
    ("Plazma topu alındı!", "Plasma cannon!", "¡Cañón de plasma!", "Plasmakanone!"),
    ("Tabanca alındı", "Pistol picked up", "Pistola recogida", "Pistole aufgenommen"),
    ("Makineli şeridi alındı", "Ammo belt picked up", "Cinta de munición recogida", "Munitionsgurt aufgenommen"),
    ("Kriyo topu alındı! (5)  Dondur ve paramparça et.", "Cryo cannon! (5)  Freeze them and shatter them.", "¡Cañón criogénico! (5)  Congela y haz añicos.", "Kryokanone! (5)  Einfrieren und zerschmettern."),
    ("Kırmızı anahtar alındı!", "Red key!", "¡Llave roja!", "Roter Schlüssel!"),
    ("Mavi anahtar alındı!", "Blue key!", "¡Llave azul!", "Blauer Schlüssel!"),
    # ---- doors and secrets
    ("Kırmızı anahtar gerekli", "You need the red key", "Necesitas la llave roja", "Du brauchst den roten Schlüssel"),
    ("Mavi anahtar gerekli", "You need the blue key", "Necesitas la llave azul", "Du brauchst den blauen Schlüssel"),
    ("Kırmızı kapı açıldı", "Red door opened", "Puerta roja abierta", "Rote Tür geöffnet"),
    ("Mavi kapı açıldı", "Blue door opened", "Puerta azul abierta", "Blaue Tür geöffnet"),
    ("Uzakta bir taş kapı kayarak açıldı...", "Far away, a stone door slides open...", "A lo lejos, una puerta de piedra se abre...", "In der Ferne gleitet eine Steintür auf..."),
    ("Bir rün yandı...  %d / %d", "A rune lights up...  %d / %d", "Una runa se enciende...  %d / %d", "Eine Rune leuchtet auf...  %d / %d"),
    ("Uzakta bir şey gıcırdadı...", "Something creaked in the distance...", "Algo crujió a lo lejos...", "In der Ferne knarrt etwas..."),
    # ---- end screen
    ("ZAFER!", "VICTORY!", "¡VICTORIA!", "SIEG!"),
    ("Kış Kralı düştü. Kale senin.", "The Winter King has fallen. The castle is yours.", "El Rey del Invierno ha caído. El castillo es tuyo.", "Der Winterkönig ist gefallen. Die Burg gehört dir."),
    ("Buz cehennemi bir kurban daha aldı...", "The frozen hell has claimed another victim...", "El infierno helado se cobró otra víctima...", "Die eisige Hölle hat ein weiteres Opfer gefordert..."),
    ("Süre  %02d:%02d", "Time  %02d:%02d", "Tiempo  %02d:%02d", "Zeit  %02d:%02d"),
    ("Öldürülen düşman  %d", "Enemies killed  %d", "Enemigos abatidos  %d", "Getötete Gegner  %d"),
    ("Ölüm  %d", "Deaths  %d", "Muertes  %d", "Tode  %d"),
    ("Gizli alan  %d / %d", "Secrets  %d / %d", "Secretos  %d / %d", "Geheimnisse  %d / %d"),
    ("Zorluk  {0}", "Difficulty  {0}", "Dificultad  {0}", "Schwierigkeit  {0}"),
    ("Tüm gizli alanlar", "All secrets", "Todos los secretos", "Alle Geheimnisse"),
    ("Hiç ölmeden", "No deaths", "Sin morir", "Ohne Tod"),
    ("20 dk altı", "Under 20 min", "Menos de 20 min", "Unter 20 Min."),
    ("YENİ REKOR!", "NEW RECORD!", "¡NUEVO RÉCORD!", "NEUER REKORD!"),
    ("En iyi sürelerde %d. sıra", "#%d among the best times", "Puesto %d en los mejores tiempos", "Platz %d der Bestzeiten"),
    ("En iyi 5'e giremedi", "Not in the top 5", "No entró en el top 5", "Nicht unter den Top 5"),
    ("TEKRAR OYNA", "PLAY AGAIN", "JUGAR DE NUEVO", "NOCHMAL SPIELEN"),
    ("TEKRAR BAŞLA", "TRY AGAIN", "REINTENTAR", "NOCHMAL VERSUCHEN"),
    ("ANA MENÜYE DÖN", "BACK TO MAIN MENU", "VOLVER AL MENÚ", "ZURÜCK ZUM MENÜ"),
    # ---- map 1-3 (MAP_Arena)
    ("ARENA TEMİZLENDİ! Sunaktaki portala gir.", "ARENA CLEARED! Enter the portal on the altar.", "¡ARENA DESPEJADA! Entra en el portal del altar.", "ARENA GESÄUBERT! Betritt das Portal auf dem Altar."),
    ("KALENİN GİRİŞ SALONU", "THE CASTLE'S ENTRANCE HALL", "EL SALÓN DE ENTRADA DEL CASTILLO", "DIE EINGANGSHALLE DER BURG"),
    ("Salon temizlendi! Portal İç Kule'ye açıldı.", "Hall cleared! The portal leads to the Inner Tower.", "¡Salón despejado! El portal lleva a la Torre Interior.", "Halle gesäubert! Das Portal führt zum Inneren Turm."),
    ("İÇ KULE  ·  Zirvede Soğuk Kardinal bekliyor", "INNER TOWER  ·  The Cold Cardinal waits at the top", "TORRE INTERIOR  ·  El Cardenal Gélido espera en la cima", "INNERER TURM  ·  Oben wartet der Kalte Kardinal"),
    ("KALE SALONU TEMİZLENDİ! Tahtın önündeki portala gir.", "CASTLE HALL CLEARED! Enter the portal in front of the throne.", "¡SALÓN DESPEJADO! Entra en el portal frente al trono.", "BURGHALLE GESÄUBERT! Betritt das Portal vor dem Thron."),
    ("KULE ÇEVRESİ TEMİZ! Rampadan yukarı.", "TOWER BASE CLEAR! Up the ramp.", "¡BASE DE LA TORRE DESPEJADA! Sube por la rampa.", "TURMFUSS FREI! Die Rampe hinauf."),
    ("İKİNCİ KAT TEMİZ! Mavi kapıyı aç.", "SECOND FLOOR CLEAR! Open the blue door.", "¡SEGUNDO PISO DESPEJADO! Abre la puerta azul.", "ZWEITER STOCK FREI! Öffne die blaue Tür."),
    ("ÜÇÜNCÜ KAT TEMİZ! Kırmızı kapı zirveye çıkıyor.", "THIRD FLOOR CLEAR! The red door leads to the top.", "¡TERCER PISO DESPEJADO! La puerta roja lleva a la cima.", "DRITTER STOCK FREI! Die rote Tür führt nach oben."),
    ("SOĞUK KARDİNAL DÜŞTÜ!", "THE COLD CARDINAL HAS FALLEN!", "¡EL CARDENAL GÉLIDO HA CAÍDO!", "DER KALTE KARDINAL IST GEFALLEN!"),
    ("SOĞUK KARDİNAL DÜŞTÜ!  Buz Novası'nı al [Q], sonra portala gir.", "THE COLD CARDINAL HAS FALLEN!  Take Frost Nova [Q], then enter the portal.",
     "¡EL CARDENAL GÉLIDO HA CAÍDO!  Toma la Nova de Hielo [Q] y entra en el portal.", "DER KALTE KARDINAL IST GEFALLEN!  Nimm die Frostnova [Q] und betritt das Portal."),
    ("İKİNCİ KAT", "SECOND FLOOR", "SEGUNDO PISO", "ZWEITER STOCK"),
    ("ÜÇÜNCÜ KAT", "THIRD FLOOR", "TERCER PISO", "DRITTER STOCK"),
    ("ZIRVE  ·  SOĞUK KARDİNAL", "THE SUMMIT  ·  THE COLD CARDINAL", "LA CIMA  ·  EL CARDENAL GÉLIDO", "DER GIPFEL  ·  DER KALTE KARDINAL"),
    # ---- map 4
    ("Batı surunda bir kapı açıldı...  12 saniye!", "A door opened in the west wall...  12 seconds!", "Se abrió una puerta en la muralla oeste...  ¡12 segundos!", "In der Westmauer öffnete sich eine Tür...  12 Sekunden!"),
    ("Şehir temizlendi! Portal surlara açılıyor.", "Town cleared! The portal leads to the ramparts.", "¡Ciudad despejada! El portal lleva a las murallas.", "Stadt gesäubert! Das Portal führt zu den Wällen."),
    ("PAZAR TEMİZLENDİ! Kapı açıldı.", "MARKET CLEARED! The gate is open.", "¡MERCADO DESPEJADO! La puerta está abierta.", "MARKT GESÄUBERT! Das Tor ist offen."),
    ("SOKAKLAR TEMİZLENDİ! Kilise kapısı açıldı.", "STREETS CLEARED! The church gate is open.", "¡CALLES DESPEJADAS! La puerta de la iglesia está abierta.", "GASSEN GESÄUBERT! Das Kirchentor ist offen."),
    ("KİLİSE AVLUSU TEMİZLENDİ!", "CHURCHYARD CLEARED!", "¡PATIO DE LA IGLESIA DESPEJADO!", "KIRCHHOF GESÄUBERT!"),
    ("DAR SOKAKLAR", "NARROW STREETS", "CALLES ESTRECHAS", "ENGE GASSEN"),
    ("KİLİSE AVLUSU", "CHURCHYARD", "PATIO DE LA IGLESIA", "KIRCHHOF"),
    # ---- map 5
    ("Köprünün altında bir kapı açıldı...", "A door opened under the bridge...", "Se abrió una puerta bajo el puente...", "Unter der Brücke öffnete sich eine Tür..."),
    ("İki rün de yandı! Doğu surunun altındaki kasa açıldı.", "Both runes are lit! The vault under the east wall is open.", "¡Ambas runas encendidas! La cámara bajo la muralla este está abierta.", "Beide Runen leuchten! Das Gewölbe unter der Ostmauer ist offen."),
    ("Kale avlusu düştü! Portal meydana açılıyor.", "The keep has fallen! The portal leads to the square.", "¡La fortaleza ha caído! El portal lleva a la plaza.", "Die Feste ist gefallen! Das Portal führt zum Platz."),
    ("SURLAR TEMİZLENDİ! İç kapı açıldı.", "RAMPARTS CLEARED! The inner gate is open.", "¡MURALLAS DESPEJADAS! La puerta interior está abierta.", "WÄLLE GESÄUBERT! Das innere Tor ist offen."),
    ("İÇ AVLU DÜŞTÜ!", "THE INNER YARD HAS FALLEN!", "¡EL PATIO INTERIOR HA CAÍDO!", "DER INNENHOF IST GEFALLEN!"),
    ("İÇ AVLU", "INNER YARD", "PATIO INTERIOR", "INNENHOF"),
    # ---- map 6
    ("Saray balkonunda bir loca açıldı...  10 saniye!", "A loggia opened on the palace balcony...  10 seconds!", "Se abrió una logia en el balcón del palacio...  ¡10 segundos!", "Auf dem Palastbalkon öffnete sich eine Loggia...  10 Sekunden!"),
    ("KAR KOLOSU YIKILDI! Portal mahzenlere iniyor.", "THE SNOW COLOSSUS HAS FALLEN! The portal leads down to the catacombs.", "¡EL COLOSO DE NIEVE HA CAÍDO! El portal baja a las catacumbas.", "DER SCHNEEKOLOSS IST GEFALLEN! Das Portal führt in die Katakomben."),
    ("KAR KOLOSU YIKILDI!", "THE SNOW COLOSSUS HAS FALLEN!", "¡EL COLOSO DE NIEVE HA CAÍDO!", "DER SCHNEEKOLOSS IST GEFALLEN!"),
    # ---- map 7
    ("Üç rün yandı! Lahit odası açıldı.", "Three runes lit! The sarcophagus chamber is open.", "¡Tres runas encendidas! La cámara del sarcófago está abierta.", "Drei Runen leuchten! Die Sarkophagkammer ist offen."),
    ("Mezar odası sustu. Portal sarnıca iniyor.", "The burial chamber falls silent. The portal leads to the cistern.", "La cámara funeraria calla. El portal baja a la cisterna.", "Die Grabkammer verstummt. Das Portal führt zur Zisterne."),
    ("KEMİKLİK TEMİZLENDİ! Kapı açıldı.", "OSSUARY CLEARED! The gate is open.", "¡OSARIO DESPEJADO! La puerta está abierta.", "BEINHAUS GESÄUBERT! Das Tor ist offen."),
    ("KRİPTA TEMİZLENDİ! Güneydeki kapı açıldı.", "CRYPT CLEARED! The southern gate is open.", "¡CRIPTA DESPEJADA! La puerta sur está abierta.", "KRYPTA GESÄUBERT! Das südliche Tor ist offen."),
    ("GÖMÜ ODASI SUSTU!", "THE BURIAL CHAMBER FALLS SILENT!", "¡LA CÁMARA FUNERARIA CALLA!", "DIE GRABKAMMER VERSTUMMT!"),
    ("KEMİKLİK  ·  Gölgelere dikkat: yanına ışınlanırlar!", "OSSUARY  ·  Beware the Shades: they teleport next to you!", "OSARIO  ·  Cuidado con las Sombras: ¡se teletransportan a tu lado!", "BEINHAUS  ·  Vorsicht vor den Schatten: sie teleportieren sich neben dich!"),
    ("KRİPTA", "CRYPT", "CRIPTA", "KRYPTA"),
    ("GÖMÜ ODASI", "BURIAL CHAMBER", "CÁMARA FUNERARIA", "GRABKAMMER"),
    # ---- map 8
    ("Su seviyesinde bir ızgara kalktı...", "A grate rose at water level...", "Se levantó una reja al nivel del agua...", "Auf Wasserhöhe hob sich ein Gitter..."),
    ("Sarnıç durgunlaştı. Portal katedrale açılıyor.", "The cistern is still. The portal leads to the cathedral.", "La cisterna está en calma. El portal lleva a la catedral.", "Die Zisterne ist still. Das Portal führt zur Kathedrale."),
    ("SARNIÇ TEMİZLENDİ!", "CISTERN CLEARED!", "¡CISTERNA DESPEJADA!", "ZISTERNE GESÄUBERT!"),
    # ---- map 9
    ("Kuzey nefte yerde bir kapak açıldı...", "A hatch opened in the floor of the north aisle...", "Se abrió una trampilla en el suelo de la nave norte...", "Im Boden des Nordschiffs öffnete sich eine Luke..."),
    ("GÖLGE RAHİBE YOK OLDU! Portal Kış Kralı'nın tahtına açılıyor.", "THE SHADOW PRIESTESS IS GONE! The portal leads to the Winter King's throne.",
     "¡LA SACERDOTISA SOMBRÍA HA DESAPARECIDO! El portal lleva al trono del Rey del Invierno.", "DIE SCHATTENPRIESTERIN IST VERGANGEN! Das Portal führt zum Thron des Winterkönigs."),
    ("GÖLGE RAHİBE YOK OLDU!", "THE SHADOW PRIESTESS IS GONE!", "¡LA SACERDOTISA SOMBRÍA HA DESAPARECIDO!", "DIE SCHATTENPRIESTERIN IST VERGANGEN!"),
    # ---- map 10
    ("Yol açık. Devam!", "The road is clear. Keep going!", "El camino está despejado. ¡Sigue!", "Der Weg ist frei. Weiter!"),
    ("Kanyon temiz.", "The canyon is clear.", "El cañón está despejado.", "Die Schlucht ist frei."),
    ("Taht salonunun kapısı önünde.", "At the gate of the throne hall.", "Ante la puerta de la sala del trono.", "Vor dem Tor des Thronsaals."),
    ("KANYON YOLU", "CANYON ROAD", "CAMINO DEL CAÑÓN", "SCHLUCHTWEG"),
    ("BUZ GEÇİDİ", "ICE PASS", "PASO DE HIELO", "EISPASS"),
    ("TAHTIN EŞİĞİ", "THRESHOLD OF THE THRONE", "UMBRAL DEL TRONO", "SCHWELLE DES THRONS"),
    ("Kanyonda bir buz kapı eridi...  15 saniye!", "An ice door melted in the canyon...  15 seconds!", "Una puerta de hielo se derritió en el cañón...  ¡15 segundos!", "In der Schlucht schmolz eine Eistür...  15 Sekunden!"),
    ("KIŞ KRALI DÜŞTÜ!  Kale senin.", "THE WINTER KING HAS FALLEN!  The castle is yours.", "¡EL REY DEL INVIERNO HA CAÍDO!  El castillo es tuyo.", "DER WINTERKÖNIG IST GEFALLEN!  Die Burg gehört dir."),
    ("KIŞ KRALI DÜŞTÜ!", "THE WINTER KING HAS FALLEN!", "¡EL REY DEL INVIERNO HA CAÍDO!", "DER WINTERKÖNIG IST GEFALLEN!"),
    ("KIŞ KRALININ TAHTI  ·  Yeteneklerin hazır olsun!", "THRONE OF THE WINTER KING  ·  Have your abilities ready!", "TRONO DEL REY DEL INVIERNO  ·  ¡Ten tus habilidades listas!", "THRON DES WINTERKÖNIGS  ·  Halte deine Fähigkeiten bereit!"),
]


def cpp_escape(s):
    out = []
    for c in s:
        if c == '"':
            out.append('\\"')
        elif c == '\\':
            out.append('\\\\')
        elif c == '\n':
            out.append('\\n')
        elif ord(c) < 128:
            out.append(c)
        else:
            out.append('\\u%04X' % ord(c))
    return ''.join(out)


def build():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "..", "..", "Source", "Doomlike", "CILocTable.inl")
    keys = set()
    with open(path, "w", encoding="utf-8") as f:
        f.write("// Generated by Tools/ColdInfernoUretici/loc_table.py - do not edit by hand.\n")
        for row in T:
            assert len(row) == 4, row
            assert row[0] not in keys, row[0]
            keys.add(row[0])
            for col in row[1:]:
                assert sorted(c for c in col if c in "%{") == sorted(c for c in row[0] if c in "%{"), row
            f.write("{ " + ", ".join(f'TEXT("{cpp_escape(c)}")' for c in row) + " },\n")
    print(len(T), "entries ->", os.path.normpath(path))


if __name__ == "__main__":
    build()
