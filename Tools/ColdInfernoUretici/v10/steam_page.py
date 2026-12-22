"""Store texts in the game's four languages -> Marketing/Steam/metin/*.txt, plus a local preview of the page.

    python steam_page.py      (after steam_assets.py and steam_media.py)

[h2], [list], [*], [b] are Steam's own formatting tags. A line "@name" marks where about/<name>.mp4 goes: in the txt it
becomes a note to insert the file with the editor's image tool, in the preview it plays.
"""
import html
import json
import os
import re

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "Marketing", "Steam")

T = {
    "english": dict(label="English", about="About This Game", req="System Requirements",
        short="A fast, brutal retro shooter in a kingdom frozen solid. Storm 10 gothic chapters with five weapons, freeze the horde and shatter it, tear new powers from fallen bosses, then break the Winter King's shield with everything you took.",
        body="""[h2]The kingdom fell silent. Then the ice awoke.[/h2]
Snow lies in the market square and nobody is left to buy anything. The dead walk the ramparts. On the throne sits the Winter King, and the cold comes from him. One hunter is still warm. That's you.

Cold Inferno is a single-player boomer shooter: fast feet, loud guns, pixel-art demons and arenas that lock behind you. Stand still and you freeze.
@arena
[h2]Five guns, no filler[/h2]
[list]
[*][b]Pistol[/b]: never jams, true at any range.
[*][b]Sawed-off[/b]: eight pellets. Get close, pull the trigger, turn to the next one.
[*][b]Machine gun[/b]: twelve rounds a second for when the whole wave is at the door.
[*][b]Plasma cannon[/b]: one orb, one burning crowd.
[*][b]Cryo cannon[/b]: freeze them first. Frozen enemies take half again as much damage, and they shatter.
[/list]
@weapons
[h2]Kill a boss, keep its power[/h2]
[list]
[*]Fell the [b]Cold Cardinal[/b] and Frost Nova freezes everything around you.
[*]Fell the [b]Snow Colossus[/b] and Avalanche Charge takes you straight through the crowd.
[*]Fell the [b]Shadow Priestess[/b] and Ice Meteor drops from the sky wherever you aim.
[/list]
You will need all three. Bullets do not get through the Winter King's shield.
@powers
[h2]Ten chapters, from the pit to the throne[/h2]
Fight through a frozen castle town, icy ramparts, bone catacombs, a black water cistern and a cathedral of shadows. Shades teleport behind you. Bombers run at you and burst. Rust Priests fill the room with homing orbs and call for help.
@bosses
[h2]Finishing is only the start[/h2]
[list]
[*][b]Endless Arena[/b]: waves without end, a boss every fifth wave, one record to beat per difficulty
[*]30 star goals: beat the clock, take no deaths, find every secret
[*]20 in-game achievements
[*]Hidden areas in the walls of the castle
[*]Three difficulties, from Easy to Nightmare, where enemies are faster and hit harder
[*]Checkpoints after every arena
[*]Rebindable keys, mouse and keyboard or gamepad; screen shake, damage flash and weapon sway can be turned down
[/list]"""),
    "turkish": dict(label="Türkçe", about="Bu Oyun Hakkında", req="Sistem Gereksinimleri",
        short="Buz tutmuş bir krallıkta geçen hızlı ve sert bir retro FPS. Beş silahla 10 gotik bölümü aş, sürüyü dondurup paramparça et, devirdiğin bosslardan yeni güçler kopar ve hepsiyle Kış Kralı'nın kalkanını kır.",
        body="""[h2]Krallık sustu. Sonra buz uyandı.[/h2]
Pazar yerinde kar var, alıcı yok. Surlarda ölüler yürüyor. Tahtta Kış Kralı oturuyor ve soğuk ondan geliyor. Geriye tek bir avcı kaldı: sen.

Cold Inferno tek kişilik bir boomer shooter. Hızlı ayaklar, gürültülü silahlar, piksel iblisler ve arkandan kilitlenen arenalar. Durursan donarsın.
@arena
[h2]Beş silah, hiçbiri fazlalık değil[/h2]
[list]
[*][b]Tabanca[/b]: Hiç tutukluk yapmaz, uzakta bile isabetlidir.
[*][b]Kesik Namlu[/b]: Sekiz saçma. Dibine gir, tetiği çek, bir sonrakine dön.
[*][b]Makineli[/b]: Dalga kapıya yığıldığında saniyede on iki mermi.
[*][b]Plazma Topu[/b]: Bir küre at, bütün kalabalık yansın.
[*][b]Kriyo Topu[/b]: Önce dondur. Donan düşman yarı yarıya fazla hasar alır ve paramparça olur.
[/list]
@weapons
[h2]Bossu devir, gücünü al[/h2]
[list]
[*][b]Soğuk Kardinal[/b] düşerse Buz Novası senin: çevrendeki her şeyi dondurur.
[*][b]Kar Kolosu[/b] düşerse Çığ Hücumu senin: kalabalığın içinden geçersin.
[*][b]Gölge Rahibe[/b] düşerse Buz Meteoru senin: nişan aldığın yere gökten iner.
[/list]
Üçüne de ihtiyacın olacak. Kış Kralı'nın kalkanını kurşun delmez.
@powers
[h2]Çukurdan tahta on bölüm[/h2]
Donmuş kale şehrini, buzlu surları, kemik mahzenlerini, kara su sarnıcını ve gölge katedralini aş. Gölgeler arkana ışınlanır. Bombacılar üstüne koşup patlar. Pas Rahipleri odayı güdümlü kürelerle doldurur ve yardım çağırır.
@bosses
[h2]Bitirmek yetmez[/h2]
[list]
[*][b]Sonsuz Arena[/b]: bitmeyen dalgalar, her beşincide bir boss, her zorluk için ayrı rekor
[*]30 yıldız görevi: süreyi yen, hiç ölme, her sırrı bul
[*]20 oyun içi başarım
[*]Kalenin duvarlarında gizli alanlar
[*]Kolay'dan Kabus'a üç zorluk. Kabus'ta düşmanlar daha hızlı ve daha sert
[*]Her arenadan sonra kontrol noktası
[*]Değiştirilebilir tuşlar, klavye ve fare ya da gamepad; ekran sarsıntısı, hasar parlaması ve silah sallanması kısılabilir
[/list]"""),
    "spanish": dict(label="Español", about="Acerca de este juego", req="Requisitos del sistema",
        short="Un shooter retro rápido y brutal en un reino congelado. Asalta 10 capítulos góticos con cinco armas, congela a la horda y hazla añicos, arranca nuevos poderes a los jefes caídos y rompe con ellos el escudo del Rey del Invierno.",
        body="""[h2]El reino enmudeció. Luego despertó el hielo.[/h2]
Hay nieve en la plaza del mercado y nadie que compre nada. Los muertos recorren las murallas. En el trono se sienta el Rey del Invierno, y el frío nace de él. Solo queda alguien con sangre caliente a la caza: tú.

Cold Inferno es un boomer shooter para un jugador: pies rápidos, armas ruidosas, demonios en pixel art y arenas que se cierran a tu espalda. Si te paras, te congelas.
@arena
[h2]Cinco armas, ninguna de relleno[/h2]
[list]
[*][b]Pistola[/b]: nunca se encasquilla y es certera a cualquier distancia.
[*][b]Recortada[/b]: ocho perdigones. Acércate, aprieta el gatillo y ve a por el siguiente.
[*][b]Ametralladora[/b]: doce balas por segundo para cuando toda la oleada está en la puerta.
[*][b]Cañón de plasma[/b]: una esfera, una multitud en llamas.
[*][b]Cañón criogénico[/b]: primero congela. Los enemigos congelados reciben un 50 % más de daño y se hacen añicos.
[/list]
@weapons
[h2]Mata al jefe, quédate su poder[/h2]
[list]
[*]Derriba al [b]Cardenal Gélido[/b] y la Nova de Hielo congelará todo a tu alrededor.
[*]Derriba al [b]Coloso de Nieve[/b] y la Carga de Alud te llevará a través de la multitud.
[*]Derriba a la [b]Sacerdotisa Sombría[/b] y el Meteoro de Hielo caerá donde apuntes.
[/list]
Necesitarás los tres. Las balas no atraviesan el escudo del Rey del Invierno.
@powers
[h2]Diez capítulos, del foso al trono[/h2]
Ábrete paso por una ciudad helada, murallas de hielo, catacumbas de hueso, una cisterna de agua negra y una catedral de sombras. Las Sombras se teletransportan a tu espalda. Los bombarderos corren hacia ti y estallan. Los Sacerdotes Óxido llenan la sala de esferas teledirigidas y piden refuerzos.
@bosses
[h2]Terminarlo es solo el principio[/h2]
[list]
[*][b]Arena sin fin[/b]: oleadas sin final, un jefe cada cinco y un récord por dificultad
[*]30 objetivos con estrella: gana al reloj, no mueras, encuentra cada secreto
[*]20 logros dentro del juego
[*]Zonas ocultas en los muros del castillo
[*]Tres dificultades, de Fácil a Pesadilla, donde los enemigos son más rápidos y pegan más fuerte
[*]Puntos de control tras cada arena
[*]Teclas configurables, ratón y teclado o mando; el temblor, el destello de daño y el balanceo del arma se pueden reducir
[/list]"""),
    "german": dict(label="Deutsch", about="Über dieses Spiel", req="Systemanforderungen",
        short="Ein schneller, brutaler Retro-Shooter in einem zu Eis erstarrten Königreich. Stürme 10 gotische Kapitel mit fünf Waffen, friere die Horde ein und zerschmettere sie, entreiße Bossen ihre Kräfte und brich damit den Schild des Winterkönigs.",
        body="""[h2]Das Königreich verstummte. Dann erwachte das Eis.[/h2]
Auf dem Marktplatz liegt Schnee, und niemand ist mehr da, der etwas kauft. Tote ziehen über die Wälle. Auf dem Thron sitzt der Winterkönig, und von ihm kommt die Kälte. Nur einer jagt noch: du.

Cold Inferno ist ein Boomer Shooter für einen Spieler: schnelle Füße, laute Waffen, Pixel-Art-Dämonen und Arenen, die sich hinter dir schließen. Wer stehen bleibt, erfriert.
@arena
[h2]Fünf Waffen, keine zu viel[/h2]
[list]
[*][b]Pistole[/b]: klemmt nie und trifft auf jede Entfernung.
[*][b]Abgesägte[/b]: acht Schrotkugeln. Nah ran, abdrücken, weiter zum Nächsten.
[*][b]Maschinengewehr[/b]: zwölf Schuss pro Sekunde, wenn die ganze Welle vor der Tür steht.
[*][b]Plasmakanone[/b]: eine Kugel, und die ganze Menge brennt.
[*][b]Kryokanone[/b]: erst einfrieren. Gefrorene Gegner nehmen 50 % mehr Schaden und zerspringen.
[/list]
@weapons
[h2]Töte den Boss, behalte seine Kraft[/h2]
[list]
[*]Fällt der [b]Kalte Kardinal[/b], friert deine Frostnova alles um dich herum ein.
[*]Fällt der [b]Schneekoloss[/b], trägt dich der Lawinenansturm mitten durch die Menge.
[*]Fällt die [b]Schattenpriesterin[/b], stürzt der Eismeteor dorthin, wohin du zielst.
[/list]
Du brauchst alle drei. Kugeln durchdringen den Schild des Winterkönigs nicht.
@powers
[h2]Zehn Kapitel, von der Grube bis zum Thron[/h2]
Kämpfe dich durch eine gefrorene Burgstadt, vereiste Wälle, Knochenkatakomben, eine Schwarzwasserzisterne und eine Schattenkathedrale. Schatten teleportieren sich hinter dich. Bomber rennen auf dich zu und platzen. Rostpriester füllen den Raum mit zielsuchenden Kugeln und rufen Verstärkung.
@bosses
[h2]Durchspielen ist erst der Anfang[/h2]
[list]
[*][b]Endlose Arena[/b]: Wellen ohne Ende, jede fünfte mit Boss, ein Rekord pro Schwierigkeitsgrad
[*]30 Sternziele: schlag die Uhr, stirb kein einziges Mal, finde jedes Geheimnis
[*]20 Erfolge im Spiel
[*]Verborgene Bereiche in den Mauern der Burg
[*]Drei Schwierigkeitsgrade von Leicht bis Albtraum, wo Gegner schneller sind und härter zuschlagen
[*]Kontrollpunkte nach jeder Arena
[*]Frei belegbare Tasten, Maus und Tastatur oder Gamepad; Bildschirmwackeln, Schadensblitz und Waffenschwanken lassen sich verringern
[/list]"""),
}
TAGS = ["Boomer Shooter", "FPS", "Retro", "Fast-Paced", "Gothic", "Dark Fantasy", "Action", "Shooter", "Pixel Graphics", "Gore", "Demons",
        "Old School", "Arena Shooter", "First-Person", "Singleplayer", "Atmospheric", "3D", "Difficult", "Violent", "Indie"]
SPECS = [("OS", "Windows 10 64-bit", "Windows 11 64-bit"), ("Processor", "Intel Core i5-8400 / AMD Ryzen 5 2600", "Intel Core i5-11400 / AMD Ryzen 5 5600"),
         ("Memory", "8 GB RAM", "16 GB RAM"), ("Graphics", "NVIDIA GTX 1060 6 GB / AMD RX 580 8 GB", "NVIDIA RTX 3060 / AMD RX 6600 XT"),
         ("DirectX", "Version 12", "Version 12"), ("Storage", "2 GB available space", "2 GB available space")]


def main():
    os.makedirs(OUT + "/metin", exist_ok=True)
    for lang, t in T.items():
        assert len(t["short"]) <= 300, (lang, len(t["short"]))
        body = re.sub(r"^@(\w+)$", r"<<< about/\1.mp4 dosyasını buraya ekle, bu satırı sil >>>", t["body"], flags=re.M)
        with open(f"{OUT}/metin/{lang}.txt", "w", encoding="utf8") as f:
            f.write(f"=== SHORT DESCRIPTION ({len(t['short'])} karakter) ===\n{t['short']}\n\n=== ABOUT THIS GAME ===\n{body}\n")
        print(lang, len(t["short"]))
    shots = sorted(os.listdir(OUT + "/ekran_goruntuleri"))
    pages = {}
    for lang, t in T.items():
        b = html.escape(t["body"], quote=False)
        b = re.sub(r"^@(\w+)$", r'<video src="about/\1.mp4" autoplay muted loop playsinline></video>', b, flags=re.M)
        b = re.sub(r"\[(/?)(h2|b)\]", r"<\1\2>", b)
        b = re.sub(r"\[\*\](.*)", r"<li>\1</li>", b).replace("[list]", "<ul>").replace("[/list]", "</ul>")
        b = "".join(x if x.startswith("<") and not x.startswith("<b>") else f"<p>{x}</p>" for x in b.split("\n") if x.strip())
        pages[lang] = dict(label=t["label"], short=t["short"], about=t["about"], req=t["req"], body=b)
    rows = "".join(f"<tr><th>{a}</th><td>{b}</td><td>{c}</td></tr>" for a, b, c in SPECS)
    media = '<button data-v="trailer/ColdInferno_Trailer_1080p.mp4"><img src="trailer/kucuk_resim_1920x1080.jpg" alt="Trailer"><i>▶</i></button>'
    media += "".join(f'<button data-i="ekran_goruntuleri/{s}"><img src="ekran_goruntuleri/{s}" alt=""></button>' for s in shots)
    doc = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Cold Inferno mağaza önizlemesi</title>
<style>*{box-sizing:border-box}body{margin:0;background:linear-gradient(#050b1800 400px,#050b18 800px) no-repeat,#050b18 url(magaza/page_background_1438x810.png) top center no-repeat;color:#b9c9dc;font:15px/1.6 "Segoe UI",Arial,sans-serif}
main{max-width:972px;margin:auto;padding:20px 16px 80px}header{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:22px}header span{margin-right:auto;color:#7f93ab}
button{font:inherit;cursor:pointer;border:0;color:inherit;background:none}header button{padding:6px 12px;background:#12233c}header button.on{background:#2f7fc4;color:#fff}button:focus-visible{outline:2px solid #9fe0ff}
h1{font-size:30px;color:#fff;margin:0 0 12px;font-weight:600}.top{display:grid;grid-template-columns:minmax(0,1fr) 324px;gap:16px;background:#0008;padding:0}.view{aspect-ratio:16/9;background:#000}.view>*{width:100%;height:100%;display:block;object-fit:contain}
.strip{display:flex;gap:6px;overflow-x:auto;padding:8px 0}.strip button{flex:0 0 118px;height:67px;position:relative;padding:0;opacity:.65}.strip button.on,.strip button:hover{opacity:1;outline:2px solid #cfeaff;outline-offset:-2px}.strip img{width:100%;height:100%;object-fit:cover}.strip i{position:absolute;inset:0;display:grid;place-items:center;font-size:24px;color:#fff}
aside{padding:0 12px 12px 0}aside img{width:100%;display:block}aside p{margin:12px 0}dl{display:grid;grid-template-columns:96px 1fr;margin:0 0 12px;font-size:13px}dt{color:#7f93ab}dd{margin:0}.tags{display:flex;flex-wrap:wrap;gap:4px}.tags span{background:#17314f;color:#8fd0ff;padding:1px 8px;font-size:12px}
section{max-width:640px;margin-top:40px}section>h3,h2{color:#fff;font-weight:600}section>h3{border-bottom:1px solid #2b4666;padding-bottom:6px;font-size:16px}h2{font-size:22px;margin:32px 0 8px}video{max-width:100%}section video{width:100%;aspect-ratio:1170/658;background:#0b1830;margin:12px 0;display:block}li{margin:4px 0}table{border-collapse:collapse;width:100%;font-size:13px}th{color:#7f93ab;text-align:left;font-weight:400}th,td{padding:5px 8px 5px 0;vertical-align:top}
@media(max-width:820px){.top{grid-template-columns:minmax(0,1fr)}aside{padding:0 12px 12px}}</style>
<main><header><span>Yerel önizleme. Gerçek mağaza sayfası değildir.</span></header><h1>Cold Inferno</h1><div class="top"><div><div class="view"></div><div class="strip">MEDIA</div></div>
<aside><img src="magaza/header_capsule_920x430.png" alt="Cold Inferno"><p id="short"></p><dl><dt>Developer</dt><dd>Eye Bridge Studios</dd><dt>Publisher</dt><dd>Eye Bridge Studios</dd></dl><div class="tags">TAGS</div></aside></div>
<section><h3 id="about"></h3><div id="body"></div></section><section><h3 id="req"></h3><table><tr><th></th><th>Minimum</th><th>Recommended</th></tr>ROWS</table></section></main>
<script>const P=PAGES,$=s=>document.querySelector(s),H=$('header');function lang(k){for(const i of['short','about','req'])$('#'+i).textContent=P[k][i];$('#body').innerHTML=P[k].body;H.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.k==k))}
for(const k in P){const b=document.createElement('button');b.textContent=P[k].label;b.dataset.k=k;b.onclick=()=>lang(k);H.append(b)}lang('turkish');
const S=document.querySelectorAll('.strip button');S.forEach(b=>b.onclick=()=>{S.forEach(x=>x.classList.toggle('on',x==b));$('.view').innerHTML=b.dataset.v?`<video src="${b.dataset.v}" controls autoplay muted></video>`:`<img src="${b.dataset.i}" alt="">`});S[0].click()</script></html>"""
    doc = doc.replace("MEDIA", media).replace("TAGS", "".join(f"<span>{x}</span>" for x in TAGS)).replace("ROWS", rows).replace("PAGES", json.dumps(pages, ensure_ascii=False))
    open(OUT + "/onizleme.html", "w", encoding="utf8").write(doc)


if __name__ == "__main__":
    main()
