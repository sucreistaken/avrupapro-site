#!/usr/bin/env python3
"""Build the D3 AvrupaPRO mockup site on the U.S. Web Design System (USWDS 3.14) into ../mockups-v3/d3/.

All facts come from avrupapro.com (../data/content.md, content-extra.md): packages and prices (shown in EUR by the
owner's decision), the FAQ, the about page, the webinar and the sample job ads.
Run: npm run build   (compiles theme.scss into build/uswds.css, then runs this script)
"""
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(ROOT, '..', 'mockups-v3', 'd3'))
USWDS = os.path.join(ROOT, 'node_modules', '@uswds', 'uswds', 'dist')
SITE = 'https://avrupapro.com/'
DE_PATH = open(os.path.join(ROOT, '..', 'mockups-v3', 'img', 'germany.txt')).read().strip()


def eur(n):
    return f'{n:,}'.replace(',', '.') + ' €'


def tr_lower(s):
    return s.replace('I', 'ı').replace('İ', 'i').lower()


def tr_title(s):
    return ' '.join(w[:1].replace('i', 'İ').replace('ı', 'I').upper() + w[1:] for w in s.split(' '))


# ---------------------------------------------------------------- map projection
# germany.txt is a simplified outline whose projection is unknown; a linear fit from Germany's extreme points
# (lon 5.87-15.04, lat 47.27-55.06) to the outline's bounding box places cities within a few pixels.
VB = (362, 216, 223, 294)
CITY = {'Hamburg': (53.55, 9.99), 'Frankfurt am Main': (50.11, 8.68), 'Münih': (48.14, 11.58), 'Düsseldorf': (51.23, 6.78), 'Stuttgart': (48.78, 9.18),
        'Köln': (50.94, 6.96), 'Dortmund': (51.51, 7.47), 'Hannover': (52.37, 9.73), 'Leipzig': (51.34, 12.37)}


def xy(city):
    la, lo = CITY[city]
    return 373.8 + (lo - 5.87) / 9.17 * 198.6, 227.9 + (55.06 - la) / 7.79 * 270.2


def pct(city):
    x, y = xy(city)
    return (x - VB[0]) / VB[2] * 100, (y - VB[1]) / VB[3] * 100


import math  # noqa: E402

EU_PATH = open(os.path.join(ROOT, '..', 'mockups-v3', 'img', 'europe-base.txt')).read().strip()
TR_PATH = ''.join(re.findall(r'M[^M]*', EU_PATH)[42:44])  # Anatolia + Thrace in europe-base.txt


MAPS_DIR = os.path.join(ROOT, 'maps')
MAPS = {n: json.load(open(os.path.join(MAPS_DIR, n + '.json'))) for n in ['journey', 'jobs']}
CITY_MAP = {f[5:-5]: json.load(open(os.path.join(MAPS_DIR, f))) for f in os.listdir(MAPS_DIR) if f.startswith('city-') and f.endswith('.json')}
MAP_ATTR = '<p class="ap-sm__attr">© OpenStreetMap katkıda bulunanlar · OpenMapTiles · OpenFreeMap</p>'


def merc_xy(la, lo):
    """Same outline projection as germany.txt/europe-base.txt (Mercator y, fitted on Germany's extreme points)."""
    m = lambda phi: math.log(math.tan(math.pi / 4 + math.radians(phi) / 2))
    k = 270.2 / (m(55.06) - m(47.27))
    return 373.8 + (lo - 5.87) / 9.17 * 198.6, 227.9 + (m(55.06) - m(la)) * k


def journey_card(p):
    """TR > DE journey on a real map. Live MapLibre (OpenFreeMap) where the host allows it; otherwise a pre-rendered
    OpenStreetMap image of the same view with the route, the plane and a following camera animated on top."""
    m = MAPS['journey']
    arc = m['pts']['arc']
    d = 'M' + ' L'.join(f'{x},{y}' for x, y in arc)
    ax, ay = m['pts']['ankara']
    caps = ''.join(f'<div class="ap-jm__cap{" is-on" if i == 0 else ""}" data-asset="{i}"><p class="ap-jm__k">Adım {i + 1} / {len(STEPS)}</p><h3>{t}</h3><p>{d_}</p></div>'
                   for i, (_, t, _, d_) in enumerate(STEPS))
    dots = ''.join(f'<button type="button" class="ap-jm__dot{" is-on" if i == 0 else ""}" data-go="{i}" aria-label="Adım {i + 1}: {t}"></button>' for i, (_, t, _, _) in enumerate(STEPS))
    cities = ''.join(f'<circle class="ap-sm__city" cx="{m["pts"][j["slug"]][0]}" cy="{m["pts"][j["slug"]][1]}" r="6"/>' for j in JOBS)
    return f'''<div class="ap-jm" data-jmap>
  <div class="ap-jm__map" data-glwrap><div class="ap-gl" data-gl="journey"></div>
    <div class="ap-sm ap-gl-fallback" data-static="journey"><div class="ap-sm__cam" data-cam style="width:{m['w']}px;height:{m['h']}px">
      <img src="{p.a('maps/journey.webp')}" width="{m['w']}" height="{m['h']}" alt="Türkiye ile Almanya arasını gösteren Avrupa haritası" decoding="async">
      <svg class="ap-sm__ov" viewBox="0 0 {m['w']} {m['h']}" aria-hidden="true"><path class="ap-sm__route" d="{d}"/><path class="ap-sm__done" d="{d}" data-route/>
        <g class="ap-sm__cities" data-cities>{cities}</g>
        <g class="ap-sm__origin"><circle cx="{ax}" cy="{ay}" r="9"/><text x="{ax + 16}" y="{ay + 30}">Ankara ofisi</text></g>
        <g data-marker><circle class="ap-sm__plane" r="20"/><use href="{p.a('uswds-img/sprite.svg')}#flight" x="-13" y="-13" width="26" height="26"/></g></svg></div>{MAP_ATTR}</div></div>
  <div class="ap-jm__bar"><span class="ap-jm__ends">{TRF} Ankara</span><span class="ap-jm__dots">{dots}</span><span class="ap-jm__ends">Almanya {DEF}</span></div>
</div>'''


def de_svg(cls='', pin=None, label=''):
    dot = ''
    if pin:
        x, y = xy(pin)
        dot = f'<circle class="ap-pulse" cx="{x:.1f}" cy="{y:.1f}" r="9"/><circle class="ap-dot" cx="{x:.1f}" cy="{y:.1f}" r="4.5"/>'
    return f'<svg class="{cls}" viewBox="{" ".join(map(str, VB))}" role="img" aria-label="{label}"><path class="ap-de" d="{DE_PATH}"/>{dot}</svg>'


# ---------------------------------------------------------------- data (avrupapro.com only)
# Sample job ads from avrupapro.com/browse-jobs-list-layout-sample. rb = regulated per the avrupapro FAQ
# ("Sağlık (doktor, hemşire, fizyoterapist vb.) ..."); ergoterapist is counted under health ("vb.").
JOBS = [
    dict(slug='hemsire', t='Hemşire', ad_t='Hemşire (Gesundheits- und Krankenpfleger/in)', sector='Sağlık', rb=True, city='Hamburg', wage='20-26 €', type='Tam zamanlı', icon='local_hospital',
         ad='Hamburg’da faaliyet gösteren sağlık kurumları hemşire arıyor. Görevler: klinikte hasta bakımı, tedavi süreçlerinin takibi ve doktor ekibiyle koordineli çalışma.',
         img='img/hemsire.webp', video='hemsire'),
    dict(slug='fizyoterapist', t='Fizyoterapist', ad_t='Fizyoterapist', sector='Sağlık', rb=True, city='Stuttgart', wage='22-28 €', type='Tam zamanlı, klinik ve ev ziyaretleri', icon='accessibility_new',
         ad='Stuttgart’ta faaliyet gösteren bir rehabilitasyon ve terapi merkezi fizyoterapist arıyor. Çalışma klinikte ve gerektiğinde ev ziyaretlerinde.',
         img='img/v/fizyo-w.webp', video='fizyo'),
    dict(slug='ergoterapist', t='Ergoterapist', ad_t='Ergoterapist', sector='Sağlık', rb=True, city='Hannover', wage='21-26 €', type='Tam zamanlı, yarı zamanlı seçenekli', icon='clean_hands',
         ad='Hannover’da bir sağlık kuruluşu ergoterapist arıyor. Fiziksel, bilişsel ve duygusal gelişim ihtiyaçlarını değerlendirebilen adaylar tercih ediliyor.',
         img='img/ergoterapist.webp'),
    dict(slug='tir-soforu', t='Tır şoförü', ad_t='Tır Şoförü (Lkw-Fahrer / CE)', sector='Lojistik', rb=False, city='Frankfurt am Main', wage='18-24 €', type='Tam zamanlı, ulusal ve uluslararası taşımacılık', icon='directions',
         ad='Frankfurt merkezli bir nakliye firması CE sınıfı ehliyete sahip tır şoförleri arıyor. Ulusal ve uluslararası taşımacılıkta görev alacak, uzun yol tecrübesi olan profesyonel sürücüler tercih ediliyor.',
         req='Örnek ilandaki şart: CE sınıfı ehliyet.', img='img/sofor.webp', video='sofor'),
    dict(slug='depo-gorevlisi', t='Depo görevlisi', ad_t='Depo Görevlisi / Lojistik Personeli', sector='Lojistik', rb=False, city='Dortmund', wage='14,50-17 €', type='Tam zamanlı, vardiyalı', icon='store',
         ad='Dortmund’daki bir lojistik merkezinde çalışacak depo görevlisi aranıyor. Ürün kabul, stok yönetimi ve sevkiyat süreçlerinde görev alacak hızlı ve düzenli çalışanlar tercih ediliyor.',
         img='img/depo.webp'),
    dict(slug='elektrikci', t='Elektrikçi', ad_t='Elektrikçi (Enerji ve Bina Teknolojisi)', sector='Teknik/Üretim', rb=False, city='Münih', wage='23-28 €', type='Tam zamanlı', icon='electrical_services',
         ad='Münih’te enerji ve bina teknolojileri alanında çalışan bir firma deneyimli elektrikçi arıyor. Görevler: modern bina projelerinde enerji sistemlerinin kurulumu, bakımı ve arıza giderme.',
         img='img/elektrikci.webp', video='elektrikci'),
    dict(slug='fiber-optik-teknisyeni', t='Fiber optik teknisyeni', ad_t='Fiber Optik / FTTH Kablo Döşeme Teknisyeni', sector='Teknik/Üretim', rb=False, city='Leipzig', wage='20-25 €', type='Tam zamanlı, saha çalışması', icon='wifi',
         ad='Leipzig merkezli bir telekomünikasyon firması sahada çalışacak fiber optik / FTTH kablo döşeme teknisyeni arıyor. Görevler: şehir içi altyapı projelerinde fiber kablo çekimi, ek işlemleri ve ölçüm.',
         img='img/fiber.webp'),
    dict(slug='asci', t='Aşçı', ad_t='Aşçı / Chef de Partie', sector='Gastronomi', rb=False, city='Düsseldorf', wage='17-21 €', type='Tam zamanlı, vardiyalı', icon='restaurant',
         ad='Düsseldorf’ta hizmet veren bir otel ve restoran zinciri, mutfak ekibine deneyimli aşçı / Chef de Partie arıyor. Modern Avrupa mutfağına hâkim, ekip uyumuna önem veren, yaratıcı adaylar tercih ediliyor.',
         img='img/asci.webp', video='asci'),
    dict(slug='barista', t='Barista', ad_t='Barista', sector='Gastronomi', rb=False, city='Köln', wage='14-17 €', type='Tam zamanlı, kafe ve restoran', icon='local_cafe',
         ad='Köln’deki kafe ve restoranlar deneyimli barista arıyor. Müşteri memnuniyetine önem veren, kahve kültürünü seven adaylar tercih ediliyor.',
         img='img/barista.webp'),
]
JOB = {j['slug']: j for j in JOBS}
SECTORS = [('Sağlık', 'local_hospital'), ('Lojistik', 'directions'), ('Teknik/Üretim', 'construction'), ('Gastronomi', 'restaurant')]
HERO_JOBS = ['hemsire', 'tir-soforu', 'elektrikci', 'asci', 'fizyoterapist']
FEATURED = HERO_JOBS  # the five jobs that have their own photo and video

PKGS = [
    dict(k='yol', t='Kişiye özel yol haritası / göç mentörlüğü', p=100, icon='map', d='Ön analiz formu ve sana özel görüşme (Ankara ofisinde ya da online). Almanya’ya gitme stratejin ve yolculuğun temel bilgileri.'),
    dict(k='cv', t='CV ve motivasyon mektubu', p=150, icon='contact_page', d='Europass standartlarında Almanca CV, sana özel motivasyon mektubu ve işverenlere gönderilecek e-posta metni.'),
    dict(k='diploma', t='Diploma denkliği', p=600, icon='school', d=''),
    dict(k='nrb', t='Mesleki denklik (düzenlenmemiş meslek)', p=1000, icon='verified', d='Belgelerin hazırlanmasından başvuruya kadar her adımda rehberlik.', url='hizmetler/mesleki-denklik'),
    dict(k='rb', t='Mesleki denklik (düzenlenmiş meslek)', p=1200, icon='verified', d='Sağlık, hukuk, mühendislik, öğretmenlik gibi düzenlenmiş mesleklerde belgelerinin Almanya’da tanıtılması ve kabul ettirilmesi.', url='hizmetler/mesleki-denklik'),
    dict(k='firsat', t='Fırsat Kartı başvurusu', p=1000, icon='identification', d='Başvuru formunun doldurulması, gerekli belgelerin listesi ve başvuru için profesyonel destek.', url='hizmetler/firsat-karti'),
    dict(k='dil', t='Dil kursu vizesi', p=1500, icon='translate', d=''),
    dict(k='is', t='İşe yerleştirme', p=5500, icon='work', d='Profil analizi, Alman standartlarında CV ve ön yazı, başvuru yönetimi, mülakat koçluğu, sözleşme danışmanlığı.', url='hizmetler/ise-yerlestirme'),
]
PKG = {p['k']: p for p in PKGS}

FAQ = [
    ('ne-yapiyor', 'AvrupaPro tam olarak ne yapıyor?', 'Almanya’da çalışmak ya da yaşamak isteyenlere dört konuda destek veriyoruz: mesleki denklik, iş bulma (vasıflı işçi), vize başvurusu ve Alman standartlarında CV (Lebenslauf) hazırlama. Süreci uçtan uca planlıyor, resmi yazışmaları takip ediyoruz. İlk adım, Ankara ofisimizde ya da online yapılan ücretsiz ön görüşme.'),
    ('surec', 'Almanya’ya çalışmaya gitme süreci kaç aşamadan oluşuyor?', 'Tam yol beş aşamadan oluşur: ücretsiz göç analizi, mesleki denklik, CV ve iş başvuruları, vize dosyası ve Almanya’da işe başlama. Her aşama herkes için gerekmez: düzenlenmemiş bir meslekte denklik isteğe bağlı olabilir, Fırsat Kartı ile gidiyorsan iş teklifini Almanya’da ararsın. Hangi aşamaların sana uyduğunu ön görüşmede netleştiririz.'),
    ('denklik-zorunlu', 'Hangi mesleklerde denklik zorunlu?', 'Sağlık (doktor, hemşire, fizyoterapist vb.), eğitim (öğretmen, pedagog), hukuk (avukat, noter) ve imza yetkisi gerektiren mühendislik ya da mimarlık gibi düzenlenmiş mesleklerde denklik şart; bu mesleklerde denklik olmadan çalışamazsın. Düzenlenmemiş mesleklerde (örneğin tır şoförü, elektrikçi, aşçı) zorunlu değil, ama işe alımda büyük avantaj sağlar. Dikkat: Türk vatandaşı olarak meslek lisesi, kalfa ya da usta belgesiyle gidiyorsan resmî kaynaklara göre birçok vize türü için tam denklik yine de gerekiyor.'),
    ('denklik-suresi', 'Denklik süreci ne kadar sürer?', 'Resmî kurallara göre yetkili kurum, başvurunun ulaştığını ve eksik belge olup olmadığını en geç bir ay içinde bildirir. Belgeler tamamlandıktan sonra karar süresi üç aydır, kurum bunu gerekçe göstererek bir kez uzatabilir; resmî portal pratikte 3-4 ay diyor. Tercüme, eksik belge ve telafi tedbirleri süreyi uzatır; bu yüzden dosyanın ilk seferde eksiksiz ve doğru kuruma gitmesine odaklanıyoruz.'),
    ('denklik-turkiye', 'Denklik başvurusunu Türkiye’den yapabilir miyim?', 'Evet. Resmî kaynaklara göre denklik başvurusu hakkı vatandaşlık ve ikamet yerinden bağımsız, başvuru yurt dışından yapılabiliyor. AB dışı vatandaş olarak Almanya’da çalışmak istediğini (iş vizesi başvurusu ya da işverenle yazışma gibi) belgelemen gerekir. Bazı kurumlar yurt dışında yapılan tercümeleri kabul etmediği için çeviriden önce kuruma sormak gerekir.'),
    ('denklik-belgeler', 'Denklik başvurusu için hangi belgeler gerekir?', 'Genel liste: başvuru formu, kimlik ya da pasaport, tercümeli diploma ve ders içeriklerini gösteren transkript, Almanca tablo hâlinde özgeçmiş, tercümeli iş deneyimi belgeleri ve daha önce başvuru yapıp yapmadığına dair beyan. Sağlık gibi mesleklerde sağlık raporu, adli sicil ve Almanca belgesi de istenebilir. Nihai listeyi yetkili kurum belirler.'),
    ('almanca', 'Almanca bilmeden süreç başlatabilir miyim?', 'Evet. Ön değerlendirme, evrak toplama ve başvuru stratejisi için Almanca şart değil. Gereken seviye mesleğe ve vize yoluna göre değişir: Fırsat Kartı’nın puan yolunda en az A1 Almanca (ya da B2 İngilizce), hemşirelikte meslek izni için B2 isteniyor; tır şoförleri için resmî metinde belirli bir seviye yazmıyor. Hedefine göre dil planını birlikte çıkarırız.'),
    ('is-bulma', 'Almanya’da iş bulma hizmetiniz nasıl işliyor?', 'Profil analizi, Alman standartlarında CV ve ön yazı (Anschreiben), partner ağlarımız ve resmi portallar üzerinden aktif başvuru yönetimi, mülakat koçluğu, teklif ve sözleşme danışmanlığı. Amaç: güçlü bir dosya ve doğru pozisyon eşleşmesi. İşe yerleştirme paketi 5.500 €; yalnızca belgeye ihtiyacın varsa Europass standardında Almanca CV ve motivasyon mektubu 150 €.'),
    ('mavi-kart', 'Mavi Kart (Blue Card) veya Fırsat Kartı (Chancenkarte) için destek veriyor musunuz?', 'Evet. Uygunluk analizi (maaş eşiği, diploma, meslek kodu), belge listesi, başvuru stratejisi ve vize dosyası hazırlığı dahil rehberlik veriyoruz. Fırsat Kartı başvuru paketi 1.000 €. Mavi Kart için önce bir iş teklifi gerekir; bu aşama için işe yerleştirme paketi 5.500 €.'),
    ('firsat-mavi-fark', 'Fırsat Kartı ile Mavi Kart arasındaki fark ne?', 'Mavi Kart iş bulmuş üniversite mezunları içindir: en az altı aylık iş sözleşmesi ve 2026 için yıllık brüt 50.700 € maaş ister (darboğaz meslekleri ve yeni mezunlarda 45.934,20 €). Fırsat Kartı ise iş sözleşmesi olmadan Almanya’da iş aramak içindir: tam denklik ya da puan sisteminde en az 6 puan ve aylık 1.091 € geçim kanıtı ister. İlk aşamada en fazla bir yıl verilir, bu sürede haftada 20 saate kadar çalışabilirsin.'),
    ('vize', 'Vize başvurusunda tam olarak ne yapıyorsunuz?', 'Önce mesleğine ve hedefine uyan vize türünü belirleriz: iş teklifiyle çalışma vizesi, Mavi Kart, Fırsat Kartı ya da denklik eksiklerini Almanya’da tamamlamak için tanınma vizesi gibi. Ardından sana özel güncel evrak listesini çıkarır, formları doldurur, dosyayı sıralar, iDATA randevusunu planlar ve mülakat öncesi prova yaparız. Amaç: ret riskini doğuran basit hataları önlemek.'),
    ('ucretler', 'Ücretler ve taksitlendirme nasıl?', 'Paketler 100 € ile 5.500 € arasında: kişiye özel yol haritası 100 €, CV ve motivasyon mektubu 150 €, diploma denkliği 600 €, mesleki denklik 1.000 € (düzenlenmemiş meslek) ya da 1.200 € (düzenlenmiş meslek), Fırsat Kartı başvurusu 1.000 €, dil kursu vizesi 1.500 €, işe yerleştirme 5.500 €. Aşamaya göre bölünebilen planlar var. Net fiyatı ücretsiz ön görüşmeden sonra yazılı teklif olarak paylaşıyoruz.'),
    ('belgeler', 'Verdiğim belgeler ve bilgiler güvende mi?', 'Evet. KVKK uyumlu süreç yürütüyoruz. Belgelerin yalnızca hizmet sunumu için kullanılır, iznin olmadan üçüncü kişilerle paylaşılmaz ve güvenli biçimde saklanır.'),
    ('baslangic', 'Nereden başlamalıyım?', 'Ücretsiz ön değerlendirme randevusu al. Mesleğine, hedefine (iş, denklik ya da vize) ve zaman planına göre kişisel yol haritanı birlikte çıkaralım. Önce kendin bakmak istersen meslek sayfalarında mesleğine özel adımları, rehberlerde resmî kaynaklardan derlenmiş şartları bulursun; istersen ücretsiz webinara katılıp adımları canlı da dinleyebilirsin.'),
]
FQ = {f[0]: f for f in FAQ}

PILLARS = [
    ('people', 'Uzman kadro ile doğru yönlendirme', 'Ekiplerimiz mesleki denklik, iş bulma, vize ve CV hazırlama konusunda uzmanlaşmış danışmanlardan oluşur. Her danışan için kişisel yol haritası çıkarırız.'),
    ('folder_open', 'Avrupa standartlarında dosya hazırlığı', 'Alman kurumlarının istediği format ve standartlara uygun başvuru dosyası hazırlarız. Böylece ret ve gecikme riski azalır.'),
    ('verified', 'Denklik başvurusu yönetimi', 'Belgelerin toplanması, kontrolü, doğru kuruma yönlendirilmesi ve başvuru takibi. Tamamen sana özel bir süreç planıyla ilerleriz.'),
    ('work', 'İş bulma ve mülakat hazırlığı', 'Niteliğine göre sana en uygun iş ilanlarıyla eşleştiririz.'),
    ('flight', 'Vize stratejisi ve evrak desteği', 'Her vize türü için güncel ve doğru evrak listesi, başvuru dosyası hazırlığı, randevu planlama ve evrak sıralaması.'),
    ('forum', 'Sürekli iletişim ve takip kolaylığı', 'Sürecin her aşamasını şeffaf şekilde paylaşır, evrak onaylarını ve resmi gelişmeleri anında bildiririz.'),
]

# Recognition checker vocabulary: regulated list and non-regulated examples are both from avrupapro.com.
CHECK = ([(n, 'rb') for n in ['Doktor', 'Hemşire', 'Fizyoterapist', 'Ergoterapist', 'Öğretmen', 'Pedagog', 'Avukat', 'Noter']]
         + [(n, 'sig') for n in ['Mühendis', 'Mimar']]
         + [(n, 'nrb') for n in ['Bilgisayar programcısı', 'Veri analisti', 'Yatırım danışmanı', 'Araştırma asistanı', 'Bilgisayar destek teknisyeni', 'Meteorolog', 'Oyun geliştirici', 'Bilimsel araştırmacı',
                                 'Tır şoförü', 'Depo görevlisi', 'Elektrikçi', 'Fiber optik teknisyeni', 'Aşçı', 'Barista']])

STEPS = [  # the TR > DE journey used on the home page and on service pages
    ('search', 'Göç analizi', 'ucretsiz-goc-analizi', 'Mesleğine, hedefine ve zaman planına göre kişisel yol haritanı birlikte çıkarırız.'),
    ('verified', 'Mesleki denklik', 'hizmetler/mesleki-denklik', 'Belgelerin toplanması, kontrolü, doğru kuruma yönlendirme ve başvuru takibi.'),
    ('contact_page', 'CV ve iş başvuruları', 'hizmetler/ise-yerlestirme', 'Alman standartlarında CV ve ön yazı, başvuru yönetimi, mülakat koçluğu.'),
    ('flight', 'Vize dosyası', 'hizmetler/firsat-karti', 'Güncel evrak listesi, doğru doldurulmuş formlar, randevu planlama (iDATA), mülakat provası.'),
    ('work', 'Almanya’da işe başla', None, 'İş sözleşmesinden taşınmaya kadar her adım basit ve şeffaf. Sürpriz masraf yok.'),
]


# Profession pages. Every fact comes from avrupapro.com (JOBS, PKGS, FAQ) or the verified rehber/*.md guides:
# 'nurse' = almanyada-hemsire-olarak-calismak, 'driver' = almanyada-tir-soforu-olmak,
# 'health' and 'nrb' = almanya-mesleki-denklik, firsat-karti-sartlari and almanya-mavi-kart.
JOB_GROUP = {'hemsire': 'nurse', 'fizyoterapist': 'health', 'ergoterapist': 'health', 'tir-soforu': 'driver'}
JOB_GUIDE = {'hemsire': 'almanyada-hemsire-olarak-calismak', 'tir-soforu': 'almanyada-tir-soforu-olmak'}

GROUP_TXT = {
    'nurse': dict(
        den=['Hemşirelik Almanya’da düzenlenmiş bir meslek: kalıcı olarak bu işi yapmak için resmî meslek izni gerekir. Almanya’daki karşılığı Pflegefachfrau, Pflegefachmann ya da Pflegefachperson unvanı. İzin için genelde dört şart aranıyor: diplomanın denk sayılması, en az B2 Almanca, sağlık açısından uygunluk ve adli sicil kaydı.',
             'Başvuruyu çalışmayı planladığın eyaletteki yetkili makama yaparsın, Türkiye’den de başvurabilirsin; aldığın denklik tüm Almanya’da geçerlidir. Süreç iki aşamalı: önce denkliğin tespiti, sonra meslek unvanını kullanma izni. Belgeler tamamlandıktan sonra karar en geç 4 ay içinde gelir. Örnek ilanın şehri Hamburg’da yetkili makam Sozialbehörde (Amt für Gesundheit), resmî denklik ücreti 225 € ile 600 € arası.',
             'Kısmi denklik çıkarsa eksiklerini bilgi sınavı (Kenntnisprüfung) ya da uyum eğitimiyle (Anpassungslehrgang) kapatırsın. Belge incelemesinden baştan vazgeçip doğrudan sınava girmek de mümkün, ama bu kararı sonradan değiştiremezsin.'],
        lang='Meslek unvanını kullanma izni için B2 seviyesinde, mesleğe yönelik Almanca gerekiyor. Dil belgesini başvuruyla aynı anda vermen şart değil, sonradan da sunabilirsin. Denklik bitmeden Almanya’ya gitmek istersen tanınma vizesi ve tanınma ortaklığı için genelde A2 isteniyor.',
        visa='Tam denklikle çalışma vizesine başvurursun. Kısmi denklik kararın varsa tanınma vizesiyle (§16d fıkra 1) gidip eksiklerini Almanya’da kapatabilirsin. Henüz denklik başvurusu yapmadıysan bir işverenle tanınma ortaklığı (§16d fıkra 3) kurup izni alana kadar yardımcı olarak çalışabilirsin. AB Mavi Kart’ı hemşireler için geçerli değil.',
        facts=[('verified', 'Denklik', 'Şart, meslek izniyle'), ('translate', 'Almanca', 'B2 (meslek izni için)'), ('flight', 'Vize yolu', 'Çalışma vizesi ya da §16d')],
        pk=[('rb', 'Diplomanın tanınması ve meslek izni başvurusu için.'), ('yol', 'Tam denklik mi, tanınma vizesi mi, tanınma ortaklığı mı: yolun henüz net değilse.'),
            ('cv', 'Alman işverene başvururken Almanca CV ve motivasyon mektubu.'), ('is', 'İşveren bulma, mülakat ve sözleşme aşaması için.')],
        preset=('denklik', 'is')),
    'health': dict(
        den=['{T}, AvrupaPro’nun denklik şart dediği sağlık meslekleri arasında; Almanya’da düzenlenmiş mesleklerde yabancı diplomayla denklik almadan çalışamazsın. Düzenlenmiş meslekte her zaman tam denklik, kural olarak da meslek izni gerekir.',
             'Başvuruyu mesleğine ve çalışmak istediğin şehre göre değişen yetkili kuruma yaparsın; hangi kurumun sana baktığını resmî Anerkennungs-Finder aracı gösterir. Belgeler tamamlandıktan sonra yasal karar süresi üç ay. Kurum önemli farklar bulursa bir telafi tedbiri belirler: uyum süresi (Anpassungslehrgang), yeterlilik sınavı (Eignungsprüfung) ya da bilgi sınavı (Kenntnisprüfung).'],
        lang='Başlamak için Almanca şart değil. Meslek izni için sağlık raporu, adli sicil ve belirli seviyede Almanca belgesi istenebilir; hangi seviyenin istendiğini yetkili kurum belirler. Meslek ve vize türüne göre genelde B1-B2 gerekebilir.',
        visa='Tam denklik ve iş teklifiyle çalışma vizesine başvurursun. Denklik almadan gitmek istersen bir işverenle denklik ortaklığı vizesi (Anerkennungspartnerschaft) ile Almanya’ya gidip süreci orada çalışırken tamamlamak mümkün. Mavi Kart üniversite diploması ve maaş eşiği ister; düzenlenmiş meslekte ayrıca meslek izni gerekir.',
        facts=[('verified', 'Denklik', 'Şart, meslek izniyle'), ('translate', 'Almanca', 'Seviyeyi kurum belirler'), ('flight', 'Vize yolu', 'Çalışma vizesi ya da denklik ortaklığı')],
        pk=[('rb', 'Düzenlenmiş meslek dosyası: belgeler, doğru kurum, başvuru takibi.'), ('yol', 'Hangi kuruma, hangi vizeyle gideceğini netleştirmek için.'),
            ('cv', 'Klinik ve terapi merkezlerine başvuru için Almanca CV ve motivasyon mektubu.'), ('is', 'İşveren bulma, mülakat ve sözleşme aşaması için.')],
        preset=('denklik', 'is')),
    'driver': dict(
        den=['Tır şoförlüğü denkliğin zorunlu olduğu meslekler arasında değil. Sürücülere özel § 24a BeschV yolunda belirli şartlarla mesleki denklik ve resmî meslek diploması aranmıyor; genel nitelikli iş gücü vizesini kullanmak istersen meslekî eğitiminin tanınması genelde gerekiyor.',
             'Asıl konu ehliyet: Almanya’da ikamet kaydından sonra Türk ehliyetin yalnızca altı ay geçerli kalır. Türkiye FeV Anlage 11 listesinde olmadığı için ehliyetini çevirirken teorik ve pratik sınava girersin; teorik sınavda Türkçe seçilebiliyor.',
             'C ya da CE ile yük taşıyan herkes meslekî yeterlilik (Code 95) ister. Hızlandırılmış yolda eğitim 60 dakikalık 140 ders saati, en az 10 saati direksiyonda; sınav IHK’da 90 dakikalık yazılı sınav. Türkiye’de alınan belge Alman belgesine eşdeğer sayılmıyor, bu yüzden yeterliliği Almanya’da tamamlamayı planla.'],
        lang='§ 24a BeschV metninde belirli bir Almanca seviyesi yazmıyor; resmî işveren sayfası 15 aylık sürenin gerekirse dil bilgisini kazanmaya da yetecek şekilde planlanmasını istiyor. Sınavlarda Türkçe seçeneği var, ama işverenle, polisle ve müşteriyle iletişim için Almanca işini kolaylaştırır.',
        visa='Federal İş Ajansı onay verirse çalışma amaçlı oturum izni alırsın. AB ehliyetin ve yeterliliğin zaten varsa onay § 24a fıkra 1’e göre verilir. Yoksa fıkra 2 devreye girer: iş sözleşmen seni eğitimlere katılmakla yükümlü kılmalı, ehliyet ve yeterliliği 15 ay içinde alabileceğin şekilde düzenlenmeli, sonrasında aynı işverende somut bir sürücülük teklifi olmalı. Bu sürede profesyonel şoför olarak çalışamazsın; işveren seni örneğin depoda çalıştırabilir. 45 yaş ve üzerindeysen 2026 için en az 55.770 € brüt yıllık maaş ya da yeterli emeklilik birikimi kanıtı gerekiyor.',
        facts=[('check_circle', 'Denklik', 'Bu yolda aranmıyor'), ('directions', 'Ehliyet', 'CE ve Code 95'), ('flight', 'Vize yolu', '§ 24a BeschV')],
        pk=[('yol', 'Ehliyetin, yaşın ve iş teklifine göre hangi yolun sana uyduğunu belirlemek için.'), ('cv', 'Alman nakliye firmalarına başvuru için Almanca CV ve motivasyon mektubu.'),
            ('is', '§ 24a şartlarına uyan bir işveren ve sözleşme bulma aşaması için.')],
        preset=('yol', 'is')),
    'nrb': dict(
        den=['{T}, denkliğin zorunlu olduğu düzenlenmiş meslekler arasında değil; Almanya’da bu işi yapmak için yasal bir meslek izni gerekmiyor. Yine de denklik işe alımda büyük avantaj sağlar.',
             'Vize tarafında dikkat: Türk vatandaşı olarak meslek lisesi, kalfa ya da usta belgesiyle gidiyorsan resmî kaynaklara göre birçok vize türü için tam denklik gerekiyor; üniversite diplomasıyla gidiyorsan çoğu zaman anabin’de olumlu kayıt yeterli.'],
        lang='Başlamak için Almanca şart değil. Fırsat Kartı’nın puan yolunda en az A1 Almanca ya da B2 İngilizce isteniyor; işverene ve vize türüne göre B1-B2 gerekebilir.',
        visa='Türkiye’den iş arayıp somut bir teklif alırsan çalışma vizesine başvurursun. Teklifin yoksa Fırsat Kartı ile gidip bir yıla kadar Almanya’da iş arayabilirsin. İki kartın farkı aşağıdaki sorularda.',
        facts=[('check_circle', 'Denklik', 'Zorunlu değil, avantaj'), ('translate', 'Almanca', 'Başlamak için şart değil'), ('flight', 'Vize yolu', 'İş teklifi ya da Fırsat Kartı')],
        pk=[('nrb', 'Belgeli mesleki eğitimin varsa vize ve işe alım için tam denklik dosyası.'), ('firsat', 'İş teklifin yoksa Almanya’da iş aramak için.'),
            ('cv', 'Alman işverene başvuru için Almanca CV ve motivasyon mektubu.'), ('is', 'Türkiye’den iş teklifi almak istiyorsan başvuru, mülakat ve sözleşme aşaması.')],
        preset=('denklik', 'is')),
}

# Per profession: search title, meta description, intro and the one thing that is specific to this job.
JOB_TXT = {
    'hemsire': dict(
        title='Almanya’da Hemşire Olarak Çalışmak: Denklik, B2 | AvrupaPro',
        desc='Almanya’da hemşire olarak çalışmak: denklik ve meslek izni şart, B2 Almanca, §16d ile denklik bitmeden gitme yolu. Hamburg’dan örnek ilan ve paket fiyatları.',
        lead='Türkiye’de aldığın hemşirelik eğitimiyle Almanya’da hemşire olarak çalışabilirsin, ama önce diplomanın tanınması ve meslek unvanını kullanma izni gerekir. Resmî kaynaklar bu izin için B2 Almanca istiyor. Denklik bitmeden Almanya’ya gidip eksiklerini orada kapatmanın yasal yolları da var.',
        note='Hemşirelik diploman hiç tanınmazsa hemşirelik yardımcılığı (Pflegehilfskraft) için denklik başvurusu yapma seçeneğin de var.'),
    'fizyoterapist': dict(
        title='Almanya’da Fizyoterapist Olarak Çalışmak | AvrupaPro',
        desc='Almanya’da fizyoterapist olarak çalışmak için denklik şart. Hangi kuruma başvurulur, kısmi denklikte ne olur, Almanca ve vize yolu; Stuttgart’tan örnek ilan.',
        lead='Fizyoterapist olarak Almanya’da çalışmak için diplomanın tanınması gerekir: fizyoterapi, denkliğin şart olduğu sağlık meslekleri arasında. Örnek ilan Stuttgart’taki bir rehabilitasyon ve terapi merkezinden; iş hem klinikte hem gerektiğinde ev ziyaretlerinde yapılıyor.',
        note='Kısmi denklik kararı gelirse karar yazısında eksik alanlar listelenir. Düzenlenmiş bir meslekte kısmi denklikle çalışamazsın; önce kurumun belirlediği telafi tedbirini tamamlaman gerekir.'),
    'ergoterapist': dict(
        title='Almanya’da Ergoterapist Olarak Çalışmak | AvrupaPro',
        desc='Almanya’da ergoterapist olarak çalışmak: denklik ve meslek izni, Türkiye’den başvuru, Almanca ve vize yolu. Hannover’dan yarı zamanlı seçenekli örnek ilan.',
        lead='Ergoterapist olarak Almanya’da çalışmak için de denklik gerekiyor; ergoterapi, düzenlenmiş sağlık meslekleri arasında. Örnek ilan Hannover’daki bir sağlık kuruluşundan: tam zamanlı, yarı zamanlı seçenekli ve hastaların fiziksel, bilişsel ve duygusal gelişim ihtiyaçlarını değerlendirebilen adayları arıyor.',
        note='Başvuruyu Almanya’ya gitmeden yapabilirsin. AB dışı vatandaş olarak Almanya’da çalışmak istediğini (iş vizesi başvurusu ya da işverenle yazışma gibi) belgelemen gerekir; bazı kurumlar yurt dışında yapılan tercümeleri kabul etmediği için çeviriden önce kuruma sor.'),
    'tir-soforu': dict(
        title='Almanya Tır Şoförü İş İlanı ve Yol Haritası | AvrupaPro',
        desc='Almanya’da tır şoförü olmak: CE ehliyeti, Code 95, Türk ehliyetinin çevrilmesi ve § 24a BeschV vize yolu. Frankfurt’tan örnek ilan ve AvrupaPro paketleri.',
        lead='Türkiye’den Almanya’da tır şoförü olmak için genelde iki şey gerekir: Alman (AB) CE ehliyeti ve Code 95 meslekî yeterliliği. Bunlar sende yoksa sürücülere özel § 24a BeschV kuralıyla bir işverenin yanında çalışırken ikisini de Almanya’da tamamlayabilirsin. Örnek ilan Frankfurt merkezli bir nakliye firmasından ve CE sınıfı ehliyet şart koşuyor.',
        note='CE için yaş sınırı tam yeterlilikle 18, hızlandırılmış yeterlilikle 21. Code 95 belgesini her sürüşte yanında taşıman ve her 5 yılda 35 ders saatlik periyodik eğitime (Weiterbildung) katılman gerekiyor.'),
    'depo-gorevlisi': dict(
        title='Almanya’da Depo Görevlisi Olarak Çalışmak | AvrupaPro',
        desc='Almanya’da depo görevlisi olarak çalışmak: denklik zorunlu değil, Almanca şartı, iş teklifi ya da Fırsat Kartı ile vize yolu. Dortmund’dan vardiyalı örnek ilan.',
        lead='Depo görevlisi ya da lojistik personeli olarak Almanya’da çalışmak için denklik zorunlu değil. Örnek ilan Dortmund’daki bir lojistik merkezinden: tam zamanlı, vardiyalı; görevler ürün kabul, stok yönetimi ve sevkiyat.',
        note='Fırsat Kartı’nın puan yolu tamamlanmış ve Türkiye’de tanınan bir eğitim istiyor; mesleki eğitimse en az iki yıl sürmüş olmalı. Bu alanda belgeli bir eğitimin yoksa hangi yolun açık olduğunu ön görüşmede birlikte kontrol ederiz.'),
    'elektrikci': dict(
        title='Almanya’da Elektrikçi Olarak Çalışmak | AvrupaPro',
        desc='Almanya’da elektrikçi olarak çalışmak: denklik ne zaman gerekir, Almanca, iş teklifi ya da Fırsat Kartı ile vize. Münih’ten bina teknolojisi örnek ilanı.',
        lead='Elektrikçi olarak Almanya’da çalışmak için denklik zorunlu değil, ama meslek lisesi ya da kalfa belgesiyle gidiyorsan birçok vize türü tam denklik istiyor. Örnek ilan Münih’te enerji ve bina teknolojileri alanında çalışan bir firmadan; görevler modern bina projelerinde enerji sistemlerinin kurulumu, bakımı ve arıza giderme.',
        note='Resmî kaynaklar düzenlenmiş meslek örnekleri arasında birçok usta (Meister) mesleğini de sayıyor. Belgenin hangi Alman referans meslekle karşılaştırılacağını ve düzenlenmiş sayılıp sayılmadığını resmî Anerkennungs-Finder sonucu gösterir; bunu ilk görüşmede birlikte kontrol ederiz.'),
    'fiber-optik-teknisyeni': dict(
        title='Almanya’da Fiber Optik Teknisyeni Olmak | AvrupaPro',
        desc='Almanya’da fiber optik ve FTTH teknisyeni olarak çalışmak: denklik zorunlu değil, Almanca ve vize yolu, Fırsat Kartı şartları. Leipzig’den saha işi örnek ilanı.',
        lead='Fiber optik ya da FTTH kablo döşeme teknisyeni olarak Almanya’da çalışmak için denklik zorunlu değil. Örnek ilan Leipzig merkezli bir telekomünikasyon firmasından: tam zamanlı saha çalışması; görevler şehir içi altyapı projelerinde fiber kablo çekimi, ek işlemleri ve ölçüm.',
        note='Denklik kararı her zaman belirli bir Alman referans mesleğine göre verilir. Türkiye’deki belgenin hangi meslekle karşılaştırılacağını yetkili kurum belirler; başvurudan önce bunu netleştirmek doğru kuruma gitmeni sağlar.'),
    'asci': dict(
        title='Almanya’da Aşçı Olarak Çalışmak: Denklik, Vize | AvrupaPro',
        desc='Almanya’da aşçı olarak çalışmak: denklik ne zaman gerekir, Almanca, iş teklifi ya da Fırsat Kartı ile vize. Düsseldorf’tan Chef de Partie örnek ilanı.',
        lead='Aşçı olarak Almanya’da çalışmak için denklik zorunlu değil, ama meslek lisesi ya da kalfa/usta belgesiyle gidiyorsan birçok vize türü tam denklik istiyor. Örnek ilan Düsseldorf’taki bir otel ve restoran zincirinden: Chef de Partie pozisyonu, tam zamanlı ve vardiyalı; modern Avrupa mutfağına hâkim adaylar aranıyor.',
        note='İlan ekip uyumu ve yaratıcılık vurguluyor. Almanca CV ve motivasyon mektubunda mutfak deneyimini bu başlıklara göre anlatmak başvurunu güçlendirir.'),
    'barista': dict(
        title='Almanya’da Barista Olarak Çalışmak: Vize Yolu | AvrupaPro',
        desc='Almanya’da barista olarak çalışmak: denklik zorunlu değil, Almanca neden önemli, iş teklifi ya da Fırsat Kartı ile vize. Köln’den kafe ve restoran örnek ilanı.',
        lead='Barista olarak Almanya’da çalışmak için denklik zorunlu değil. Örnek ilan Köln’deki kafe ve restoranlardan: tam zamanlı; müşteri memnuniyetine önem veren, kahve kültürünü seven deneyimli adaylar aranıyor.',
        note='Müşteriyle doğrudan konuştuğun bir iş; resmî bir dil şartı olmasa da Almanca bilgin işe alımda belirleyici olabilir. Fırsat Kartı’nın puan yolu Türkiye’de tanınan ve en az iki yıl süren bir mesleki eğitim istediği için belgeli eğitimin yoksa yolunu ön görüşmede birlikte kontrol ederiz.'),
}


def job_qa(j):
    """Three quick answers for the question picker; short versions of the sections below it."""
    g = JOB_GROUP.get(j['slug'], 'nrb')
    t = j['t']
    den = {'nurse': ('Evet. Hemşirelik düzenlenmiş bir meslek; diplomanın tanınması ve meslek unvanını kullanma izni gerekir. Başvuruyu Türkiye’den yapabilirsin.', [['rb', 'Denklik şart'], ['', 'Meslek izni gerekir']]),
           'health': (f'Evet. {t}, denkliğin şart olduğu sağlık meslekleri arasında; tam denklik ve kural olarak meslek izni gerekir. Başvuruyu Türkiye’den yapabilirsin.', [['rb', 'Denklik şart'], ['', 'Meslek izni gerekir']]),
           'driver': ('Hayır. § 24a BeschV yolunda belirli şartlarla denklik aranmıyor. Asıl şart CE ehliyeti ve Code 95; ikisini de işverenin yanında Almanya’da tamamlayabilirsin.', [['nrb', 'Bu yolda denklik aranmıyor'], ['', 'CE ve Code 95 gerekir']]),
           'nrb': (f'Zorunlu değil, {tr_lower(t)} düzenlenmiş meslekler arasında yok. Ama meslek lisesi, kalfa ya da usta belgesiyle gidiyorsan birçok vize türü tam denklik istiyor.', [['nrb', 'Denklik zorunlu değil'], ['', 'Vize için gerekebilir']])}[g]
    lang = {'nurse': ('Meslek izni için B2, mesleğe yönelik Almanca gerekiyor. Dil belgesini sonradan da verebilirsin; denklik bitmeden gitme yollarında genelde A2 isteniyor.', [['', 'Meslek izni için B2'], ['', 'Tanınma vizesinde A2']]),
            'health': ('Başlamak için şart değil. Meslek izni için istenen seviyeyi yetkili kurum belirler; meslek ve vize türüne göre B1-B2 gerekebilir.', [['nrb', 'Başlamak için şart değil'], ['', 'B1-B2 gerekebilir']]),
            'driver': ('Resmî metinde belirli bir seviye yazmıyor ve sınavlarda Türkçe seçilebiliyor. İşte iletişim için Almanca yine de işini kolaylaştırır.', [['nrb', 'Resmî seviye şartı yok'], ['', 'Sınavda Türkçe seçeneği']]),
            'nrb': ('Başlamak için şart değil. Fırsat Kartı’nın puan yolunda en az A1 Almanca ya da B2 İngilizce isteniyor; işverene göre B1-B2 gerekebilir.', [['nrb', 'Başlamak için şart değil'], ['', 'Fırsat Kartı: en az A1']])}[g]
    visa = {'nurse': ('Tam denklikle çalışma vizesi; kısmi denklikle tanınma vizesi (§16d fıkra 1) ya da işverenle tanınma ortaklığı (§16d fıkra 3). Mavi Kart hemşireler için geçerli değil.', [['', '§16d'], ['', 'Mavi Kart geçerli değil']]),
            'health': ('Tam denklik ve iş teklifiyle çalışma vizesi; ya da bir işverenle denklik ortaklığı vizesiyle gidip süreci Almanya’da tamamlamak.', [['', 'Çalışma vizesi'], ['', 'Denklik ortaklığı']]),
            'driver': ('§ 24a BeschV ile çalışma amaçlı oturum izni. Ehliyet ve yeterliliğin yoksa 15 ay içinde ikisini de işverenin yanında tamamlarsın.', [['', '§ 24a BeschV'], ['', '15 ay']]),
            'nrb': ('İş teklifin varsa çalışma vizesi; yoksa Fırsat Kartı ile bir yıla kadar Almanya’da iş arama. Mavi Kart üniversite diploması ve maaş eşiği ister.', [['', 'Çalışma vizesi'], ['', 'Fırsat Kartı']])}[g]
    return [dict(q=f'{t} olarak denklik şart mı?', a=den[0], f=den[1]), dict(q=f'{t} için hangi Almanca seviyesi gerekiyor?', a=lang[0], f=lang[1]),
            dict(q=f'{t} olarak Almanya’ya hangi vizeyle giderim?', a=visa[0], f=visa[1])]


PK_SHORT = {'yol': 'kişiye özel yol haritası', 'cv': 'CV ve motivasyon mektubu', 'is': 'işe yerleştirme', 'firsat': 'Fırsat Kartı başvurusu',
            'rb': 'mesleki denklik (düzenlenmiş meslek)', 'nrb': 'mesleki denklik (düzenlenmemiş meslek)'}


def job_faq(j):
    """Questions for the FAQ block (and FAQPage JSON-LD): they complement the picker instead of repeating it."""
    g, t = JOB_GROUP.get(j['slug'], 'nrb'), j['t']
    pks = GROUP_TXT[g]['pk']
    price = ', '.join(f'{PK_SHORT[k]} {eur(PKG[k]["p"])}' for k, _ in pks)
    out = [(f'Almanya’da {tr_lower(t)} ilanı var mı, ücret ne kadar?', f'avrupapro.com’da {j["city"]} için örnek bir {tr_lower(t)} ilanı var: {tr_lower(j["type"])}, ilandaki ücret aralığı {j["wage"]}. Bu bir örnek ilandır, güncel açık pozisyon listesi değildir; ilan metni bu sayfada.'),
           (f'{t} için hangi AvrupaPro paketleri uygun?', f'Bu meslek için öne çıkan paketler: {price}. Net fiyatı ücretsiz ön görüşmeden sonra yazılı teklif olarak paylaşıyoruz; aşamaya göre bölünebilen planlar var.'),
           {'nurse': (FQ['denklik-suresi'][1], FQ['denklik-suresi'][2]), 'health': (FQ['denklik-belgeler'][1], FQ['denklik-belgeler'][2]),
            'driver': ('Türk ehliyetimle Almanya’da tır kullanabilir miyim?', 'Kalıcı olarak hayır. Almanya’da ikamet kaydından sonra Türk ehliyetin altı ay geçerli kalır; bu sürede Alman ehliyetine çevirmen gerekir. Türkiye resmî listede olmadığı için teorik ve pratik sınava girersin, ayrıca C ya da CE ile yük taşımak için Code 95 meslekî yeterliliği gerekir.'),
            'nrb': (FQ['firsat-mavi-fark'][1], FQ['firsat-mavi-fark'][2])}[g]]
    return out + [(FQ['baslangic'][1], FQ['baslangic'][2])]


# ---------------------------------------------------------------- helpers
class Page:
    def __init__(self, route):
        self.route = route
        self.dir = route or '.'

    def u(self, target, frag=''):
        tgt = 'index.html' if target == '' else f'{target}/index.html'
        return os.path.relpath(tgt, self.dir) + (f'#{frag}' if frag else '')

    def a(self, path):
        return os.path.relpath(path, self.dir)

    def canon(self, route=None):
        r = self.route if route is None else route
        return SITE + (r + '/' if r else '')

    def icon(self, name, cls='usa-icon'):
        return f'<svg class="{cls}" aria-hidden="true" focusable="false" role="img"><use href="{self.a("uswds-img/sprite.svg")}#{name}"></use></svg>'


def tag(rb):
    return '<span class="usa-tag ap-tag ap-tag--rb">Denklik şart</span>' if rb else '<span class="usa-tag ap-tag ap-tag--nrb">Denklik zorunlu değil</span>'


TRF, DEF = '<i class="ap-flag ap-flag--tr" aria-hidden="true"></i>', '<i class="ap-flag ap-flag--de" aria-hidden="true"></i>'


def accordion(items, aid='', multi=True):
    out = [f'<div class="usa-accordion usa-accordion--bordered"{" data-allow-multiple" if multi else ""}{f" id={chr(34)}{aid}{chr(34)}" if aid else ""}>']
    for sid, t, b in items:
        out.append(f'<h3 class="usa-accordion__heading" id="{sid}"><button type="button" class="usa-accordion__button" aria-expanded="false" aria-controls="{sid}-b">{t}</button></h3><div id="{sid}-b" class="usa-accordion__content usa-prose" hidden>{b}</div>')
    out.append('</div>')
    return ''.join(out)


def faq_acc(keys, **kw):
    return accordion([(k, FQ[k][1], f'<p>{FQ[k][2]}</p>') for k in keys], **kw)


def step_nav(items, pre='adim'):
    """GOV.UK step-by-step navigation: numbered circles on a line from the Turkish to the German flag; each step opens."""
    return ('<div data-sbs><p class="ap-sbs-ctl"><button type="button" class="usa-button usa-button--unstyled" data-all>Tüm adımları göster</button></p><ol class="ap-sbs">'
            + ''.join(f'<li id="{pre}-{i}"><span class="ap-sbs__n" aria-hidden="true">{n}</span><h3><button type="button" class="ap-tg" aria-expanded="true" aria-controls="{pre}-{i}-b"><span class="ap-tg__t"><span class="usa-sr-only">Adım {i}: </span>{t}</span><span class="ap-tg__l">Gizle</span></button></h3><div class="ap-sbs__b" id="{pre}-{i}-b">{b}</div></li>'
                      for i, (n, t, b) in enumerate(items, 1)) + '</ol></div>')


def process(items):
    return '<ol class="usa-process-list">' + ''.join(f'<li class="usa-process-list__item"><h3 class="usa-process-list__heading">{t}</h3><p class="margin-top-05">{b}</p></li>' for t, b in items) + '</ol>'


def journey(cur):
    """USWDS step indicator: where this service sits on the TR > DE journey."""
    idx = [s[2] for s in STEPS].index(cur)
    segs = []
    for i, (_, t, r, _) in enumerate(STEPS):
        if i < idx:
            segs.append(f'<li class="usa-step-indicator__segment usa-step-indicator__segment--complete"><span class="usa-step-indicator__segment-label">{t} <span class="usa-sr-only">önceki adım</span></span></li>')
        elif i == idx:
            segs.append(f'<li class="usa-step-indicator__segment usa-step-indicator__segment--current" aria-current="true"><span class="usa-step-indicator__segment-label">{t}</span></li>')
        else:
            segs.append(f'<li class="usa-step-indicator__segment"><span class="usa-step-indicator__segment-label">{t} <span class="usa-sr-only">sonraki adım</span></span></li>')
    return (f'<div class="usa-step-indicator usa-step-indicator--counters-sm ap-journey margin-top-4" aria-label="Türkiye’den Almanya’ya yolculuk">'
            f'<div class="ap-journey__ends" aria-hidden="true"><span>{TRF} Türkiye</span><span>Almanya {DEF}</span></div>'
            f'<ol class="usa-step-indicator__segments">{"".join(segs)}</ol>'
            f'<div class="usa-step-indicator__header"><p class="usa-step-indicator__heading"><span class="usa-step-indicator__heading-counter"><span class="usa-sr-only">Adım</span>'
            f'<span class="usa-step-indicator__current-step">{idx + 1}</span> <span class="usa-step-indicator__total-steps">/ {len(STEPS)}</span></span>'
            f'<span class="usa-step-indicator__heading-text">Yolculukta bu adım</span></p></div></div>')


def ld_faq(keys=None, pairs=None):
    pairs = pairs or [(FQ[k][1], FQ[k][2]) for k in keys]
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in pairs]}


def ld_crumbs(p, crumbs):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', '@id': p.canon() + '#breadcrumb', 'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': n, 'item': p.canon(r)} for i, (n, r) in enumerate(crumbs, 1)]}


# One linked entity graph: every page points at the same Organization and WebSite through @id.
ORG_ID, WEB_ID = SITE + '#organization', SITE + '#website'
ORG = {'@context': 'https://schema.org', '@type': 'Organization', '@id': ORG_ID, 'name': 'AvrupaPro', 'url': SITE,
       'logo': {'@type': 'ImageObject', 'url': SITE + 'logo.png', 'width': 998, 'height': 217}, 'knowsLanguage': 'tr',
       'address': {'@type': 'PostalAddress', 'addressLocality': 'Ankara', 'addressCountry': 'TR'}, 'areaServed': {'@type': 'Country', 'name': 'Türkiye'},
       'description': 'Almanya’ya taşınma ve çalışma süreçlerinde uzmanlaşmış danışmanlık: mesleki denklik, iş bulma, vize ve CV hazırlama.'}


WEBSITE = {'@context': 'https://schema.org', '@type': 'WebSite', '@id': WEB_ID, 'name': 'AvrupaPro', 'url': SITE, 'inLanguage': 'tr', 'publisher': {'@id': ORG_ID}}
TURKIYE = {'@type': 'Country', 'name': 'Türkiye'}


def ld_offer(url, name, price):
    # List price from avrupapro.com (shown there in $, here in € with the same number); the final price follows a written quote.
    return {'@type': 'Offer', 'name': name, 'url': url, 'price': str(price), 'priceCurrency': 'EUR', 'seller': {'@id': ORG_ID}}


def ld_service(p, name, desc, offers):
    return {'@context': 'https://schema.org', '@type': 'Service', '@id': p.canon() + '#service', 'name': name, 'serviceType': name, 'description': desc,
            'url': p.canon(), 'areaServed': TURKIYE, 'provider': {'@id': ORG_ID}, 'offers': [ld_offer(p.canon(), n, v) for n, v in offers]}


def start_btn(p, label='Ücretsiz göç analizi iste', cls='usa-button usa-button--big'):
    return f'<a class="{cls}" href="{p.u("ucretsiz-goc-analizi")}">{label}</a>'


def price_cards(p, keys, cols='tablet:grid-col-6'):
    out = ['<ul class="usa-card-group">']
    for k in keys:
        x = PKG[k]
        link = f'<a class="usa-button usa-button--outline" href="{p.u(x["url"])}">Ayrıntılar</a>' if x.get('url') and p.route != x['url'] else start_btn(p, 'Ön görüşme iste', 'usa-button')
        out.append(f'''<li class="usa-card {cols}"><div class="usa-card__container ap-price">
  <div class="usa-card__header"><span class="ap-ic">{p.icon(x['icon'])}</span><h3 class="usa-card__heading">{x['t']}</h3></div>
  <div class="usa-card__body"><p class="ap-price__n">{eur(x['p'])}</p>{f'<p>{x["d"]}</p>' if x['d'] else ''}</div>
  <div class="usa-card__footer">{link}</div></div></li>''')
    out.append('</ul>')
    return ''.join(out)


PRICE_NOTE = '<div class="usa-alert usa-alert--info usa-alert--slim margin-y-3"><div class="usa-alert__body"><p class="usa-alert__text">Net fiyatı ücretsiz ön görüşmeden sonra yazılı teklif olarak paylaşıyoruz. Aşamaya göre bölünebilen planlar var.</p></div></div>'


def job_cards(p, slugs, cols='tablet:grid-col-6 desktop:grid-col-4'):
    out = ['<ul class="usa-card-group ap-jobcards">']
    for s in slugs:
        j = JOB[s]
        out.append(f'''<li class="usa-card {cols}"><div class="usa-card__container">
  <div class="usa-card__header"><h3 class="usa-card__heading"><a class="ap-cardlink" href="{p.u('meslekler/' + s)}">{j['t']}</a></h3></div>
  <div class="usa-card__media"><div class="usa-card__img"><img src="{p.a(j['img'])}" alt="" loading="lazy" width="800" height="450"></div></div>
  <div class="usa-card__body">{tag(j['rb'])}<p class="ap-meta">{p.icon('location_on')} {j['city']} · {j['wage']}</p></div></div></li>''')
    out.append('</ul>')
    return ''.join(out)


def job_map(p, title='Almanya’da örnek ilanlar', hid='ilanlar'):
    """Airbnb-style list + map: a USWDS segmented button group filters, list items and pins stay in sync."""
    seg = '<ul class="usa-button-group usa-button-group--segmented ap-seg" data-mapfilter><li class="usa-button-group__item"><button type="button" class="usa-button" aria-pressed="true" data-s="all">Tümü</button></li>' + ''.join(
        f'<li class="usa-button-group__item"><button type="button" class="usa-button usa-button--outline" aria-pressed="false" data-s="{s}">{s}</button></li>' for s, _ in SECTORS) + '</ul>'
    items = ''.join(f'''<li class="usa-collection__item ap-mj" data-j="{j['slug']}" data-sector="{j['sector']}">
  <span class="ap-ic ap-ic--sm">{p.icon(j['icon'])}</span>
  <div class="usa-collection__body"><h3 class="usa-collection__heading"><a class="usa-link" href="{p.u('meslekler/' + j['slug'])}">{j['ad_t']}</a></h3>
  <ul class="usa-collection__meta" aria-label="İlan bilgisi"><li class="usa-collection__meta-item">{p.icon('location_on')} {j['city']}</li><li class="usa-collection__meta-item ap-wage">{j['wage']}</li><li class="usa-collection__meta-item">{tag(j['rb'])}</li></ul></div></li>''' for j in JOBS)
    jm = MAPS['jobs']
    pins = ''.join(f'<button type="button" class="ap-pin" data-j="{j["slug"]}" data-sector="{j["sector"]}" style="left:{jm["pts"][j["slug"]][0] / jm["w"] * 100:.2f}%;top:{jm["pts"][j["slug"]][1] / jm["h"] * 100:.2f}%" aria-label="{j["city"]}: {j["t"]}, {j["wage"]}"><span>{j["wage"]}</span></button>' for j in JOBS)
    return f'''<section class="ap-map" data-map aria-labelledby="{hid}">
  <h2 id="{hid}" class="margin-y-0">{title}</h2><p class="usa-intro margin-top-1">avrupapro.com’daki örnek ilanlar. Şehre tıkla, ilanı gör.</p>
  <div class="margin-bottom-3">{seg}</div>
  <div class="grid-row grid-gap-lg">
    <div class="desktop:grid-col-6"><p class="usa-sr-only" aria-live="polite" data-mapcount></p><ul class="usa-collection ap-mapx__list">{items}</ul></div>
    <div class="desktop:grid-col-6"><div class="ap-mapx" data-glwrap><div class="ap-gl" data-gl="jobs"></div>
      <div class="ap-sm ap-gl-fallback" data-static="jobs"><div class="ap-sm__cam ap-sm__cam--fit" data-cam><img src="{p.a('maps/jobs.webp')}" width="{jm['w']}" height="{jm['h']}" alt="Almanya haritası, örnek ilanların şehirleri işaretli" loading="lazy" decoding="async">{pins}</div>
      <button type="button" class="ap-sm__reset" data-reset hidden>Tüm Almanya</button>{MAP_ATTR}</div></div>
      <div class="ap-mapx__card" data-card aria-live="polite"></div></div>
  </div></section>'''


# ---------------------------------------------------------------- realistic product components
# Job board (Indeed/StepStone list + detail pane, Airbnb map), quote builder with an order summary
# (insurance quote screens, Stripe/Shopify checkout), event registration (Luma/Eventbrite), help centre (Zendesk/Stripe).

def wage_low(w):
    return float(w.split('-')[0].replace(',', '.'))


def job_board(p, title='Almanya’da örnek ilanlar', hid='ilanlar', intro='avrupapro.com’daki örnek ilanlar; güncel açık pozisyon listesi değildir. Ara, süz, bir ilanı aç.'):
    jm = MAPS['jobs']
    cities = sorted({j['city'] for j in JOBS}, key=lambda c: c.replace('Ü', 'U').replace('Ş', 'S'))
    opts = ''.join(f'<option value="{c}">{c}</option>' for c in cities)
    chips = ''.join(f'<button type="button" class="ap-chip" aria-pressed="false" data-sector="{s}">{p.icon(ic)}<span>{s}</span></button>' for s, ic in SECTORS)
    rows = ''
    for j in JOBS:
        th = f'<img src="{p.a(j["img"])}" alt="" loading="lazy" width="96" height="96">' if j.get('img') else f'<span class="ap-jr__ic">{p.icon(j["icon"])}</span>'
        q = tr_lower(f'{j["t"]} {j["ad_t"]} {j["city"]} {j["sector"]}')
        rows += (f'<li class="ap-jr" data-j="{j["slug"]}" data-sector="{j["sector"]}" data-rb="{int(j["rb"])}" data-city="{j["city"]}" data-wage="{wage_low(j["wage"])}" data-q="{q}">'
                 f'<button type="button" class="ap-jr__btn" aria-pressed="false" aria-controls="{hid}-detail"><span class="ap-jr__th">{th}</span>'
                 f'<span class="ap-jr__main"><span class="ap-jr__t">{j["ad_t"]}</span><span class="ap-jr__m">{p.icon("location_on")} {j["city"]} · {j["type"]}</span><span class="ap-jr__tags">{tag(j["rb"])}</span></span>'
                 f'<span class="ap-jr__w">{j["wage"]}</span></button></li>')
    pins = ''.join(f'<button type="button" class="ap-pin" data-j="{j["slug"]}" data-sector="{j["sector"]}" data-rb="{int(j["rb"])}" data-city="{j["city"]}" style="left:{jm["pts"][j["slug"]][0] / jm["w"] * 100:.2f}%;top:{jm["pts"][j["slug"]][1] / jm["h"] * 100:.2f}%" aria-label="{j["city"]}: {j["t"]}, {j["wage"]}"><span>{j["wage"]}</span></button>' for j in JOBS)
    return f'''<section class="ap-jb" data-jb aria-labelledby="{hid}">
  <h2 id="{hid}" class="margin-y-0">{title}</h2><p class="usa-intro margin-top-1">{intro}</p>
  <form class="ap-jb__search" role="search" onsubmit="return false" aria-label="İlan ara">
    <div class="ap-jb__f ap-jb__f--q"><label class="usa-label" for="{hid}-q">Meslek</label><div class="ap-jb__qwrap">{p.icon('search')}<input class="usa-input" id="{hid}-q" type="search" placeholder="Örneğin hemşire, aşçı" autocomplete="off" data-jbq></div></div>
    <div class="ap-jb__f"><label class="usa-label" for="{hid}-c">Şehir</label><select class="usa-select" id="{hid}-c" data-jbc><option value="">Tüm Almanya</option>{opts}</select></div>
    <div class="ap-jb__f"><label class="usa-label" for="{hid}-s">Sırala</label><select class="usa-select" id="{hid}-s" data-jbs><option value="wage">Ücret (yüksekten)</option><option value="city">Şehir (A-Z)</option></select></div>
  </form>
  <div class="ap-jb__bar"><div class="ap-jb__chips" role="group" aria-label="Süz">{chips}<button type="button" class="ap-chip" aria-pressed="false" data-nrb>{p.icon('check_circle')}<span>Denklik şart değil</span></button></div>
    <p class="ap-jb__count" data-jbcount aria-live="polite"><b>{len(JOBS)}</b> örnek ilan</p></div>
  <div class="ap-jb__grid">
    <div class="ap-jb__listcol"><div class="ap-jb__lh" aria-hidden="true"><span>İlan</span><span>Ücret aralığı (ilandaki)</span></div><ol class="ap-jb__list" data-jblist>{rows}</ol><button type="button" class="usa-button usa-button--outline ap-full ap-jb__more" data-jbmore hidden>Tüm ilanları göster</button>
      <div class="ap-jb__empty" data-jbempty hidden><p><b>Bu aramaya uyan örnek ilan yok.</b> Mesleğin listede yoksa ücretsiz göç analizinde birlikte bakalım.</p>{start_btn(p, 'Ücretsiz göç analizi iste', 'usa-button')}</div></div>
    <aside class="ap-jb__side"><div class="ap-mapx" data-glwrap><div class="ap-gl" data-gl="jobs"></div>
      <div class="ap-sm ap-gl-fallback" data-static="jobs"><div class="ap-sm__cam ap-sm__cam--fit" data-cam><img src="{p.a('maps/jobs.webp')}" width="{jm['w']}" height="{jm['h']}" alt="Almanya haritası, örnek ilanların şehirleri işaretli" loading="lazy" decoding="async">{pins}</div>
      <button type="button" class="ap-sm__reset" data-reset hidden>Tüm Almanya</button>{MAP_ATTR}</div></div>
      <div class="ap-jd" id="{hid}-detail" data-jbdetail aria-live="polite"></div></aside>
  </div></section>'''


# Packages grouped by where they sit on the TR > DE journey; each stage says in a line what it is for.
Q_STAGES = [('Başlangıç', 'Nereden başlayacağını bilmiyorsan', ['yol']), ('Denklik', 'Diploman Almanya’da tanınsın', ['denklik', 'diploma']),
            ('İş bulma', 'Almanya’da işveren bul', ['is', 'cv']), ('Vize', 'Almanya’ya giriş izni', ['firsat', 'dil'])]
Q_SHORT = {'yol': 'Ön analiz formu ve sana özel görüşme (Ankara ya da online)', 'denklik': 'Belgelerin kontrolü, doğru kurum ve başvuru takibi',
           'is': 'Profil analizi, CV ve ön yazı, başvurular, mülakat, sözleşme', 'cv': 'Almanca Europass CV, motivasyon mektubu, e-posta metni',
           'firsat': 'Başvuru formu, belge listesi ve başvuru desteği', 'diploma': '', 'dil': ''}
# Goal shortcuts tick a matching set of avrupapro.com packages (our own combination); every row stays editable.
Q_PRESETS = [('calis', 'İşverenle çalışacağım', {'denklik': 'x', 'is': 1}), ('ara', 'Gidip iş arayacağım', {'firsat': 1, 'cv': 1}),
             ('dil', 'Dil kursuyla gideceğim', {'dil': 1}), ('bilmiyorum', 'Emin değilim', {'yol': 1})]


def quote(p, preset=(), rb='', hid='teklif', title='Ne kadar tutar?', intro='Hedefine uygun paketler kendiliğinden işaretlenir. İstersen tek tek de değiştirebilirsin.', h='h2', presets=True):
    """Quote builder: goal shortcuts, a fee schedule grouped by journey stage (each stage says what it is for) and an
    order summary with removable line items and an animated total."""
    def row(k):
        on = ' checked' if k in preset else ''
        name, price = ('Mesleki denklik', '1.000-1.200 €') if k == 'denklik' else (PKG[k]['t'], eur(PKG[k]['p']))
        small = f'<span class="ap-qi__d">{Q_SHORT[k]}</span>' if Q_SHORT[k] else ''
        extra = ''
        if k == 'denklik':
            extra = (f'<fieldset class="usa-fieldset ap-qi__sub" data-rbwrap><legend class="ap-qi__subl">Mesleğin sağlık, eğitim, hukuk ya da imza yetkili mühendislik mi?</legend><div class="ap-qi__seg">'
                     + ''.join(f'<label><input type="radio" name="{hid}-rb" value="{v}"{" checked" if v == (rb or "x") else ""}><span>{t}</span></label>' for v, t in [('rb', 'Evet · 1.200 €'), ('nrb', 'Hayır · 1.000 €'), ('x', 'Bilmiyorum')])
                     + '</div></fieldset>')
        pdata = '' if k == 'denklik' else f' data-p="{PKG[k]["p"]}"'
        tname = '' if k == 'denklik' else name
        return (f'<li class="ap-qi{" is-on" if on else ""}"><div class="usa-checkbox"><input class="usa-checkbox__input" id="{hid}-{k}" type="checkbox" data-k="{k}" data-t="{tname}"{pdata}{on}>'
                f'<label class="usa-checkbox__label ap-qi__row" for="{hid}-{k}"><img class="ap-qi__img" src="{p.a("img/q/" + k + ".webp")}" alt="" width="56" height="56" loading="lazy" decoding="async"><span class="ap-qi__t">{name}{small}</span><span class="ap-qi__p">{price}</span></label></div>{extra}</li>')
    groups = ''.join(f'<li class="ap-qg"><p class="ap-qg__h"><b>{i + 1}</b><span>{n}</span><small>{d}</small></p><ul class="ap-qg__list">{"".join(row(k) for k in ks)}</ul></li>' for i, (n, d, ks) in enumerate(Q_STAGES))
    pre = ''
    if presets:
        # Goal first: one recommended option (job placement, the main service) nudges people who do not know where to start.
        pre = ('<div class="ap-q__goal"><p class="ap-q__pl" id="' + hid + '-goal">Önce hedefini seç</p><div class="ap-q__presets" role="radiogroup" aria-labelledby="' + hid + '-goal">'
               + ''.join(f'<button type="button" class="ap-goal{" ap-goal--rec" if k == "calis" else ""}" role="radio" aria-checked="false" data-preset="{json.dumps(sel).replace(chr(34), "&quot;")}" data-pk="{k}">'
                         + (f'<span class="ap-goal__rec">Önerilen</span>' if k == 'calis' else '') + f'{t}</button>' for k, t, sel in Q_PRESETS)
               + '</div></div>')
    lead = f'<p class="usa-intro margin-top-1">{intro}</p>' if intro else ''
    return f'''<section class="ap-q" data-quote aria-labelledby="{hid}-h">
  <{h} id="{hid}-h" class="margin-y-0">{title}</{h}>{lead}
  {pre}
  <div class="ap-q__grid">
    <form class="ap-q__form" onsubmit="return false" aria-label="Paketler"><ul class="ap-q__groups">{groups}</ul></form>
    <div class="ap-rc" aria-live="polite">
      <h3 class="ap-rc__h">Ön teklifin <small data-qcount></small></h3>
      <p class="ap-rc__empty" data-qempty hidden>Henüz paket seçmedin. Yukarıdan hedefini seç.</p>
      <ul class="ap-rc__lines" data-qleg></ul>
      <div class="ap-rc__tot"><span>Tahmini toplam</span><b data-qtot>0 €</b></div>
      <a class="usa-button ap-full ap-rc__cta" href="{p.u('ucretsiz-goc-analizi')}"><span class="ap-rc__bl">Bu teklifle ön görüşme iste</span><span class="ap-rc__bs">Ön görüşme iste</span></a>
      <p class="ap-rc__n">Net fiyat ücretsiz ön görüşmeden sonra yazılı teklifle verilir. Aşamaya göre bölünebilen planlar var.</p>
    </div>
  </div></section>'''


def webinar(p):
    """Event registration card. Content from the avrupapro.com webinar block; no date is published there."""
    agenda = [('Örnek dosyalarla anlatım', 'Denklik → Vize → İş'), ('Sektöre göre yol haritası', 'Sağlık, lojistik, teknik ve üretim, IT'), ('Soru-cevap', 'Dosyan ve zaman planın netleşsin')]
    return f'''<section class="ap-ev" id="webinar" aria-labelledby="ev-t">
  <div class="ap-ev__cover" style="background-image:url('{p.a('img/hamburg.webp')}')"></div>
  <div class="ap-ev__body"><div class="grid-row grid-gap-lg">
    <div class="desktop:grid-col-7"><p class="ap-ev__k">Ücretsiz webinar</p><h2 id="ev-t">İş sözleşmesi ile Almanya’ya göç</h2>
      <ol class="ap-ev__ag">{''.join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in agenda)}</ol></div>
    <div class="desktop:grid-col-5"><form class="usa-form ap-ev__form" data-evform novalidate onsubmit="return false"><h3>Webinar duyurusu al</h3><p class="usa-hint margin-top-0">Bir sonraki webinardan haberdar olmak için kaydol.</p>
      <label class="usa-label" for="ev-ad">Ad soyad</label><input class="usa-input" id="ev-ad" autocomplete="name">
      <label class="usa-label" for="ev-mail">E-posta</label><input class="usa-input" id="ev-mail" type="email" autocomplete="email">
      <div class="usa-checkbox margin-top-2"><input class="usa-checkbox__input" id="ev-kvkk" type="checkbox"><label class="usa-checkbox__label" for="ev-kvkk">Bilgilerimin yalnızca webinar duyurusu için kullanılmasını kabul ediyorum.</label></div>
      <span class="usa-error-message margin-top-1" data-everr hidden>Adını ve e-postanı yaz, onay kutusunu işaretle.</span>
      <button class="usa-button usa-button--big ap-full margin-top-2" type="submit">Duyuru al</button></form>
      <div class="ap-ev__ok" data-evok hidden tabindex="-1"><div class="usa-alert usa-alert--success"><div class="usa-alert__body"><h3 class="usa-alert__heading">Kaydın alındı</h3><p class="usa-alert__text">Bir sonraki webinar için haber vereceğiz.</p></div></div><p class="font-body-2xs text-base">Tasarım örneği: bilgiler hiçbir yere gönderilmez.</p></div></div>
  </div></div></section>'''


FAQ_CAT = [('Genel', ['ne-yapiyor', 'surec', 'baslangic']), ('Denklik', ['denklik-zorunlu', 'denklik-suresi', 'denklik-turkiye', 'denklik-belgeler']), ('Almanca', ['almanca']),
           ('İş bulma', ['is-bulma']), ('Vize ve kartlar', ['mavi-kart', 'firsat-mavi-fark', 'vize']), ('Ücret ve güvenlik', ['ucretler', 'belgeler'])]
CAT_OF = {k: c for c, ks in FAQ_CAT for k in ks}


def help_center(p, items=None, hid='yardim', title='Sık sorulan sorular', limit=0, h='h2', aside=True):
    """Help centre: type-ahead search, categories with counts, accordion answers, and a contact card."""
    items = items or [(k, FQ[k][1], FQ[k][2], CAT_OF[k]) for k, _, _ in FAQ]
    cats = [c for c, _ in FAQ_CAT if any(it[3] == c for it in items)] + sorted({it[3] for it in items} - {c for c, _ in FAQ_CAT})
    chips = (f'<button type="button" class="ap-chip" aria-pressed="true" data-cat="">Tümü <span>{len(items)}</span></button>'
             + ''.join(f'<button type="button" class="ap-chip" aria-pressed="false" data-cat="{c}">{c} <span>{sum(1 for it in items if it[3] == c)}</span></button>' for c in cats)) if len(cats) > 1 else ''
    acc = ''.join(f'<h3 class="usa-accordion__heading" id="{k}" data-cat="{c}"><button type="button" class="usa-accordion__button" aria-expanded="false" aria-controls="{k}-b">{q}</button></h3>'
                  f'<div id="{k}-b" class="usa-accordion__content usa-prose" hidden><p>{a}</p></div>' for k, q, a, c in items)
    more = f'<button type="button" class="usa-button usa-button--unstyled margin-top-2" data-hcmore>Tüm soruları göster ({len(items)})</button>' if limit and limit < len(items) else ''
    box = f'''<div class="ap-help"><h3>Cevabını bulamadın mı?</h3><p>Mesleğine ve hedefine göre ücretsiz ön görüşmede birlikte bakalım.</p>
      {start_btn(p, 'Ücretsiz göç analizi iste', 'usa-button ap-full')}<a class="usa-button usa-button--outline ap-full margin-top-1" href="{p.u('', 'webinar')}">Webinar duyurusu al</a></div>'''
    main = f'''<div class="ap-hc" data-hc data-limit="{limit}">
      <div class="ap-hc__search"><label class="usa-sr-only" for="{hid}-q">Sorularda ara</label><div class="ap-hc__box">{p.icon('search')}<input class="usa-input" id="{hid}-q" type="search" placeholder="Bir soru yaz: denklik, Almanca, vize…" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="{hid}-sug" aria-autocomplete="list" data-hcq></div>
        <ul class="ap-hc__sug" id="{hid}-sug" role="listbox" hidden data-hcsug></ul></div>
      <div class="ap-hc__cats" role="group" aria-label="Kategoriler">{chips}</div>
      <div class="usa-accordion usa-accordion--bordered" data-allow-multiple data-hcacc>{acc}</div>
      <p class="ap-hc__empty" data-hcempty hidden>Bu aramaya uyan soru yok. Aşağıdan bize ulaş.</p>{more}</div>'''
    head = f'<{h} id="{hid}-h" class="margin-top-0">{title}</{h}>'
    if not aside:
        return f'<section aria-labelledby="{hid}-h">{head}{main}</section>'
    return f'<section aria-labelledby="{hid}-h"><div class="grid-row grid-gap-lg"><div class="desktop:grid-col-8">{head}{main}</div><div class="desktop:grid-col-4">{box}</div></div></section>'


# ---------------------------------------------------------------- layout
NAV_SVC = [('hizmetler', 'Paketler ve fiyatlar'), ('hizmetler/mesleki-denklik', 'Mesleki denklik'), ('hizmetler/ise-yerlestirme', 'İşe yerleştirme'), ('hizmetler/firsat-karti', 'Fırsat Kartı'), ('ucretsiz-goc-analizi', 'Ücretsiz göç analizi')]


def layout(p, title, desc, body, crumbs=None, ld=(), data=None, og_img='og.jpg', og_alt='AvrupaPro: Almanya’da çalışmak için denklik, iş ve vize desteği', robots=None):
    def cur(r):
        return ' usa-current' if (p.route == r or (r and p.route.startswith(r + '/'))) else ''

    def sub(sid, links):
        return f'<ul id="{sid}" class="usa-nav__submenu" hidden>' + ''.join(f'<li class="usa-nav__submenu-item"><a href="{p.u(r)}">{t}</a></li>' for r, t in links) + '</ul>'

    nav = (f'<li class="usa-nav__primary-item"><button type="button" class="usa-accordion__button usa-nav__link{cur("hizmetler")}" aria-expanded="false" aria-controls="nav-hizmet"><span>Hizmetler</span></button>{sub("nav-hizmet", NAV_SVC)}</li>'
           f'<li class="usa-nav__primary-item"><button type="button" class="usa-accordion__button usa-nav__link{cur("meslekler")}" aria-expanded="false" aria-controls="nav-meslek"><span>Meslekler</span></button>{sub("nav-meslek", [("meslekler/" + j["slug"], j["t"]) for j in JOBS] + [("meslekler", "Tüm meslekler")])}</li>'
           + (f'<li class="usa-nav__primary-item"><a class="usa-nav-link{cur("rehber")}" href="{p.u("rehber")}"><span>Rehber</span></a></li>' if GUIDES else '')
           + f'<li class="usa-nav__primary-item"><a class="usa-nav-link{cur("sss")}" href="{p.u("sss")}"><span>SSS</span></a></li>'
           f'<li class="usa-nav__primary-item"><a class="usa-nav-link{cur("hakkimizda")}" href="{p.u("hakkimizda")}"><span>Hakkımızda</span></a></li>')
    bc = ''
    if crumbs:
        bc = ('<div class="grid-container"><nav class="usa-breadcrumb" aria-label="Sayfa yolu"><ol class="usa-breadcrumb__list">' + ''.join(
            f'<li class="usa-breadcrumb__list-item"><a href="{p.u(r)}" class="usa-breadcrumb__link"><span>{n}</span></a></li>' for n, r in crumbs[:-1])
            + f'<li class="usa-breadcrumb__list-item usa-current" aria-current="page"><span>{crumbs[-1][0]}</span></li></ol></nav></div>')
        ld = list(ld) + [ld_crumbs(p, crumbs)]
    if not any(x.get('@type') == 'AboutPage' for x in ld):
        ld = list(ld) + [{'@context': 'https://schema.org', '@type': 'WebPage', '@id': p.canon() + '#webpage', 'url': p.canon(), 'name': title, 'description': desc,
                          'inLanguage': 'tr', 'isPartOf': {'@id': WEB_ID}, 'publisher': {'@id': ORG_ID},
                          **({'breadcrumb': {'@id': p.canon() + '#breadcrumb'}} if crumbs else {})}]
    lds = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    d = dict(img=p.a('img') + '/', sprite=p.a('uswds-img/sprite.svg'), glcss=p.a('assets/maplibre-gl.css'), cta=p.u('ucretsiz-goc-analizi'), **(data or {}))
    cols = [('Hizmetler', NAV_SVC), ('Meslekler', [('meslekler/' + j['slug'], j['t']) for j in JOBS[:6]] + [('meslekler', 'Tüm meslekler')]),
            ('AvrupaPro', [('hakkimizda', 'Hakkımızda'), ('sss', 'Sık sorulan sorular')] + ([('rehber', 'Rehber')] if GUIDES else []) + [('', 'Ana sayfa')])]
    foot = ''.join(f'<div class="mobile-lg:grid-col-4"><section class="usa-footer__primary-content usa-footer__primary-content--collapsible"><h2 class="usa-footer__primary-link">{h}</h2><ul class="usa-list usa-list--unstyled">'
                   + ''.join(f'<li class="usa-footer__secondary-link"><a href="{p.u(r)}">{t}</a></li>' for r, t in links) + '</ul></section></div>' for h, links in cols)
    return f'''<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{"" if robots else f'<link rel="canonical" href="{p.canon()}">'}
<meta property="og:type" content="website">
<meta property="og:locale" content="tr_TR">
<meta property="og:site_name" content="AvrupaPro">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{p.canon()}">
<meta property="og:image" content="{SITE + og_img}">
<meta property="og:image:alt" content="{og_alt}">
<meta name="twitter:card" content="summary_large_image">{f'{chr(10)}<meta name="robots" content="{robots}">' if robots else ''}
<link rel="icon" href="{p.a('favicon-32.png')}" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{p.a('apple-touch-icon.png')}">
<meta name="theme-color" content="#22252b">
<script src="{p.a('assets/uswds-init.min.js')}"></script>
<link rel="stylesheet" href="{p.a('assets/uswds.css')}">
<link rel="stylesheet" href="{p.a('assets/site.css')}"><link rel="preload" href="{p.a('fonts/public-sans/PublicSans-Regular.woff2')}" as="font" type="font/woff2" crossorigin><link rel="preload" href="{p.a('fonts/public-sans/PublicSans-Bold.woff2')}" as="font" type="font/woff2" crossorigin>
{lds}
</head>
<body>
<a class="usa-skipnav" href="#main-content">İçeriğe geç</a>
<p class="ap-promo">Ücretsiz webinar<span class="ap-promo__x">: İş sözleşmesiyle Almanya’ya göç</span> <a href="{p.u('', 'webinar')}">Duyuru al</a></p>
<div class="usa-overlay"></div>
<header class="usa-header usa-header--basic ap-header">
  <div class="usa-nav-container">
    <div class="usa-navbar">
      <div class="usa-logo"><a href="{p.u('')}" title="AvrupaPro ana sayfa"><img class="ap-logo" src="{p.a('img/logo-on-light.webp')}" alt="AvrupaPro" width="150" height="33"></a></div>
      <button type="button" class="usa-menu-btn">Menü</button>
    </div>
    <nav aria-label="Ana menü" class="usa-nav">
      <button type="button" class="usa-nav__close"><img src="{p.a('uswds-img/usa-icons/close.svg')}" role="img" alt="Menüyü kapat"></button>
      <ul class="usa-nav__primary usa-accordion">{nav}</ul>
      <a class="usa-button ap-navcta" href="{p.u('ucretsiz-goc-analizi')}">Ücretsiz göç analizi</a>
    </nav>
  </div>
</header>
<div class="ap-bar"></div>
{bc}
<main id="main-content">
{body}
</main>
{'' if p.route == 'ucretsiz-goc-analizi' else f'<a class="usa-button ap-fab" href="{p.u("ucretsiz-goc-analizi")}" data-fab>{p.icon("chat")}Ücretsiz analiz</a>'}
<footer class="usa-footer usa-footer--big">
  <div class="grid-container usa-footer__return-to-top"><a href="#">Başa dön</a></div>
  <div class="usa-footer__primary-section"><div class="grid-container"><div class="grid-row grid-gap">
    <div class="tablet:grid-col-8"><nav class="usa-footer__nav" aria-label="Alt menü"><div class="grid-row grid-gap-4">{foot}</div></nav></div>
    <div class="tablet:grid-col-4"><div class="usa-sign-up"><h2 class="usa-sign-up__heading">Ücretsiz webinar</h2><p>İş sözleşmesiyle Almanya’ya göç: örnek dosyalar, sektöre göre yol haritası, soru-cevap.</p><a class="usa-button usa-button--accent-warm" href="{p.u('', 'webinar')}">Duyuru al</a></div></div>
  </div></div></div>
  <div class="usa-footer__secondary-section"><div class="grid-container"><div class="grid-row grid-gap">
    <div class="usa-footer__logo grid-row mobile-lg:grid-col-6 mobile-lg:grid-gap-2"><div class="mobile-lg:grid-col-auto"><img class="ap-logo" src="{p.a('img/logo-on-light.webp')}" alt="AvrupaPro" width="150" height="33"></div>
      <div class="mobile-lg:grid-col-auto"><p class="usa-footer__logo-heading">Mesleki denklik, iş başvuruları ve vize dosyası desteği.</p></div></div>
    <div class="usa-footer__contact-links mobile-lg:grid-col-6"><p class="usa-footer__contact-heading">AvrupaPro, Almanya’ya taşınma ve çalışma süreçlerinde uzmanlaşmış bir danışmanlık platformudur. Ön görüşme Ankara ofisinde ya da online yapılabilir.</p></div>
  </div></div></div>
</footer>
<script type="application/json" id="site-data">{json.dumps(d, ensure_ascii=False)}</script>
<script src="{p.a('assets/uswds.min.js')}"></script>
<script src="{p.a('assets/site.js')}"></script>
</body>
</html>
'''


def head_block(cap, h1, intro):
    return f'<span class="ap-cap">{cap}</span><h1 class="margin-top-05">{h1}</h1><p class="usa-intro">{intro}</p>'


def sidenav(p, title, links, current=None):
    items = ''.join(f'<li class="usa-sidenav__item"><a href="{p.u(r)}"{" class=" + chr(34) + "usa-current" + chr(34) if r == current else ""}>{t}</a></li>' for r, t in links)
    return f'<nav class="margin-top-4" aria-label="{title}"><h2 class="ap-side-h">{title}</h2><ul class="usa-sidenav">{items}</ul></nav>'


def jobs_data(p):
    return {j['slug']: dict(t=j['t'], adt=j['ad_t'], city=j['city'], wage=j['wage'], type=j['type'], rb=j['rb'], sector=j['sector'], url=p.u('meslekler/' + j['slug']),
                            ll=[CITY[j['city']][1], CITY[j['city']][0]], px=MAPS['jobs']['pts'][j['slug']],
                            img=p.a(j['img']) if j.get('img') else '', ad=j['ad'], req=j.get('req', '')) for j in JOBS}


# ---------------------------------------------------------------- pages
def home():
    p = Page('')
    radios = ''.join(f'<div class="usa-radio"><input class="usa-radio__input usa-radio__input--tile" id="h-j{i}" type="radio" name="job" value="{i}"><label class="usa-radio__label" for="h-j{i}">{JOB[s]["t"]}</label></div>' for i, s in enumerate(HERO_JOBS)) \
        + '<div class="usa-radio"><input class="usa-radio__input usa-radio__input--tile" id="h-jx" type="radio" name="job" value="x"><label class="usa-radio__label" for="h-jx">Diğer</label></div>'
    qs = ''.join(f'<div class="usa-radio"><input class="usa-radio__input usa-radio__input--tile" id="h-q{k}" type="radio" name="q" value="{k}"><label class="usa-radio__label" for="h-q{k}">{t}</label></div>'
                 for k, t in enumerate(['Denklik şart mı?', 'Almancam yok, yine de başlayabilir miyim?', 'Almanya’da ilan var mı?']))
    hero = f'''<section class="ap-hero" data-vh aria-labelledby="baslik">
  <div class="ap-hero__bg" aria-hidden="true"><video muted playsinline loop preload="none" poster="{p.a('img/v/' + JOB[HERO_JOBS[0]]['video'] + '-w.webp')}" data-video></video></div>
  <div class="grid-container ap-hero__in">
    <div class="ap-hero__txt"><h1 id="baslik">“Almanya’da çalışmak <span class="ap-sw">istiyorum ama…</span>”</h1><p class="ap-hero__lead">Mesleğini ve sorunu seç, cevabı hemen gör.</p></div>
    <form class="usa-form usa-form--large ap-qc" data-qc onsubmit="return false" aria-label="Hızlı kontrol">
      <div class="ap-ready__bar" aria-hidden="true"><span>{TRF} Türkiye</span><span class="ap-ready__tr"><b data-fill></b></span><span>Almanya {DEF}</span></div>
      <fieldset class="usa-fieldset"><legend class="usa-legend usa-legend--large">1. Mesleğin</legend><div class="ap-qc__grid">{radios}</div></fieldset>
      <fieldset class="usa-fieldset"><legend class="usa-legend usa-legend--large">2. Sorun</legend><div class="ap-qc__list">{qs}</div></fieldset>
      <div data-ans aria-live="polite"></div>
      <a class="usa-button usa-button--big ap-full" href="{p.u('ucretsiz-goc-analizi')}">Ücretsiz göç analizi iste</a>
    </form>
  </div>
</section>'''
    # GOV.UK step-by-step navigation: numbered circles on a logo-gradient line from the Turkish to the German flag; each step opens.
    step_items = [
        (TRF, 'Ücretsiz göç analizi', f'<p>Mesleğine, hedefine (iş, denklik ya da vize) ve zaman planına göre kişisel yol haritanı birlikte çıkarırız. İstersen önce ücretsiz webinara katılıp tüm adımları canlı dinleyebilirsin.</p><p><a class="usa-link" href="{p.u("ucretsiz-goc-analizi")}">Ücretsiz göç analizi iste</a></p>'),
        ('2', 'Mesleki denklik', f'<p>Düzenlenmiş mesleklerde (sağlık, eğitim, hukuk, imza yetkisi gerektiren mühendislik ve mimarlık) denklik şart; diğerlerinde işe alımda büyük avantaj.</p><ul><li>Belgelerin toplanması ve kontrolü</li><li>Doğru kuruma yönlendirme</li><li>Başvuru takibi</li></ul><p><a class="usa-link" href="{p.u("hizmetler/mesleki-denklik", "kontrol")}">Mesleğin denklik gerektiriyor mu? Kontrol et</a></p>'),
        ('3', 'CV ve iş başvuruları', f'<p>Profil analizi, Alman standartlarında CV ve ön yazı (Anschreiben), aktif başvuru yönetimi, mülakat koçluğu, teklif ve sözleşme danışmanlığı.</p><p><a class="usa-link" href="{p.u("hizmetler/ise-yerlestirme")}">İşe yerleştirme</a></p>'),
        ('4', 'Vize dosyası', f'<p>Sana özel güncel evrak listesi, formların doğru doldurulması, dosya sıralaması, randevu planlama (iDATA), mülakat öncesi prova ve kontrol listeleri.</p><p><a class="usa-link" href="{p.u("hizmetler/firsat-karti")}">Fırsat Kartı başvurusu</a> · <a class="usa-link" href="{p.u("sss")}">Vize desteği hakkında</a></p>'),
        (DEF, 'Almanya’da işe başla', '<p>Denklikten vizeye, iş sözleşmesinden taşınmaya kadar her adımı senin için basitleştiriyoruz. Sürpriz masraf yok, süreç şeffaf.</p>'),
    ]
    steps = step_nav(step_items)
    body = f'''{hero}
<section class="usa-section" aria-labelledby="adimlar"><div class="grid-container">
  <h2 id="adimlar" class="margin-top-0">Almanya’ya adım adım</h2><p class="usa-intro">Türkiye’den Almanya’daki işe giden yol beş adım. Her adımı aç, neyi birlikte yaptığımızı gör.</p>
  <div class="grid-row grid-gap-lg ap-jrow">
  <div class="desktop:grid-col-7">{steps}</div>
  <aside class="desktop:grid-col-5 ap-jcol">{journey_card(p)}</aside>
</div></div></section>
<div class="usa-section usa-section--light"><div class="grid-container">{job_board(p)}</div></div>
<div class="usa-section"><div class="grid-container">{webinar(p)}</div></div>
<div class="usa-section usa-section--light"><div class="grid-container">{help_center(p, limit=5)}</div></div></section>'''
    data = dict(jobsHub=p.u('meslekler'), jobs=jobs_data(p), journey=dict(arc=MAPS['journey']['pts']['arc'], zoom=MAPS['journey']['zoom'], w=MAPS['journey']['w'], h=MAPS['journey']['h']), hero=[dict(t=JOB[s]['t'], v=JOB[s]['video'], url=p.u('meslekler/' + s), qa=job_qa(JOB[s])) for s in HERO_JOBS])
    ld = [ORG, WEBSITE, ld_faq([f[0] for f in FAQ])]
    return p, layout(p, 'Almanya’da Çalışmak: Denklik, İş ve Vize Desteği | AvrupaPro',
                     'Mesleğini seç, sorunu tıkla: denklik şart mı, Almanca gerekir mi, ilan var mı? Mesleki denklik, iş bulma ve vize desteği; fiyatlar € ile.', body, ld=ld, data=data)


# ---------------------------------------------------------------- guides (rehber/*.md, written from official sources)
def tr_date(iso):
    y, m, d = (iso.split('-') + ['', '', ''])[:3]
    months = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
    return f'{int(d)} {months[int(m) - 1]} {y}' if d.isdigit() and m.isdigit() else iso


def md_inline(t):
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    return re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+|/[^)\s]*)\)', lambda m: f'<a class="usa-link" href="{m.group(2)}"' + (' rel="noopener" target="_blank"' if m.group(2).startswith('http') else '') + f'>{m.group(1)}</a>', t)


def md_html(src):
    """Minimal Markdown for the guide format: ##/### headings, paragraphs, - and 1. lists, pipe tables, links, bold."""
    out, lines, i = [], src.strip().split('\n'), 0
    while i < len(lines):
        l = lines[i].rstrip()
        if not l.strip():
            i += 1; continue
        m = re.match(r'(#{2,3}) (.+)', l)
        if m:
            lvl = len(m.group(1)); out.append(f'<h{lvl}>{md_inline(m.group(2))}</h{lvl}>'); i += 1; continue
        if l.lstrip().startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')]); i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(set(c) <= set('-: ') for c in r)]
            out.append('<div class="ap-tablewrap"><table class="usa-table usa-table--borderless"><thead><tr>' + ''.join(f'<th scope="col">{md_inline(c)}</th>' for c in head) + '</tr></thead><tbody>'
                       + ''.join('<tr>' + ''.join(f'<td>{md_inline(c)}</td>' for c in r) + '</tr>' for r in body) + '</tbody></table></div>')
            continue
        if re.match(r'\s*(- |\d+\. )', l):
            ordered = bool(re.match(r'\s*\d+\. ', l)); items = []
            while i < len(lines) and re.match(r'\s*(- |\d+\. )', lines[i]):
                items.append(re.sub(r'^\s*(- |\d+\. )', '', lines[i])); i += 1
            tag_ = 'ol' if ordered else 'ul'
            out.append(f'<{tag_} class="usa-list">' + ''.join(f'<li>{md_inline(x)}</li>' for x in items) + f'</{tag_}>'); continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r'(#{2,3} |\s*\||\s*- |\s*\d+\. )', lines[i]):
            para.append(lines[i].strip()); i += 1
        out.append(f'<p>{md_inline(" ".join(para))}</p>')
    return '\n'.join(out)


def load_guides():
    guides = []
    for f in sorted(os.listdir(os.path.join(ROOT, 'rehber'))):
        if not f.endswith('.md') or f == 'BRIEF.md':
            continue
        raw = open(os.path.join(ROOT, 'rehber', f), encoding='utf-8').read().replace('—', ',')
        fm, body = re.match(r'---\n(.*?)\n---\n(.*)', raw, re.S).groups()
        meta = {k: v.strip().strip('"') for k, v in re.findall(r'^(\w+):[ \t]*(.+)$', fm, re.M)}
        meta['sources'] = re.findall(r'-\s*name:\s*(.+?)\s*\n\s*url:\s*(\S+)', fm)
        meta['html'] = md_html(body)
        meta['words'] = len(re.sub(r'<[^>]+>', ' ', meta['html']).split())
        guides.append(meta)
    return guides


GUIDES = load_guides()
# Related guides shown in the side column of service and profession pages.
GUIDE_FOR = {'hizmetler/mesleki-denklik': ['almanya-mesleki-denklik', 'almanyada-hemsire-olarak-calismak'], 'hizmetler/ise-yerlestirme': ['almanya-mavi-kart', 'firsat-karti-sartlari'],
             'hizmetler/firsat-karti': ['firsat-karti-sartlari', 'almanya-mavi-kart'], 'meslekler/hemsire': ['almanyada-hemsire-olarak-calismak', 'almanya-mesleki-denklik'],
             'meslekler/tir-soforu': ['almanyada-tir-soforu-olmak', 'firsat-karti-sartlari']}


def related_guides(p):
    items = [g for k in GUIDE_FOR.get(p.route, []) for g in GUIDES if g['slug'] == k]
    return guide_list(p, items, 'İlgili rehber', 'h2')


def guide_list(p, items=None, title='Rehberler', h='h2'):
    items = GUIDES if items is None else items
    if not items:
        return ''
    return (f'<section class="ap-guides" aria-labelledby="rh-{h}"><{h} id="rh-{h}">{title}</{h}><ul class="ap-glist">'
            + ''.join(f'<li><a href="{p.u("rehber/" + g["slug"])}"><b>{g["h1"]}</b><span>{g["description"]}</span></a></li>' for g in items) + '</ul></section>')


def guide_page(g):
    p = Page('rehber/' + g['slug'])
    src = ''.join(f'<li><a class="usa-link" href="{u}" rel="noopener" target="_blank">{n}</a></li>' for n, u in g['sources'])
    others = [x for x in GUIDES if x['slug'] != g['slug']]
    body = f'''<div class="grid-container padding-bottom-8"><div class="grid-row grid-gap-lg"><article class="desktop:grid-col-8 ap-article">
<p class="ap-cap">Rehber · Son kontrol: <time datetime="{g.get('updated', '')}">{tr_date(g.get('updated', ''))}</time></p><h1>{g['h1']}</h1>
<div class="usa-prose ap-article__body">{re.sub(r'href="/([^"]*)"', lambda m: 'href="' + p.u(m.group(1).strip('/')) + '"', g['html'])}</div>
<section class="ap-article__src" aria-labelledby="kaynak-h"><h2 id="kaynak-h">Kaynaklar</h2><ul class="usa-list">{src}</ul></section>
</article><aside class="desktop:grid-col-4"><div class="ap-aside">{start_btn(p, 'Ücretsiz göç analizi iste', 'usa-button usa-button--big ap-full')}
{guide_list(p, others, 'Diğer rehberler', 'h2')}</div></aside></div></div>'''
    ld = [{'@context': 'https://schema.org', '@type': 'Article', '@id': p.canon() + '#article', 'headline': g['h1'], 'description': g['description'], 'inLanguage': 'tr',
           'datePublished': g.get('updated', ''), 'dateModified': g.get('updated', ''), 'author': {'@id': ORG_ID}, 'publisher': {'@id': ORG_ID},
           'mainEntityOfPage': p.canon(), 'citation': [u for _, u in g['sources']]}]
    return p, layout(p, g['title'] + ' | AvrupaPro', g['description'], body, crumbs=[('Ana sayfa', ''), ('Rehber', 'rehber'), (g['h1'], 'rehber/' + g['slug'])], ld=ld)


# What each guide answers, for the guide hub; summaries restate the guide's own lead, no new facts.
GUIDE_GROUPS = [('Denklik', 'diplomanın Almanya’da tanınması', [
                    ('almanya-mesleki-denklik', 'Denklik nedir, mesleğin düzenlenmiş mi, hangi kuruma hangi belgelerle başvurulur, karar ne kadar sürer ve resmî ücret ne kadar. Önce bunu oku.')]),
                ('Vize ve kartlar', 'Almanya’ya hangi izinle gideceğin', [
                    ('firsat-karti-sartlari', 'İş sözleşmen yoksa: iki başvuru yolu, 6 puanlık tablo, aylık 1.091 € geçim kanıtı, haftada 20 saat çalışma hakkı ve Türkiye’den başvuru.'),
                    ('almanya-mavi-kart', 'Üniversite mezunuysan ve iş teklifin varsa: 2026 maaş eşikleri, anabin kontrolü, başvuru adımları, aile birleşimi ve Fırsat Kartı ile farkı.')]),
                ('Meslekler', 'mesleğe özel yollar', [
                    ('almanyada-hemsire-olarak-calismak', 'Denklik ve meslek izni, B2 Almanca, kısmi denklikte Kenntnisprüfung ya da Anpassungslehrgang, §16d ile denklik bitmeden gitme yolları.'),
                    ('almanyada-tir-soforu-olmak', 'Türk ehliyetinin çevrilmesi, Code 95 eğitimi ve sınavı, § 24a BeschV ile işveren yanında 15 ayda ehliyet ve yeterlilik.')])]


def guides_hub():
    p = Page('rehber')
    gs = {g['slug']: g for g in GUIDES}
    secs = ''
    for i, (h, sub, items) in enumerate(GUIDE_GROUPS):
        lis = ''.join(f'<li><a href="{p.u("rehber/" + k)}"><b>{gs[k]["h1"]}</b><span>{txt} Son kontrol: {tr_date(gs[k].get("updated", ""))}, {len(gs[k]["sources"])} kaynak.</span></a></li>' for k, txt in items if k in gs)
        secs += f'<section class="ap-guides margin-top-6" aria-labelledby="rg-{i}"><h2 id="rg-{i}">{h}: {sub}</h2><ul class="ap-glist">{lis}</ul></section>'
    rest = [g for g in GUIDES if g['slug'] not in {k for _, _, its in GUIDE_GROUPS for k, _ in its}]
    body = f'''<div class="grid-container padding-bottom-8">
{head_block('AvrupaPro', 'Almanya’da çalışma rehberi', 'Mesleki denklik, Fırsat Kartı, Mavi Kart, hemşirelik ve tır şoförlüğü hakkında resmî kaynaklardan (Make it in Germany, Anerkennung in Deutschland, Alman mevzuatı) derlenmiş yazılar. Her yazının sonunda kaynak listesi ve son kontrol tarihi var.')}
<p>Nereden başlayacağını bilmiyorsan önce mesleki denklik yazısını oku: mesleğinin düzenlenmiş olup olmadığı, hangi vizeyle gidebileceğini de belirler. İş sözleşmen yoksa Fırsat Kartı, iş teklifin varsa Mavi Kart yazısına geç. Mesleğine özel adımlar ve örnek ilanlar için <a class="usa-link" href="{p.u('meslekler')}">meslek sayfalarına</a> bak.</p>
{secs}{guide_list(p, rest, 'Diğer yazılar') if rest else ''}
<p class="margin-top-4">Rehberler bilgi amaçlıdır; kurallar değişebildiği için başvurudan önce resmî kaynaktaki güncel hâlini kontrol et. Senin durumuna neyin uyduğunu <a class="usa-link" href="{p.u('ucretsiz-goc-analizi')}">ücretsiz göç analizinde</a> birlikte netleştiririz.</p></div>'''
    return p, layout(p, 'Almanya’da Çalışma Rehberi: Denklik ve Vize | AvrupaPro',
                     'Almanya mesleki denklik, Fırsat Kartı şartları, Mavi Kart maaş eşikleri, hemşire ve tır şoförü olarak çalışmak: resmî kaynaklardan derlenmiş güncel rehberler.', body,
                     crumbs=[('Ana sayfa', ''), ('Rehber', 'rehber')])


SVC_PAGE = {'denklik': 'hizmetler/mesleki-denklik', 'is': 'hizmetler/ise-yerlestirme', 'firsat': 'hizmetler/firsat-karti', 'cv': 'hizmetler/ise-yerlestirme', 'yol': 'ucretsiz-goc-analizi'}
# Per-package detail for the fee schedule. Scope comes from the avrupapro.com product texts, the FAQ and the about page;
# the official-process facts (decision times, points, blocked account) come from the rehber guides.
# 'diploma' and 'dil' stay name + price only: their source descriptions describe a different product.
_RECOG_STEPS = ['Belgelerini toplar ve kontrol ederiz.', 'Dosyanı mesleğine ve şehrine göre doğru yetkili kuruma yönlendiririz.',
                'Belgelerin hazırlanmasından başvurunun yapılmasına kadar her adımda yanındayız.', 'Başvurunu takip eder, gelişmeleri sana bildiririz.']
SVC_TXT = {
    'yol': dict(lead='Almanya’ya gitme sürecinin temelini atan danışmanlık paketi. İlk iş, Almanya’ya gitme şansının olup olmadığını belirlemek.',
                what=['Ön analiz formunu doldurursun.', 'Sana özel bir görüşme yaparız: Ankara ofisinde ya da online.', 'Almanya’ya gitme şansını ve sana uygun stratejiyi belirleriz.'],
                who='Almanya’ya gitmek isteyip nereden başlayacağını bilmeyenler; denklik mi, iş teklifi mi, Fırsat Kartı mı gerektiğinden emin olmayanlar.',
                out='Sana özel belirlenmiş Almanya’ya gitme stratejisi ve Almanya yolculuğunun temel bilgileri.',
                links=[('ucretsiz-goc-analizi', 'Ücretsiz göç analizinde neler konuşulur?')]),
    'cv': dict(lead='Almanca, Europass standartlarında CV ve sana özel motivasyon mektubu. İş başvurusunda da üniversite başvurusunda da kullanabilirsin.',
               what=['Sana bir form göndeririz; kariyer hedeflerini, eğitimini ve iş deneyimini ayrıntılı yazarsın.', 'CV’ni bu bilgilerle Europass standartlarına uygun, Almanca hazırlarız.',
                     'Eğitim geçmişine, deneyimine, hedeflerine ve yeteneklerine göre sana özel motivasyon mektubu yazarız.', 'İşverenlere başvururken gönderebileceğin e-posta metnini hazırlarız.'],
               who='Almanya’daki işverenlere ya da üniversitelere kendisi başvuracak olanlar, Fırsat Kartı ile gidip orada iş arayacak olanlar.',
               out='Almanca Europass CV, motivasyon mektubu ve işverene gönderilecek e-posta metni. Not: İşe yerleştirme paketinin kapsamında da CV ve ön yazı hazırlığı var.',
               links=[]),
    'nrb': dict(lead='Yasal bir düzenleme ya da lisans gerektirmeyen mesleklerde denklik başvurusu. Süreci A’dan Z’ye seninle birlikte yönetiriz.',
                what=_RECOG_STEPS,
                who='Örneğin bilgisayar programcısı, veri analisti, yatırım danışmanı, araştırma asistanı, bilgisayar destek teknisyeni, meteorolog, oyun geliştirici. '
                    'Bu mesleklerde denklik her zaman zorunlu değil ama işe alımda büyük avantaj sağlar. Mesleki eğitimle (meslek lisesi, kalfa, usta) gidiyorsan birçok vize türü için tam denklik gerekiyor.',
                out='Yetkili kurumun karar yazısı (Anerkennungsbescheid): tam denklik, kısmi denklik ya da ret. Kurum, belgeler tamamlandıktan sonra üç ay içinde karar verir ve bu süreyi bir kez uzatabilir.',
                links=[('hizmetler/mesleki-denklik', 'Mesleki denklik hizmeti ve meslek kontrolü'), ('rehber/almanya-mesleki-denklik', 'Almanya mesleki denklik rehberi: belgeler, süre, ücret')]),
    'rb': dict(lead='Yasayla korunan mesleklerde diplomanı ya da meslek belgeni Almanya’da tanıtma ve kabul ettirme süreci. Bu mesleklerde denklik olmadan çalışamazsın.',
               what=_RECOG_STEPS,
               who='Sağlık (doktor, hemşire, fizyoterapist), eğitim (öğretmen, pedagog), hukuk (avukat, noter), imza yetkisi gerektiren mühendislik ve mimarlık. '
                   'Bu mesleklerde belirli eğitim şartları, sınavlar ya da bir meslek kurumunun yetkilendirmesi gerekebilir.',
               out='Yetkili kurumun karar yazısı. Önemli farklar çıkarsa kurum bir telafi tedbiri belirler: uyum süreci (Anpassungslehrgang), yeterlilik sınavı (Eignungsprüfung) ya da bazı sağlık meslekleri için bilgi sınavı (Kenntnisprüfung).',
               links=[('hizmetler/mesleki-denklik', 'Mesleğin denklik gerektiriyor mu? Kontrol et'), ('rehber/almanyada-hemsire-olarak-calismak', 'Almanya’da hemşire olarak çalışmak: denklik ve dil')]),
    'firsat': dict(lead='Fırsat Kartı (Chancenkarte), iş sözleşmen olmadan Almanya’ya gidip orada iş araman için verilen oturum izni. Bu paket başvurunu baştan sona destekler.',
                   what=['Başvuru formunu doldururuz.', 'Sana özel gerekli belgelerin listesini çıkarırız.', 'Uygunluğunu (tam denklik ya da puan sistemi) ve başvuru stratejini birlikte belirleriz.',
                         'Vize dosyasının hazırlığında rehberlik ederiz.'],
                   who='Almanya’da tam denkliği olan diploması bulunanlar ya da puan sisteminde en az 6 puan toplayabilenler (bu yolda en az A1 Almanca ya da B2 İngilizce gerekir). '
                       'İş arama süresince geçimini göstermen gerekir: bloke hesapta 2026 için ayda en az 1.091 € net ya da bir taahhütname.',
                   out='Kart ilk aşamada en fazla bir yıl için verilir. Bu sürede iş arayabilir, haftada 20 saate kadar yan işte çalışabilirsin. İş bulunca yabancılar dairesinden uygun oturum iznine geçersin. '
                       'Diplomanın denkliği gerekiyorsa mesleki denklik paketi ayrıca sunulur.',
                   links=[('hizmetler/firsat-karti', 'Fırsat Kartı başvuru hizmeti'), ('rehber/firsat-karti-sartlari', 'Fırsat Kartı şartları ve puan tablosu')]),
    'is': dict(lead='Almanya’da bir işverenle iş sözleşmesi yapman için iş arama sürecini seninle birlikte, adım adım yönettiğimiz paket.',
               what=['Profil analizi yapar, niteliğine göre sana uygun iş ilanlarıyla eşleştiririz.', 'Alman standartlarında CV ve ön yazı (Anschreiben) hazırlarız.',
                     'Başvurularını aktif olarak yönetiriz: partner ağlarımız ve resmî portallar üzerinden.', 'Mülakatlara hazırlanman için koçluk yaparız.', 'Teklif ve sözleşme aşamasında danışmanlık veririz.'],
               who='Almanya’ya iş sözleşmesiyle gitmek isteyenler. Düzenlenmiş bir meslekteysen işe başlamak için denklik de gerekir.',
               out='Amaç güçlü bir dosya ve doğru pozisyon eşleşmesi. İş teklifi aldığında çalışma vizesine başvurursun; üniversite mezunuysan ve maaş eşiği tutuyorsa bu Mavi Kart olabilir.',
               links=[('hizmetler/ise-yerlestirme', 'Almanya’da işe yerleştirme hizmeti'), ('rehber/almanya-mavi-kart', 'Mavi Kart şartları ve 2026 maaş eşikleri'), ('meslekler', 'Mesleklere göre örnek ilanlar')]),
    'diploma': None, 'dil': None,
}
# Fee schedule sections: (h2, one-line purpose, package keys). Denklik is split into its two packages here.
SVC_STAGES = [('Başlangıç: kişisel Almanya yol haritası', 'Nereden başlayacağını bilmiyorsan', ['yol']),
              ('Mesleki denklik ve diploma denkliği ücreti', 'Diploman Almanya’da tanınsın', ['rb', 'nrb', 'diploma']),
              ('Almanya’da iş bulma: işe yerleştirme ve CV', 'Almanya’da işveren bul', ['is', 'cv']),
              ('Vize: Fırsat Kartı başvurusu ve dil kursu vizesi', 'Almanya’ya giriş izni', ['firsat', 'dil'])]
# "Which package fits me?" guidance: a situation and the packages that match it (our reading of the package scopes).
SVC_FIT = [('Nereden başlayacağımı bilmiyorum.', ['yol'], 'Önce ücretsiz göç analizi; ayrıntılı plan istersen yol haritası paketi.'),
           ('Hemşire, doktor, fizyoterapist ya da öğretmenim; Almanya’da mesleğimi yapmak istiyorum.', ['rb', 'is'], 'Denklik şart. İşvereni de bizimle aramak istersen işe yerleştirme.'),
           ('Mesleğim düzenlenmemiş; Almanya’da bir işverenle çalışmak istiyorum.', ['is', 'nrb'], 'İşe yerleştirme. Denklik zorunlu değil ama işe alımda avantaj.'),
           ('İş teklifim yok; Almanya’ya gidip orada iş aramak istiyorum.', ['firsat', 'cv'], 'Fırsat Kartı başvurusu ve Almanca CV.'),
           ('Kendim başvuracağım; sadece Almanca CV ve motivasyon mektubu lazım.', ['cv'], ''),
           ('Önce dil kursuyla Almanya’ya gitmek istiyorum.', ['dil'], 'Şartları ön görüşmede konuşuruz.')]


def services():
    """Fee schedule (Preisliste): a 'which package fits me' table, then every package with scope, audience, outcome and price,
    grouped by journey stage; a total calculator and the fee FAQ below."""
    p = Page('hizmetler')
    def row(k):
        x, s = PKG[k], SVC_TXT[k]
        img = 'denklik' if k in ('rb', 'nrb') else k
        detail = ''
        if s:
            what = ''.join(f'<li>{w}</li>' for w in s['what'])
            links = ' · '.join(f'<a class="usa-link" href="{p.u(r)}">{t}</a>' for r, t in s['links'])
            detail = (f'<p>{s["lead"]}</p><p class="margin-bottom-0"><b>Ne yapıyoruz?</b></p><ul class="usa-list margin-top-05">{what}</ul>'
                      f'<p><b>Kime uygun?</b> {s["who"]}</p><p><b>Sonunda elinde ne olur?</b> {s["out"]}</p>' + (f'<p>{links}</p>' if links else ''))
        return (f'<li class="ap-fee"><img src="{p.a("img/q/" + img + ".webp")}" alt="" width="96" height="96" loading="lazy" decoding="async">'
                f'<div class="ap-fee__t"><h3 id="paket-{k}">{x["t"]}</h3>{detail}</div><p class="ap-fee__p">{eur(x["p"])}</p></li>')
    groups = ''.join(f'<section class="ap-feeg" aria-labelledby="fg-{i}"><h2 id="fg-{i}"><b>{i + 1}</b> {n} <small>{d}</small></h2><ul>{"".join(row(k) for k in ks)}</ul></section>' for i, (n, d, ks) in enumerate(SVC_STAGES))
    def fit_row(sit, ks, note):
        pk = '<br>'.join(f'<a class="usa-link" href="#paket-{k}">{PKG[k]["t"]}</a>' for k in ks) + (f'<br><small>{note}</small>' if note else '')
        return (f'<tr><th scope="row" data-label="Durumun">{sit}</th><td data-label="Sana uygun paket">{pk}</td>'
                f'<td data-label="Liste fiyatı">{" + ".join(eur(PKG[k]["p"]) for k in ks)}</td></tr>')
    fit = ''.join(fit_row(*r) for r in SVC_FIT)
    faq = ''.join(f'<div class="ap-fq"><h3>{FQ[k][1]}</h3><p>{FQ[k][2]}</p></div>' for k in ['ucretler', 'belgeler', 'baslangic'])
    body = f'''<div class="grid-container padding-bottom-8">
{head_block('Hizmetler', 'Almanya danışmanlık hizmetleri ve fiyatları', f'Almanya’da çalışmak için {len(PKGS)} paket sunuyoruz ve her birini ayrı alabilirsin. Aşağıda her paketin ne içerdiğini, kime uygun olduğunu ve sonunda elinde ne olacağını bulursun. Fiyatlar liste fiyatıdır; net fiyat ücretsiz ön görüşmeden sonra yazılı teklifle verilir, aşamaya göre bölünebilen planlar var.')}
<div class="grid-row grid-gap-lg"><div class="desktop:grid-col-8">
<section class="margin-bottom-6" aria-labelledby="uygun"><h2 id="uygun">Hangi paket bana uygun?</h2>
<p>Durumuna en yakın satırı bul. Bu bir yön gösterir; sana özel planı ücretsiz göç analizinde birlikte çıkarırız.</p>
<table class="usa-table usa-table--borderless usa-table--stacked width-full"><caption class="usa-sr-only">Duruma göre uygun paketler</caption>
<thead><tr><th scope="col">Durumun</th><th scope="col">Sana uygun paket</th><th scope="col">Liste fiyatı</th></tr></thead><tbody>{fit}</tbody></table></section>
{groups}
<div class="margin-top-6" id="hesapla">{quote(p, title='Birden fazla paketin toplamını hesapla', intro='Hedefini seç ya da paketleri tek tek işaretle; tahmini toplam yanda görünür.')}</div>
<section class="margin-top-6" aria-labelledby="fsss"><h2 id="fsss">Ücretler, taksit ve belgeler hakkında</h2>{faq}</section>
</div><aside class="desktop:grid-col-4"><div class="ap-aside">{start_btn(p, 'Ücretsiz göç analizi iste', 'usa-button usa-button--big ap-full')}
{guide_list(p, GUIDES[:5], 'Okumadan karar verme', 'h2')}</div></aside></div></div>'''
    ld = [{'@context': 'https://schema.org', '@type': 'OfferCatalog', 'name': 'AvrupaPro hizmet paketleri', 'url': p.canon(), 'provider': {'@id': ORG_ID},
           'itemListElement': [dict(ld_offer(p.canon(), x['t'], x['p']), itemOffered={'@type': 'Service', 'name': x['t'], 'provider': {'@id': ORG_ID},
                                                                                     **({'description': SVC_TXT[x['k']]['lead']} if SVC_TXT.get(x['k']) else {})}) for x in PKGS]},
          ld_faq(['ucretler', 'belgeler', 'baslangic'])]
    return p, layout(p, 'Almanya Danışmanlık Paketleri ve Fiyatları | AvrupaPro',
                     'Mesleki denklik 1.000-1.200 €, işe yerleştirme 5.500 €, Fırsat Kartı 1.000 €, CV 150 €. Her paket ne içerir, kime uygun, sonunda elinde ne olur?', body,
                     crumbs=[('Ana sayfa', ''), ('Hizmetler', 'hizmetler')], ld=ld)


def svc_md(p, src):
    """Guide-style Markdown inside service pages; site-absolute links become page-relative, as on guide pages."""
    return re.sub(r'href="/([^"]*)"', lambda m: 'href="' + p.u(m.group(1).strip('/')) + '"', md_html(src))


def svc_faq(items):
    """Page-specific FAQ rows: (id, question, answer, category); an id that is a FAQ key reuses the shared answer."""
    return [(k, FQ[k][1], FQ[k][2], CAT_OF[k]) if k in FQ and q is None else (k, q, a, c) for k, q, a, c in items]


# Facts on the three service pages come from avrupapro.com (prices, package contents) and the rehber/*.md guides (official sources).
REC_FAQ = svc_faq([
    ('tr-basvuru', 'Denklik başvurusu Türkiye’den yapılabilir mi?', 'Evet. Denklik başvurusu hakkı vatandaşlığa ve ikamet yerine bağlı değildir. AB dışı vatandaş olarak Almanya’da çalışmak istediğini belgelemen gerekir: iş vizesi başvurusu ya da bir işverenle yazışma gibi.', 'Denklik'),
    ('denklik-zorunlu', None, None, None),
    ('denklik-ne-kadar', 'Denklik ne kadar sürer?', 'Kurum en geç bir ay içinde başvurunun ulaştığını ve eksik belge olup olmadığını bildirir. Belgeler tamamlandıktan sonra yasal karar süresi üç aydır; kurum bu süreyi gerekçe göstererek bir kez uzatabilir. Resmî portal, pratikte sürenin 3-4 ay olduğunu belirtiyor.', 'Denklik'),
    ('kismi-denklik', 'Kısmi denklik alırsam Almanya’da çalışabilir miyim?', 'Düzenlenmemiş bir meslekte kısmi denklikle çalışabilirsin, düzenlenmiş bir meslekte çalışamazsın. Eksikleri bir uyum eğitimi ya da kurumun belirlediği telafi tedbiriyle kapatıp tam denklik istersin.', 'Denklik'),
    ('kurum-ucreti', 'Denklik için kuruma ne kadar ödenir?', 'Ücreti yetkili kurum belirler ve mesleğe göre değişir. Resmî sayfalar “birkaç yüz euro” diyor; Make it in Germany’nin 2022 tarihli bülteninde 100 € ile 600 € arası bir aralık geçiyor. Tercüme ve onaylı suret masrafları bu ücrete dahil değildir.', 'Ücret ve güvenlik'),
    ('almanca', None, None, None),
])

JOB_FAQ = svc_faq([
    ('is-bulma', None, None, None),
    ('mavi-teklif', 'Mavi Kart için iş teklifi şart mı?', 'Evet. Mavi Kart’a işsiz başvurulamaz; en az altı ay süreli bir iş sözleşmesi ya da bağlayıcı bir iş teklifi gerekir. 2026 için brüt yıllık maaş eşiği genel olarak 50.700 €, darboğaz meslekleri ve son üç yılda mezun olanlar için 45.934,20 €.', 'Vize ve kartlar'),
    ('teklifsiz', 'İş teklifim yoksa Almanya’ya gidip iş arayabilir miyim?', 'Evet, Fırsat Kartı ile. Bu iş arama izni ilk aşamada en fazla bir yıl için verilir. Başvurmak için tam denklik ya da puan sisteminde en az 6 puan ve geçimini karşılayabildiğinin kanıtı gerekir.', 'Vize ve kartlar'),
    ('almanca', None, None, None),
    ('rb-calisma', 'Denklik bitmeden düzenlenmiş meslekte çalışabilir miyim?', 'Hemşirelik, doktorluk ya da öğretmenlik gibi düzenlenmiş mesleklerde denklik olmadan bu mesleği icra edemezsin. Denklik ortaklığı vizesiyle (Anerkennungspartnerschaft) ise denklik almadan Almanya’ya gidip süreci orada çalışırken tamamlamak mümkün.', 'Denklik'),
    ('ucretler', None, None, None),
])

OPP_FAQ = svc_faq([
    ('fk-dil', 'Fırsat Kartı için Almanca şart mı?', 'Puan yolunda en az A1 Almanca ya da en az B2 İngilizce gerekir. Tam denklik yolunda dil belgesi göstermek zorunda değilsin, ama Almanca bilmek iş bulma şansını belirgin şekilde artırır.', 'Almanca'),
    ('fk-para', 'Fırsat Kartı için ne kadar para göstermem gerekiyor?', 'Bloke hesapla (Sperrkonto) kanıtlıyorsan 2026 için ayda en az 1.091 € net. Alternatif olarak Almanya’da birinin masraflarını üstlendiğini resmî olarak beyan ettiği taahhütname (Verpflichtungserklärung) de olur. Tutar yıllık güncellenebilir.', 'Vize ve kartlar'),
    ('fk-calisma', 'Fırsat Kartı ile Almanya’da çalışabilir miyim?', 'İş ararken bir ya da birden fazla yan işte toplam haftada 20 saate kadar çalışabilir, her işverende en fazla iki hafta deneme çalışması yapabilirsin. İş bulduğunda yabancılar dairesine uygun oturum izni için başvurursun.', 'Vize ve kartlar'),
    ('fk-sure', 'Fırsat Kartı ne kadar geçerli?', 'İlk aşamada en fazla bir yıl. İşin nitelikli istihdam şartlarını karşılıyor ama başka bir oturum iznine uygun değilsen kart iki yıla kadar uzatılabilir.', 'Vize ve kartlar'),
    ('fk-nereye', 'Türkiye’den Fırsat Kartı başvurusu nereye yapılır?', 'Alman Dışişleri Bakanlığı’nın Konsolosluk Hizmet Portalı (digital.diplo.de) üzerinden online yapılır. Uzun süreli vize randevularında Almanya’nın Türkiye’deki temsilcilikleri iDATA ile çalışır.', 'Vize ve kartlar'),
    ('ucretler', None, None, None),
])


def recognition():
    p = Page('hizmetler/mesleki-denklik')
    opts = '<option value="">Seç ya da yaz</option>' + ''.join(f'<option value="{c}|{n}">{n}</option>' for n, c in CHECK) + '<option value="x|Listede yok">Listede yok</option>'
    sig = ''.join(f'<div class="usa-radio"><input class="usa-radio__input usa-radio__input--tile" id="sig-{v}" type="radio" name="sig" value="{v}"><label class="usa-radio__label" for="sig-{v}">{t}</label></div>' for v, t in [('evet', 'Evet'), ('hayir', 'Hayır'), ('bilmiyorum', 'Bilmiyorum')])
    checker = f'''<section class="ap-check" id="kontrol" aria-labelledby="kontrol-h" data-check data-cta="{p.u('ucretsiz-goc-analizi')}">
  <h2 id="kontrol-h" class="margin-top-0">Mesleğin denklik gerektiriyor mu?</h2>
  <form class="usa-form usa-form--large" onsubmit="return false"><label class="usa-label" for="meslek">Mesleğin</label><span class="usa-hint" id="meslek-hint">Yazmaya başla: örneğin hemşire, öğretmen, elektrikçi</span>
    <div class="usa-combo-box" data-placeholder="Mesleğini yaz"><select class="usa-select" name="meslek" id="meslek" aria-describedby="meslek-hint" data-meslek>{opts}</select></div>
    <fieldset class="usa-fieldset margin-top-3" data-sig hidden><legend class="usa-legend">İmza yetkisi gerektiren bir işte mi çalışacaksın?</legend>{sig}</fieldset></form>
  <div data-check-out aria-live="polite" class="margin-top-3"></div>
</section>'''
    rb_items = ''.join(f'<li class="usa-icon-list__item"><div class="usa-icon-list__icon text-primary">{p.icon(ic)}</div><div class="usa-icon-list__content"><b>{a}</b> {b}</div></li>'
                       for ic, a, b in [('local_hospital', 'Sağlık:', 'doktor, hemşire, fizyoterapist vb.'), ('school', 'Eğitim:', 'öğretmen, pedagog'), ('account_balance', 'Hukuk:', 'avukat, noter'), ('construction', 'Mühendislik ve mimarlık:', 'imza yetkisi gerekiyorsa')])
    nrb_items = ''.join(f'<li class="usa-icon-list__item"><div class="usa-icon-list__icon text-green">{p.icon("check_circle")}</div><div class="usa-icon-list__content">{t}</div></li>'
                        for t in ['Bilgisayar programcısı, veri analisti, oyun geliştirici', 'Bilimsel araştırmacı, araştırma asistanı, meteorolog', 'Yatırım danışmanı, bilgisayar destek teknisyeni'])
    compare = f'''<ul class="usa-card-group">
  <li class="usa-card tablet:grid-col-6"><div class="usa-card__container ap-cmp ap-cmp--rb"><div class="usa-card__header"><span class="usa-tag ap-tag ap-tag--rb">Denklik şart</span><h3 class="usa-card__heading margin-top-1">Düzenlenmiş meslekler</h3></div>
    <div class="usa-card__body"><p>Yasayla korunur. Almanya’da bu işi yapmak için belirli bir yeterlilik şarttır; yabancı diplomayla denklik almadan çalışılamaz ve kural olarak meslek izni de gerekir.</p><ul class="usa-icon-list">{rb_items}</ul></div>
    <div class="usa-card__footer"><p class="ap-price__n ap-price__n--sm">{eur(1200)}</p></div></div></li>
  <li class="usa-card tablet:grid-col-6"><div class="usa-card__container ap-cmp ap-cmp--nrb"><div class="usa-card__header"><span class="usa-tag ap-tag ap-tag--nrb">Denklik zorunlu değil</span><h3 class="usa-card__heading margin-top-1">Düzenlenmemiş meslekler</h3></div>
    <div class="usa-card__body"><p>Özel bir yasal düzenleme ya da lisans gerektirmez. Denklik zorunlu değil, ama işe alımda büyük avantaj sağlar.</p><ul class="usa-icon-list">{nrb_items}</ul></div>
    <div class="usa-card__footer"><p class="ap-price__n ap-price__n--sm">{eur(1000)}</p></div></div></li></ul>'''
    intro = svc_md(p, '''Başvurunun sonunda yetkili kurum sana bir karar yazısı (Anerkennungsbescheid) gönderir. Karar her zaman belirli bir Alman referans mesleğine (Referenzberuf) göre verilir: kurum diplomanı ve eğitim içeriğini bu meslekle karşılaştırır, iş deneyimini de hesaba katar.

Doktorluk, hemşirelik ya da öğretmenlik gibi düzenlenmiş mesleklerde denklik olmadan Almanya’da çalışamazsın. Düzenlenmemiş mesleklerde denklik zorunlu değil, ama işe alımda büyük avantaj sağlar ve bazı vize türlerinde istenir. Başvuruyu Türkiye’den yapabilirsin; denklik başvurusu hakkı vatandaşlığa ve ikamet yerine bağlı değildir.''')
    nuance = svc_md(p, '''- **Vize için denklik gerekebilir.** Make it in Germany’ye göre Türk vatandaşı olarak üniversite diplomanla düzenlenmemiş bir meslekte çalışacaksan çoğu zaman tam denklik yerine anabin’de olumlu kayıt ya da bir Statement of Comparability yeterli olur. Mesleki eğitimle (meslek lisesi, kalfalık, ustalık) gidiyorsan birçok vize türü için tam denklik gerekir.
- **Mühendislik:** “Ingenieur” unvanını kullanman gerekiyorsa meslek düzenlenmiş sayılır, gerekmiyorsa düzenlenmemiş.''')
    docs = svc_md(p, '''Genel liste aşağıda; senin dosyan için nihai listeyi yetkili kurum belirler:

- Başvuru formu (yoksa Almanca yazılı dilekçe)
- Kimlik belgesi veya pasaport
- Diploma ya da meslek belgesi (tercümeli)
- Ders içeriklerini ve süresini gösteren transkript veya diploma eki (tercümeli)
- Almanca, tablo hâlinde kısa özgeçmiş
- İş deneyimi belgeleri (tercümeli)
- Daha önce başvuru yapıp yapmadığına dair yazılı beyan
- Almanya’da çalışma niyetinin kanıtı (AB dışı vatandaşlar için; iş vizesi başvurusu, işverenle yazışma gibi)
- Mesleğe göre: sağlık raporu, adli sicil kaydı, belirli seviyede Almanca belgesi

Tercümeler kamuya atanmış ya da yeminli tercümanlarca yapılmalı. Bazı kurumlar yurt dışında atanmış tercümanların çevirisini kabul etmez; Türkiye’de tercüme yaptırmadan önce kuruma sor. Belgeler genelde kopya ya da elektronik olarak gönderilir, asıl istenirse onaylı suret yollanır.''')
    authority = svc_md(p, '''Başvuru, mesleğine ve çalışmak istediğin şehre göre değişen bir yetkili kuruma (zuständige Stelle) yapılır. Bu bir kamu kurumu, bir daire ya da bir meslek odası olabilir. Hangisinin sana baktığını resmî [Anerkennungs-Finder](https://www.anerkennung-in-deutschland.de/en/interest/finder/profession) aracıyla bulabilirsin. Araç sırayla şunları sorar:

1. Mesleğin (Türkiye’deki diplomanın karşılığı olan Alman meslek adı)
2. Almanya’da çalışmak istediğin yer
3. Profilin (vatandaşlık gibi bilgiler)

Sonuç sayfasında referans meslek, mesleğin düzenlenmiş olup olmadığı, yetkili kurum, ücret bilgisi ve istenen belgeler yer alır.''')
    proc = process([('Referans mesleği belirle', 'Türkiye’deki diplomanın Almanya’daki karşılığı olan meslek adını bulursun. Kurumun kararı bu meslek üzerinden verilir.'),
                    ('Yetkili kurumu bul', 'Kurum mesleğine ve çalışacağın şehre göre değişir. Anerkennungs-Finder kurumu, ücreti ve belge listesini gösterir.'),
                    ('Belgeleri topla ve tercüme ettir', 'Diploma, transkript ve deneyim belgeleri yeminli tercümanla çevrilir. Tercümenin kabul edilip edilmeyeceğini önceden kuruma sorarsın.'),
                    ('Başvuruyu gönder', 'Dosya genelde kopya ya da elektronik olarak gider. AB dışı vatandaş olarak Almanya’da çalışma niyetini de belgelersin.'),
                    ('Karar yazısını al', 'Kurum en geç bir ay içinde eksik belge olup olmadığını bildirir. Dosya tamamlandıktan sonra yasal karar süresi üç aydır; kurum bunu gerekçe göstererek bir kez uzatabilir.')])
    outcome = svc_md(p, '''Karar üç şekilde çıkabilir: tam denklik, kısmi denklik ya da ret. Tam denklikte diploman Alman referans mesleğiyle eşdeğer sayılır. Önemli farklar çıkarsa ne olacağı meslek türüne göre değişir:

- **Düzenlenmemiş meslekte kısmi denklik:** Karar yazısında eksik alanlar listelenir. Bu eksikleri bir uyum eğitimiyle (Anpassungsqualifizierung) kapatır, ardından ek başvuruyla (Folgeantrag) tam denklik istersin. Kısmi denklikle düzenlenmemiş bir meslekte çalışabilirsin.
- **Düzenlenmiş meslekte farklar:** Kurum bir telafi tedbiri (Ausgleichsmaßnahme) belirler. Bu, en fazla üç yıl süren bir uyum süresi (Anpassungslehrgang), bir yeterlilik sınavı (Eignungsprüfung) ya da AB dışından gelen bazı sağlık meslekleri için bilgi sınavı (Kenntnisprüfung) olabilir. Tedbir tamamlanmadan bu meslekte çalışamazsın.

AB dışından gelen doktor, diş hekimi ve eczacılar normalde doğrudan bilgi sınavına yönlendirilir; ebeler ve hemşireler bu yolu seçebilir. Eksiklerini Almanya’da kapatmak için ayrı bir oturum izni de mümkün. Hemşireler için yolun tamamı: [Almanya’da hemşire olarak çalışmak rehberi](/rehber/almanyada-hemsire-olarak-calismak/).''')
    service = svc_md(p, '''Ücretsiz ön görüşmede mesleğinin düzenlenmiş olup olmadığına ve hangi paketin sana uyduğuna birlikte bakarız. Paketin kapsamı:

- **Belgelerin toplanması ve kontrolü:** Hangi belgenin gerektiğini çıkarır, topladığın belgeleri kontrol ederiz.
- **Dosya hazırlığı:** Başvuru dosyasını Alman kurumlarının istediği format ve standartlara uygun hazırlarız. Böylece ret ve gecikme riski azalır.
- **Doğru kuruma başvuru:** Dosyanı mesleğine ve şehrine göre yetkili kuruma yönlendiririz.
- **Başvuru takibi:** Resmî yazışmaları takip eder, evrak onaylarını ve gelişmeleri sana bildiririz.

| Paket | Kimin için | Fiyat |
|---|---|---|
| Mesleki denklik (düzenlenmiş meslek) | Sağlık, eğitim, hukuk; imza yetkili mühendislik ve mimarlık | 1.200 € |
| Mesleki denklik (düzenlenmemiş meslek) | Örneğin bilgisayar programcısı, veri analisti, meteorolog | 1.000 € |

Denklikten sonra iş arayacaksan [işe yerleştirme hizmetine](/hizmetler/ise-yerlestirme/), iş teklifin olmadan Almanya’ya gitmek istiyorsan [Fırsat Kartı başvurusuna](/hizmetler/firsat-karti/) bakabilirsin. Tüm paketler ve fiyatlar [hizmetler sayfasında](/hizmetler/).''')
    body = f'''<div class="grid-container padding-bottom-8">
{journey('hizmetler/mesleki-denklik')}
{head_block('Hizmetler', 'Almanya mesleki denklik (Anerkennung) başvurusu', 'Denklik, Türkiye’de aldığın meslek eğitiminin Almanya’daki bir referans meslekle eşdeğer olup olmadığının yetkili kurum tarafından resmî olarak tespit edilmesi. Burada mesleğinin denklik gerektirip gerektirmediğini, hangi belgelerin istendiğini ve hizmetin neleri kapsadığını görürsün.')}
<div class="grid-row grid-gap-lg"><div class="desktop:grid-col-8">
<section class="ap-def" aria-labelledby="nedir"><h2 id="nedir" class="margin-top-0">Mesleki denklik nedir, ne işe yarar?</h2>{intro}</section>
{checker}
<h2>Düzenlenmiş ve düzenlenmemiş meslek farkı</h2>{compare}
<div class="usa-prose margin-top-3">{nuance}</div>
<section class="usa-prose margin-top-6" aria-labelledby="belgeler-h"><h2 id="belgeler-h">Almanya denklik başvurusu için gerekli belgeler</h2>{docs}</section>
<section class="usa-prose margin-top-6" aria-labelledby="kurum-h"><h2 id="kurum-h">Denklik başvurusu hangi kuruma yapılır?</h2>{authority}</section>
<h2 class="margin-top-6">Mesleki denklik nasıl alınır? Başvurudan karara 5 adım</h2>{proc}
<div class="usa-summary-box margin-y-4" role="region" aria-labelledby="sure"><div class="usa-summary-box__body"><h3 class="usa-summary-box__heading" id="sure">Ne kadar sürer, kurum ne kadar ücret alır?</h3><div class="usa-summary-box__text"><p class="margin-0">Yasal karar süresi, dosya tamamlandıktan sonra üç ay; resmî portal pratikte 3-4 ay sürdüğünü söylüyor. Kurumun ücreti mesleğe göre değişir: resmî sayfalar “birkaç yüz euro” diyor, Make it in Germany’nin 2022 bülteninde 100 € ile 600 € arası bir aralık geçiyor. Tercüme, onaylı suret ve telafi tedbirleri bu ücrete dahil değil.</p></div></div></div>
<section class="usa-prose margin-top-6" aria-labelledby="sonuc-h"><h2 id="sonuc-h">Sonuç: tam denklik, kısmi denklik ya da ret</h2>{outcome}</section>
<section class="usa-prose margin-top-6" aria-labelledby="kapsam-h"><h2 id="kapsam-h">AvrupaPro mesleki denklik hizmeti neleri kapsar?</h2>{service}</section>
{PRICE_NOTE}
<p>Kaynaklar ve ayrıntılar: <a class="usa-link" href="{p.u('rehber/almanya-mesleki-denklik')}">Almanya’da mesleki denklik nasıl alınır rehberi</a>. Bilgiler resmî kaynaklardan 2 Aralık 2026’da kontrol edildi.</p>
<div class="margin-top-6">{help_center(p, items=REC_FAQ, title='Mesleki denklik hakkında sık sorulanlar', aside=False)}</div>
</div><aside class="desktop:grid-col-4"><div class="ap-aside">{start_btn(p, 'Denklik için görüşme iste', 'usa-button usa-button--big ap-full')}
{sidenav(p, 'Denklik şart olan meslekler', [('meslekler/hemsire', 'Hemşire olarak Almanya’da çalışmak'), ('meslekler/fizyoterapist', 'Fizyoterapist olarak Almanya’da çalışmak'), ('meslekler/ergoterapist', 'Ergoterapist olarak Almanya’da çalışmak'), ('meslekler', 'Tüm meslekler')])}
{sidenav(p, 'Sonraki adım', [('hizmetler/ise-yerlestirme', 'Almanya’da iş bulma desteği'), ('hizmetler/firsat-karti', 'Fırsat Kartı başvurusu'), ('hizmetler', 'Tüm paketler ve fiyatlar')])}
{related_guides(p)}</div></aside></div>
</div>'''
    ld = [ld_service(p, 'Mesleki denklik', 'Almanya’da mesleki denklik (Anerkennung) başvurusu: belgelerin toplanması ve kontrolü, kurumların istediği formatta dosya, yetkili kuruma başvuru ve takip.',
                     [(PKG['rb']['t'], 1200), (PKG['nrb']['t'], 1000)]), ld_faq(pairs=[(q, a) for _, q, a, _ in REC_FAQ])]
    return p, layout(p, 'Almanya Mesleki Denklik Başvurusu ve Belgeler | AvrupaPro',
                     'Almanya’da mesleki denklik nasıl alınır: meslek düzenlenmiş mi, hangi belgeler, hangi kurum, kısmi denklik ne demek? Hizmet 1.200 € ya da 1.000 €.', body,
                     crumbs=[('Ana sayfa', ''), ('Hizmetler', 'hizmetler'), ('Mesleki denklik', 'hizmetler/mesleki-denklik')], ld=ld)


def placement():
    p = Page('hizmetler/ise-yerlestirme')
    proc = process([('Profil analizi', f'Mesleğini, deneyimini ve hedefini birlikte değerlendiririz. Diploman düzenlenmiş bir meslekteyse (sağlık, eğitim, hukuk gibi) önce denklik gerekir; bunu bu aşamada netleştiririz. Denklik ayrı bir pakettir: <a class="usa-link" href="{p.u("hizmetler/mesleki-denklik")}">mesleki denklik başvurusu</a>.'),
                    ('Alman standartlarında CV ve ön yazı (Anschreiben)', 'Paylaştığımız formu doldurarak kariyer hedefini, eğitimini ve iş deneyimini iletirsin. Bu bilgilerle Europass standartlarında Almanca CV (Lebenslauf) ve sana özel bir ön yazı hazırlarız.'),
                    ('Aktif başvuru yönetimi', 'Niteliğine göre sana en uygun ilanlarla eşleştirir, başvuruları partner ağlarımız ve resmî portallar üzerinden yönetiriz. Sürecin her aşamasını seninle paylaşırız.'),
                    ('Mülakat koçluğu', 'İşverenle görüşmelere birlikte hazırlanırız. Kişiye özel kariyer koçluğu paketin parçasıdır.'),
                    ('Teklif ve sözleşme danışmanlığı', f'Gelen teklifi ve iş sözleşmesini birlikte değerlendiririz. Mavi Kart ile gideceksen sözleşmenin en az altı ay sürmesi ve brüt maaşın 2026 eşiğini karşılaması gerekir: genel olarak yıllık 50.700 €, darboğaz meslekleri ve yeni mezunlar için 45.934,20 € (<a class="usa-link" href="{p.u("rehber/almanya-mavi-kart")}">Mavi Kart şartları</a>).')])
    fit = svc_md(p, '''İşe yerleştirme, Almanya’ya bir iş teklifiyle gitmek isteyenler için. Türkiye’den iş arayıp somut bir teklif aldığında doğrudan çalışma vizesine başvurabilirsin. Mavi Kart’a da işsiz başvurulamaz: her durumda bir iş sözleşmesi ya da bağlayıcı bir iş teklifi gerekir.

| | İşe yerleştirme | Fırsat Kartı |
|---|---|---|
| Ne zaman uygun? | Türkiye’den iş arayıp teklif almak istiyorsan | Teklifin olmadan Almanya’da aramak istiyorsan |
| Sonuç | İş teklifiyle çalışma vizesi ya da Mavi Kart | İlk aşamada en fazla 1 yıllık iş arama izni |
| AvrupaPro paketi | 5.500 € | 1.000 € |

Hangisinin sana uyduğunu [ücretsiz göç analizinde](/ucretsiz-goc-analizi/) birlikte karşılaştırırız. Fırsat Kartı’nın kapsamı için [Fırsat Kartı başvuru desteği](/hizmetler/firsat-karti/) sayfasına bakabilirsin.''')
    bring = svc_md(p, '''- **Diploma ve deneyim belgeleri:** Diploman, transkriptin ve mezuniyetten sonraki iş deneyimini gösteren belgeler.
- **Denklik (düzenlenmiş meslekteysen):** Hemşirelik, doktorluk, öğretmenlik gibi mesleklerde denklik olmadan çalışamazsın. Mesleğinin durumunu [meslekler sayfasında](/meslekler/) görebilirsin.
- **Üniversite diploması için anabin kaydı:** Mavi Kart için üniversiten anabin’de H+ (ya da bölümünle birlikte H+/-) olarak listelenmeli; anabin çıktısı vize için kanıt olarak yeterli. Kayıt yoksa ZAB’dan Zeugnisbewertung istenir, ücreti 208 €.
- **Almanca:** Başlamak için şart değil, ama meslek ve vize türüne göre B1-B2 gerekebilir. Örneğin hemşirelikte meslek izni için B2 Almanca isteniyor.''')
    cv = svc_md(p, '''CV ve motivasyon mektubu paketi, başvurularını kendin yapmak isteyenler için. İşe yerleştirme ise başvuruları da birlikte yürüttüğümüz tam paket.

| | CV ve motivasyon mektubu | İşe yerleştirme |
|---|---|---|
| Fiyat | 150 € | 5.500 € |
| Europass standartlarında Almanca CV | Var | Var |
| Sana özel motivasyon mektubu / ön yazı | Var | Var |
| Profil analizi | Yok | Var |
| Başvuruların yönetimi | Başvuruları sen yaparsın | Partner ağları ve resmî portallar üzerinden birlikte |
| Mülakat koçluğu | Yok | Var |
| Teklif ve sözleşme danışmanlığı | Yok | Var |

CV paketine işverenlere gönderilecek e-posta metni de dahil. Paketi ayrıca almak istersen fiyatı aşağıdaki hesaplamada görürsün.''')
    body = f'''<div class="grid-container padding-bottom-8">
{journey('hizmetler/ise-yerlestirme')}
{head_block('Hizmetler', 'Almanya’da iş bulma desteği: işe yerleştirme paketi', 'Türkiye’den Almanya’da iş arıyorsan bu paket başvurunu baştan sona birlikte yürütür: profil analizi, Almanca CV ve ön yazı, başvuru yönetimi, mülakat koçluğu, teklif ve sözleşme danışmanlığı. Amaç güçlü bir dosya ve doğru pozisyon eşleşmesi.')}
<div class="grid-row grid-gap-lg"><div class="desktop:grid-col-8">
<h2 class="margin-top-0">İşe yerleştirme paketi neleri kapsar? 5 adım</h2>{proc}
<section class="usa-prose margin-top-6" aria-labelledby="kime-h"><h2 id="kime-h">Bu paket kimin için: iş teklifiyle mi, Fırsat Kartı ile mi?</h2>{fit}</section>
<section class="usa-prose margin-top-6" aria-labelledby="hazirlik-h"><h2 id="hazirlik-h">Almanya’da iş başvurusundan önce hazırlaman gerekenler</h2>{bring}</section>
<section class="usa-prose margin-top-6" aria-labelledby="cv-h"><h2 id="cv-h">CV paketi (150 €) mı, işe yerleştirme (5.500 €) mı?</h2>{cv}</section>
</div>
<aside class="desktop:grid-col-4"><div class="ap-aside">{start_btn(p, 'İş bulma için görüşme iste', 'usa-button usa-button--big ap-full')}
{sidenav(p, 'Yolculukta', [('hizmetler/mesleki-denklik', 'Önceki adım: mesleki denklik başvurusu'), ('hizmetler/firsat-karti', 'Alternatif: Fırsat Kartı ile iş arama'), ('meslekler', 'Mesleğe göre Almanya’da çalışmak')])}
{related_guides(p)}</div></aside></div>
<div class="margin-top-6">{job_board(p, 'Almanya’da örnek iş ilanları')}</div>
<div class="margin-top-8">{quote(p, preset=('is',), title='İşe yerleştirme fiyatı', intro='İşe yerleştirme seçili geldi; CV ve ön yazı bu pakete dahil. Diğer paketleri de açabilirsin.', presets=False)}</div>
<div class="margin-top-8">{help_center(p, items=JOB_FAQ, title='Almanya’da iş bulma hakkında sık sorulanlar')}</div>
</div>'''
    ld = [ld_service(p, 'İşe yerleştirme', 'Almanya’da iş bulma desteği: profil analizi, Europass standartlarında Almanca CV ve ön yazı, başvuru yönetimi, mülakat koçluğu, teklif ve sözleşme danışmanlığı.', [(PKG['is']['t'], 5500)]),
          ld_faq(pairs=[(q, a) for _, q, a, _ in JOB_FAQ])]
    return p, layout(p, 'Almanya’da İş Bulma Desteği: İşe Yerleştirme | AvrupaPro',
                     'Almanya’da iş bulma desteği: profil analizi, Almanca CV ve Anschreiben, başvuru yönetimi, mülakat koçluğu, sözleşme danışmanlığı. Paket 5.500 €, CV 150 €.', body,
                     crumbs=[('Ana sayfa', ''), ('Hizmetler', 'hizmetler'), ('İşe yerleştirme', 'hizmetler/ise-yerlestirme')], ld=ld, data=dict(jobs=jobs_data(p)))


def opportunity():
    p = Page('hizmetler/firsat-karti')
    items = [('verified', 'Denklik kararı ya da anabin / Zeugnisbewertung sonucu'), ('translate', 'Dil belgesi (en az A1 Almanca ya da B2 İngilizce)'), ('work', 'İş deneyimi belgeleri'),
             ('star', 'Puan kriterlerini kanıtlayan belgeler'), ('account_balance', 'Bloke hesap ya da taahhütname')]
    tiles = ''.join(f'<div class="usa-checkbox"><input class="usa-checkbox__input usa-checkbox__input--tile" id="rd-{i}" type="checkbox"><label class="usa-checkbox__label" for="rd-{i}"><span class="ap-tile__row"><span class="ap-ic ap-ic--sm">{p.icon(ic)}</span><span class="ap-tile__t">{t}</span></span></label></div>' for i, (ic, t) in enumerate(items))
    ready = f'''<form class="usa-form usa-form--large ap-ready" data-ready onsubmit="return false"><fieldset class="usa-fieldset"><legend class="usa-legend usa-legend--large">Başvuru dosyan ne kadar hazır?</legend>
  <span class="usa-hint">Elinde olanları işaretle. Puan hesabı değildir; hangi yolun sana uyduğunu ön görüşmede birlikte değerlendiririz.</span><div class="ap-ready__grid">{tiles}</div></fieldset>
  <div class="ap-ready__bar ap-ready__bar--ink margin-top-3" aria-hidden="true"><span>{TRF} Türkiye</span><span class="ap-ready__tr"><b data-ready-bar></b></span><span>Almanya {DEF}</span></div><p class="text-bold" data-ready-txt aria-live="polite"></p></form>'''
    what = svc_md(p, '''Fırsat Kartı, Alman Oturum Kanunu’nun 20a maddesine dayanan bir iş arama izni. AB ve EFTA dışından gelenlerin Almanya’da işverenlerle doğrudan tanışmasını, nitelikli bir iş ya da denklik için gereken bir uyum programı bulmasını kolaylaştırmak için var.

Almanya’ya gitmenin tek yolu değil. Türkiye’den iş arayıp somut bir teklif alırsan doğrudan çalışma vizesine başvurabilirsin; bunun için [Almanya’da iş bulma desteğine](/hizmetler/ise-yerlestirme/) bak. Fırsat Kartı, teklifin olmadan sahada aramak istediğinde işe yarar. İş bulmuş olanlar için yol Mavi Kart: [Mavi Kart şartları rehberi](/rehber/almanya-mavi-kart/).''')
    req = svc_md(p, '''AB veya EFTA vatandaşı değilsen iki yoldan birini kullanırsın:

**1. yol: Tam denklik.** Yurt dışında aldığın mesleki ya da akademik diploman Almanya’da tam olarak tanınmışsa bu yoldasın. Puan sistemine girmezsin, dil belgesi göstermek zorunda değilsin. Diplomanın denkliği yoksa [mesleki denklik başvurusu](/hizmetler/mesleki-denklik/) ile başlayabilirsin.

**2. yol: Puan sistemi.** Tam denkliğin yoksa şunların hepsi gerekir:

- Mesleki ya da akademik eğitimini tamamlamış olman ve diplomanın Türkiye’de resmî olarak tanınması
- Mesleki eğitimse eğitim süresinin en az iki yıl olması
- Üniversite diploması için anabin’de olumlu sonuç ya da Zeugnisbewertung; mesleki eğitim için olumlu bir “Digitale Auskunft zur Berufsqualifikation”
- En az A1 Almanca ya da en az B2 İngilizce
- Puan sisteminde en az 6 puan

**Her iki yolda da** iş arama süresince geçimini karşılayabileceğini göstermen gerekir: bloke hesapta (Sperrkonto) 2026 için ayda en az 1.091 € net ya da Almanya’da birinin verdiği taahhütname (Verpflichtungserklärung). Tutar yıllık güncellenebildiği için başvurudan hemen önce yeniden kontrol et.''')
    points = svc_md(p, '''Puan sistemi yalnızca 2. yolda geçerli. Toplamda en az 6 puan gerekir ve her puanı belgeyle kanıtlaman istenir.

| Kriter | Puan |
|---|---|
| Diplomanın kısmi denklik alması (düzenlenmiş meslekte uyum tedbiri şartı olsa da) | 4 |
| Diplomanın eleman açığı olan bir meslekte olması | 1 |
| Son 5 yılda en az 2 yıl mesleki deneyim | 2 |
| Son 7 yılda en az 5 yıl mesleki deneyim | 3 |
| Almanca A2 / B1 / B2 ve üzeri | 1 / 2 / 3 |
| İngilizce C1 ve üzeri ya da ana dil | 1 |
| 35 yaşını doldurmamış olmak | 2 |
| 35 ile 40 yaş arası | 1 |
| Son 5 yılda Almanya’da kesintisiz en az 6 ay yasal kalış (turistik ve ziyaret amaçlı kalışlar sayılmaz) | 1 |
| Eşinin ya da partnerinin de Fırsat Kartı şartlarını karşılaması | 1 |

Örnek: 33 yaşındasın (2 puan), son 5 yılda 3 yıl deneyimin var (2 puan) ve Almanca B1 belgen var (2 puan). Toplam 6 puan eder. Deneyim puanı, diplomanın alanındaki ve mezuniyetten sonraki deneyim için verilir.''')
    rights = svc_md(p, '''- **Süre:** Kart ilk aşamada en fazla bir yıllığına verilir. Bu sürede iş arayabilir ya da serbest çalışmaya yönelebilirsin.
- **Yan iş:** Bir ya da birden fazla yarı zamanlı işte toplam haftada 20 saate kadar çalışabilirsin.
- **Deneme çalışması:** Her işverende en fazla iki hafta deneme çalışması yapabilirsin.
- **İş bulunca:** Yabancılar dairesine (Ausländerbehörde) nitelikli istihdam, mesleki eğitim, denklik ya da serbest meslek için uygun oturum iznine başvurursun. İşin nitelikli istihdam şartlarını karşılıyor ama başka bir oturum iznine uygun değilsen Fırsat Kartı iki yıla kadar uzatılabilir.

Başvuru, Alman Dışişleri Bakanlığı’nın Konsolosluk Hizmet Portalı (digital.diplo.de) üzerinden online yapılır. Uzun süreli vize randevularında temsilcilikler iDATA ile çalışır; ailenle gidiyorsan kaydı grup olarak yapman istenir.''')
    split = svc_md(p, '''| AvrupaPro’nun yaptığı | Senin yaptığın |
|---|---|
| Hangi yolun (tam denklik ya da puan) sana uyduğunu ön görüşmede birlikte değerlendirmek | Diploma, deneyim ve dil belgelerini temin etmek |
| Sana özel gerekli belge listesini çıkarmak | Puan kriterlerini kanıtlayan belgeleri toplamak |
| Başvuru formunu doldurmak | Bloke hesabı açmak ya da taahhütname ayarlamak |
| Başvuru için profesyonel destek | Ön görüşmede durumunu eksiksiz paylaşmak |

Diplomanın denkliği gerekiyorsa mesleki denklik paketi ayrıca sunulur: düzenlenmiş meslekte 1.200 €, düzenlenmemiş meslekte 1.000 €. Almanya’da iş başvurularına hazırlık için CV ve motivasyon mektubu paketi (150 €) eklenebilir.''')
    body = f'''<div class="grid-container padding-bottom-8">
{journey('hizmetler/firsat-karti')}
{head_block('Hizmetler', 'Fırsat Kartı (Chancenkarte) başvurusu: şartlar ve destek', 'Fırsat Kartı, iş sözleşmen olmadan Almanya’ya gidip orada iş araman için verilen bir oturum izni. Başvurmak için ya tam denkliğin ya da puan sisteminde en az 6 puanın olmalı. Bu sayfada şartları, puan tablosunu ve 1.000 €’luk başvuru paketinin neleri kapsadığını bulursun.')}
<div class="grid-row grid-gap-lg"><div class="desktop:grid-col-8">
<section class="usa-prose" aria-labelledby="fk-nedir"><h2 id="fk-nedir" class="margin-top-0">Fırsat Kartı nedir, kime uygun?</h2>{what}</section>
<section class="usa-prose margin-top-6" aria-labelledby="fk-sart"><h2 id="fk-sart">Fırsat Kartı şartları: iki başvuru yolu</h2>{req}</section>
<section class="usa-prose margin-top-6" aria-labelledby="fk-puan"><h2 id="fk-puan">Fırsat Kartı puan tablosu: 6 puan nasıl toplanır?</h2>{points}</section>
<section class="usa-prose margin-top-6" aria-labelledby="fk-hak"><h2 id="fk-hak">Fırsat Kartı ile neler yapabilirsin, başvuru nereden yapılır?</h2>{rights}</section>
<h2 class="margin-top-6">Başvuru öncesi kontrol listesi</h2>
{ready}
<section class="usa-prose margin-top-6" aria-labelledby="fk-paket"><h2 id="fk-paket">Fırsat Kartı başvuru paketi (1.000 €) neleri kapsar?</h2>{split}</section>
<p class="margin-top-3">Tüm ayrıntılar ve resmî kaynaklar: <a class="usa-link" href="{p.u('rehber/firsat-karti-sartlari')}">Fırsat Kartı şartları rehberi</a>. Bilgiler resmî kaynaklardan 2 Aralık 2026’da kontrol edildi.</p>
</div><aside class="desktop:grid-col-4"><div class="ap-aside">{start_btn(p, 'Fırsat Kartı için görüşme iste', 'usa-button usa-button--big ap-full')}
{sidenav(p, 'Yolculukta', [('hizmetler/mesleki-denklik', 'Mesleki denklik başvurusu'), ('hizmetler/ise-yerlestirme', 'Almanya’da iş bulma desteği'), ('hizmetler', 'Tüm paketler ve fiyatlar')])}
{related_guides(p)}</div></aside></div>
<div class="margin-top-6">{quote(p, preset=('firsat',), title='Fırsat Kartı başvuru fiyatı', intro='Fırsat Kartı seçili geldi. CV ya da yol haritası da ekleyebilirsin.', presets=False)}</div>
<div class="margin-top-8">{help_center(p, items=OPP_FAQ, title='Fırsat Kartı hakkında sık sorulanlar')}</div>
</div>'''
    ld = [ld_service(p, 'Fırsat Kartı başvuru desteği', 'Fırsat Kartı (Chancenkarte) başvurusu: uygun yolun değerlendirilmesi, kişiye özel belge listesi, başvuru formunun doldurulması ve başvuru için profesyonel destek.', [(PKG['firsat']['t'], 1000)]),
          ld_faq(pairs=[(q, a) for _, q, a, _ in OPP_FAQ])]
    return p, layout(p, 'Fırsat Kartı (Chancenkarte) Başvuru Desteği | AvrupaPro',
                     'Fırsat Kartı şartları: tam denklik ya da en az 6 puan, A1 Almanca ya da B2 İngilizce, aylık 1.091 € geçim kanıtı. Başvuru paketi 1.000 €: form ve belge listesi.', body,
                     crumbs=[('Ana sayfa', ''), ('Hizmetler', 'hizmetler'), ('Fırsat Kartı', 'hizmetler/firsat-karti')], ld=ld)


SECTOR_TXT = {'Sağlık': ('Sağlık meslekleri: denklik ve meslek izni şart', 'Hemşire, fizyoterapist ve ergoterapist düzenlenmiş meslekler: Almanya’da çalışmak için diplomanın tanınması ve kural olarak meslek izni gerekir. Yol genelde denklik başvurusuyla başlar; başvuruyu Türkiye’den yapabilirsin.'),
              'Lojistik': ('Lojistik: tır şoförü ve depo görevlisi', 'İki meslekte de denklik zorunlu değil. Tır şoförlüğünde asıl şart CE ehliyeti ve Code 95; bunları işverenin yanında Almanya’da tamamlamanı sağlayan özel bir vize yolu var. Depo işinde iş teklifiyle çalışma vizesi ya da Fırsat Kartı öne çıkıyor.'),
              'Teknik/Üretim': ('Teknik meslekler: elektrikçi ve fiber optik teknisyeni', 'Düzenlenmemiş meslekler, ama meslek lisesi, kalfa ya da usta belgesiyle gidiyorsan resmî kaynaklara göre birçok vize türü tam denklik istiyor. Belgenin hangi Alman meslekle karşılaştırılacağını yetkili kurum belirler.'),
              'Gastronomi': ('Gastronomi: aşçı ve barista', 'Denklik zorunlu değil; mesleki eğitimin belgeliyse denklik vize için gerekebilir. Barista gibi müşteriyle konuşulan işlerde Almanca bilgisi işe alımda belirleyici olabilir.')}


def jobs_hub():
    p = Page('meslekler')
    how = ('<ol class="usa-list"><li><b>Mesleğini bul.</b> Aşağıda meslekler sektöre göre gruplu; her birinde denklik şart mı, hangi Almanca seviyesi gerekiyor, hangi vizeyle gidilir sorularının cevabı var.</li>'
           '<li><b>Meslek sayfasını aç.</b> Adım adım yol haritasını, avrupapro.com’daki örnek ilanı ve o meslek için uygun paketleri fiyatlarıyla görürsün.</li>'
           f'<li><b>Mesleğin listede yoksa</b> <a class="usa-link" href="{p.u("hizmetler/mesleki-denklik", "kontrol")}">denklik kontrolünü</a> dene ya da <a class="usa-link" href="{p.u("ucretsiz-goc-analizi")}">ücretsiz göç analizi iste</a>.</li></ol>')
    secs = ''
    for sec, _ in SECTORS:
        h, intro = SECTOR_TXT[sec]
        items = ''.join(f'<li><a href="{p.u("meslekler/" + j["slug"])}"><b>Almanya’da {tr_lower(j["t"])} olarak çalışmak</b>'
                        f'<span>{JOB_TXT[j["slug"]]["lead"].split(". ")[0].rstrip(".")}. Örnek ilan: {j["city"]}, {j["wage"]}.</span></a></li>' for j in JOBS if j['sector'] == sec)
        sid = 'sektor-' + tr_lower(sec).replace('/', '-').replace('ğ', 'g').replace('ı', 'i').replace('ü', 'u').replace('ş', 's').replace('ç', 'c').replace('ö', 'o')
        secs += f'<section class="margin-top-6" aria-labelledby="{sid}"><h2 id="{sid}">{h}</h2><p>{intro}</p><ul class="ap-glist">{items}</ul></section>'
    body = f'''<div class="grid-container padding-bottom-8">
{head_block('Meslekler', 'Mesleğe göre Almanya’da çalışmak', 'Her meslekte yol farklı: hemşire için denklik ve B2 Almanca şart, tır şoförü için CE ehliyeti ve Code 95, elektrikçi ya da aşçı için iş teklifi veya Fırsat Kartı. Mesleğini seç, sana uyan yolu ve örnek ilanı gör.')}
<section class="margin-top-4" aria-labelledby="nasil"><h2 id="nasil">Bu sayfa nasıl kullanılır?</h2>{how}</section>
{secs}
<div class="margin-top-8">{job_board(p, 'Haritada tüm örnek ilanlar', 'tum-ilanlar')}</div>
<div class="usa-alert usa-alert--info margin-top-5"><div class="usa-alert__body"><h2 class="usa-alert__heading">Mesleğin listede yok mu?</h2><p class="usa-alert__text">Bu sayfadaki dokuz meslek avrupapro.com’daki örnek ilanlardan geliyor; danışmanlık bunlarla sınırlı değil. <a class="usa-link" href="{p.u('hizmetler/mesleki-denklik', 'kontrol')}">Denklik kontrolünü dene</a> ya da <a class="usa-link" href="{p.u('ucretsiz-goc-analizi')}">ücretsiz göç analizi iste</a>.</p></div></div>
</div>'''
    ld = [{'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'Mesleğe göre Almanya yol haritaları',
           'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': f'Almanya’da {tr_lower(j["t"])} olarak çalışmak', 'url': p.canon('meslekler/' + j['slug'])} for i, j in enumerate(JOBS, 1)]}]
    return p, layout(p, 'Mesleğe Göre Almanya’da Çalışmak ve İlanlar | AvrupaPro',
                     'Hemşire, fizyoterapist, tır şoförü, elektrikçi, aşçı ve diğer meslekler için Almanya’da denklik, Almanca ve vize yolu; sektöre göre yol haritası ve örnek ilan.', body,
                     crumbs=[('Ana sayfa', ''), ('Meslekler', 'meslekler')], ld=ld, data=dict(jobs=jobs_data(p)))


def job_page(j):
    p = Page('meslekler/' + j['slug'])
    g = JOB_GROUP.get(j['slug'], 'nrb')
    G, X = GROUP_TXT[g], JOB_TXT[j['slug']]
    T, tl = j['t'], tr_lower(j['t'])
    qa = job_qa(j)
    pk = 'rb' if j['rb'] else 'nrb'
    facts = G['facts'] + [('trending_up', 'İlandaki ücret', j['wage'])]
    tiles = ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for ic, k, v in facts)
    bg = f' style="background-image:url(\'{p.a(j["img"])}\')"' if j.get('img') else ''
    mast = f'''<section class="ap-mh{' ap-mh--photo' if j.get('img') else ''}"{bg}><div class="grid-container"><div class="grid-row grid-gap-lg flex-align-center">
  <div class="desktop:grid-col-8"><span class="ap-cap ap-cap--light">Meslekler · {j['sector']}</span><h1 class="margin-top-05">Almanya’da {tl} olarak çalışmak</h1>
  <p class="usa-intro">{X['lead']}</p>
  <dl class="ap-factline">{tiles}</dl></div>
  <div class="desktop:grid-col-4"><figure class="ap-mini"><div class="ap-mini__box" data-glwrap><div class="ap-gl" data-gl="mini" data-ll="{CITY[j['city']][1]},{CITY[j['city']][0]}"></div><div class="ap-sm ap-gl-fallback"><img src="{p.a('maps/city-' + j['slug'] + '.webp')}" width="520" height="520" alt="{j['city']} haritası" loading="lazy" decoding="async"><span class="ap-gdot ap-gdot--c" aria-hidden="true"></span>{MAP_ATTR}</div></div><figcaption>{p.icon('location_on')} {j['city']} · örnek ilan</figcaption></figure></div>
</div></div></section>'''
    qtiles = ''.join(f'<div class="usa-radio"><input class="usa-radio__input usa-radio__input--tile" id="jq-{k}" type="radio" name="q" value="{k}"><label class="usa-radio__label" for="jq-{k}">{x["q"]}</label></div>' for k, x in enumerate(qa))
    widget = f'''<form class="usa-form usa-form--large ap-jobqa" data-jobqa='{json.dumps(qa, ensure_ascii=False).replace("'", "&#39;")}' onsubmit="return false"><fieldset class="usa-fieldset"><legend class="usa-legend usa-legend--large">Kısa cevap: aklındaki soru hangisi?</legend>{qtiles}</fieldset>
  <div data-jobqa-out aria-live="polite" class="margin-top-2"></div></form>'''
    guide = next((x for x in GUIDES if x['slug'] == JOB_GUIDE.get(j['slug'])), None)
    gl = (lambda txt: f'<p><a class="usa-link" href="{p.u("rehber/" + guide["slug"])}">{txt}</a></p>') if guide else (lambda txt: '')
    den_link = gl(guide['h1'] + ' (rehber, resmî kaynaklı)') if guide else f'<p><a class="usa-link" href="{p.u("rehber/almanya-mesleki-denklik")}">Almanya’da mesleki denklik rehberi</a></p>'
    paras = lambda xs: ''.join(f'<p>{x.replace("{T}", T)}</p>' for x in xs)
    visa_link = ('' if g in ('nurse', 'driver') else f'<p>Karşılaştırma için: <a class="usa-link" href="{p.u("rehber/firsat-karti-sartlari")}">Fırsat Kartı şartları</a> · <a class="usa-link" href="{p.u("rehber/almanya-mavi-kart")}">Mavi Kart şartları</a></p>')
    # Route steps differ per group: a regulated job starts with recognition, the driver route starts with an employer.
    first = (TRF, 'Ücretsiz göç analizi', f'<p>Ön analiz formuyla diplomanı, iş deneyimini ve Almanca seviyeni birlikte değerlendirir, {tl} olarak hangi yolun sana uyduğunu belirleriz.</p><p><a class="usa-link" href="{p.u("ucretsiz-goc-analizi")}">Ücretsiz göç analizi iste</a></p>')
    last = (DEF, f'{j["city"]} ya da başka bir şehirde işe başla', '<p>Gelen iş teklifini ve sözleşmeyi birlikte değerlendiririz.</p>')
    steps = {
        'nurse': [('2', 'Denklik ve meslek izni başvurusu', f'<p>Belgelerini toplar, eyaletteki yetkili makama göre dosyanı hazırlar ve başvurunu takip ederiz. Kısmi denklik gelirse Kenntnisprüfung ya da Anpassungslehrgang seçeneğini birlikte değerlendiririz.</p><p><a class="usa-link" href="{p.u("hizmetler/mesleki-denklik")}">Mesleki denklik (düzenlenmiş meslek, 1.200 €)</a></p>'),
                  ('3', 'B2 Almanca', '<p>Meslek izni için B2 belgesi gerekir; belgeyi denklik başvurusundan sonra da sunabilirsin.</p>'),
                  ('4', 'İşveren ve vize', f'<p>Tam denklikle çalışma vizesi; kısmi denklikle §16d tanınma vizesi ya da işverenle tanınma ortaklığı. Evrak listesini çıkarır, formları doldurur, randevuya kadar takip ederiz.</p><p><a class="usa-link" href="{p.u("hizmetler/ise-yerlestirme")}">İşe yerleştirme</a></p>')],
        'health': [('2', 'Denklik başvurusu', f'<p>Yetkili kurumu belirler, belgelerini toplar ve kontrol eder, başvurunu takip ederiz. Telafi tedbiri çıkarsa seçenekleri birlikte değerlendiririz.</p><p><a class="usa-link" href="{p.u("hizmetler/mesleki-denklik")}">Mesleki denklik (düzenlenmiş meslek, 1.200 €)</a></p>'),
                   ('3', 'CV ve başvurular', f'<p>Europass standardında Almanca CV, motivasyon mektubu ve işverene e-posta metnini hazırlar; başvuruları yönetir, mülakata hazırlarız.</p><p><a class="usa-link" href="{p.u("hizmetler/ise-yerlestirme")}">İşe yerleştirme</a></p>'),
                   ('4', 'Vize dosyası', '<p>Tam denklikle çalışma vizesi ya da denklik ortaklığı vizesi: evrak listesini çıkarır, formları doldurur, randevuya kadar takip ederiz.</p>')],
        'driver': [('2', 'İşveren ve § 24a sözleşmesi', f'<p>Alman nakliye firmalarına başvuru için Almanca CV ve motivasyon mektubunu hazırlarız. Ehliyet ve Code 95 yoksa sözleşmenin eğitimleri ve 15 aylık süreyi kapsaması gerekir.</p><p><a class="usa-link" href="{p.u("hizmetler/ise-yerlestirme")}">İşe yerleştirme</a></p>'),
                   ('3', 'Federal İş Ajansı onayı ve vize', '<p>Onay çıkınca çalışma amaçlı oturum izni için vize dosyanı hazırlar, randevuya kadar takip ederiz.</p>'),
                   ('4', 'Almanya’da ehliyet ve Code 95', '<p>İkamet kaydından sonra altı ay içinde ehliyetini çevirirsin (teorik ve pratik sınav), IHK’da Code 95 sınavına girersin. Bu sürede işveren seni örneğin depoda çalıştırabilir.</p>')],
        'nrb': [('2', 'Mesleki denklik (gerekirse)', f'<p>Denklik zorunlu değil, ama mesleki eğitimle gidiyorsan vize için tam denklik gerekebilir. Belgelerini toplar, doğru kuruma yönlendirir, başvurunu takip ederiz.</p><p><a class="usa-link" href="{p.u("hizmetler/mesleki-denklik")}">Mesleki denklik (düzenlenmemiş meslek, 1.000 €)</a></p>'),
                ('3', 'İş teklifi ya da Fırsat Kartı', f'<p>Teklif almak istiyorsan CV, başvuru ve mülakat aşamasını birlikte yürütürüz; Almanya’da aramak istiyorsan Fırsat Kartı başvurunu hazırlarız.</p><p><a class="usa-link" href="{p.u("hizmetler/ise-yerlestirme")}">İşe yerleştirme</a> · <a class="usa-link" href="{p.u("hizmetler/firsat-karti")}">Fırsat Kartı</a></p>'),
                ('4', 'Vize dosyası', '<p>Vize türünü belirler, gereken belgelerin listesini çıkarır, formları doldurur ve iDATA randevusuna kadar takip ederiz.</p>')],
    }[g]
    road = step_nav([first] + steps + [last], pre='yol')
    ad = f'''<article class="ap-post" aria-labelledby="ilan-t">
  <div class="ap-post__top">{f'<img src="{p.a(j["img"])}" alt="" width="96" height="96" loading="lazy">' if j.get('img') else ''}
    <div><p class="ap-post__src">Örnek ilan · avrupapro.com</p><h3 id="ilan-t">{j['ad_t']}</h3><p class="ap-post__meta">{j['city']} · {j['type']} · İlandaki ücret: <b>{j['wage']}</b></p></div></div>
  <p class="ap-post__txt">{j['ad']}</p>{f'<p class="ap-post__req">{j["req"]}</p>' if j.get('req') else ''}
  <p class="ap-post__note">Bu bir örnek ilandır, güncel açık pozisyon listesi değildir. <a class="usa-link" href="{p.u('meslekler')}">Diğer mesleklerdeki örnek ilanlar</a></p>
</article>'''
    pkgs = '<dl class="ap-svc">' + ''.join(f'<div><dt><a class="usa-link" href="{p.u(PKG[k].get("url", "hizmetler"))}">{PKG[k]["t"]}</a> · {eur(PKG[k]["p"])}</dt><dd>{why}</dd></div>' for k, why in G['pk']) + '</dl>'
    faq_pairs = job_faq(j)
    side_jobs = [('meslekler/' + x['slug'], x['t']) for s, _ in SECTORS for x in JOBS if x['sector'] == s]
    body = f'''{mast}
<div class="grid-container padding-bottom-8"><div class="grid-row grid-gap-lg"><div class="desktop:grid-col-8">
{widget}
<h2 class="margin-top-6">{T} olarak Almanya’da denklik şart mı?</h2>{paras(G['den'])}{den_link}
<h2 class="margin-top-6">{T} için hangi Almanca seviyesi gerekiyor?</h2><p>{G['lang']}</p>
<h2 class="margin-top-6">{T} olarak Almanya’ya hangi vizeyle gidilir?</h2><p>{G['visa']}</p>{visa_link}
<div class="usa-summary-box margin-y-4" role="region" aria-labelledby="dikkat"><div class="usa-summary-box__body"><h3 class="usa-summary-box__heading" id="dikkat">{T} için ayrıca bil</h3><div class="usa-summary-box__text"><p class="margin-0">{X['note']}</p></div></div></div>
<h2 class="margin-top-6">{T} için adım adım yol haritası</h2>{road}
<h2 class="margin-top-6">Almanya {tl} iş ilanı örneği</h2>{ad}
<h2 class="margin-top-6">{T} için uygun AvrupaPro paketleri</h2><p>Bu meslekte en çok işine yarayacak paketler ve neden işe yaradıkları. Kişiye özel yol haritası (100 €) ile başlayıp gerisine sonra karar verebilirsin.</p>{pkgs}
<p class="margin-top-2">Bilgiler resmî kaynaklardan derlenen <a class="usa-link" href="{p.u('rehber')}">Almanya’da çalışma rehberi</a> yazılarına dayanır; başvurudan önce güncel hâlini kontrol et.</p>
</div><aside class="desktop:grid-col-4"><div class="ap-aside">{start_btn(p, f'{T} için görüşme iste', 'usa-button usa-button--big ap-full')}
{sidenav(p, 'Diğer meslekler', side_jobs, current='meslekler/' + j['slug'])}
{related_guides(p)}</div></aside></div>
<div class="margin-top-6">{quote(p, preset=G['preset'], rb=pk if g != 'driver' else '', title=T + ' için ön teklif', intro='Bu meslek için uygun paketler seçili geldi. İstediğini çıkar ya da ekle.', presets=False)}</div>
<div class="margin-top-6">{help_center(p, title=f'{T} hakkında sık sorulanlar', items=[(f'soru-{i}', q, a, 'Bu meslek' if i <= 3 else 'Genel') for i, (q, a) in enumerate(faq_pairs, 1)])}</div>
</div>'''
    return p, layout(p, X['title'], X['desc'], body,
                     crumbs=[('Ana sayfa', ''), ('Meslekler', 'meslekler'), (T, 'meslekler/' + j['slug'])], ld=[ld_faq(pairs=faq_pairs)],
                     og_img=f'og/{j["slug"]}.jpg', og_alt=f'Almanya’da {tl} olarak çalışmak')


def faq_page():
    """Help-centre article list: topic index on the left, every answer visible under its topic heading, live search."""
    p = Page('sss')
    slug = lambda c: tr_lower(c).replace(' ', '-').replace('ç', 'c').replace('ğ', 'g').replace('ı', 'i').replace('ö', 'o').replace('ş', 's').replace('ü', 'u')
    toc = ''.join(f'<li><a href="#{slug(c)}">{c} <span>{len(ks)}</span></a></li>' for c, ks in FAQ_CAT)
    secs = ''.join(f'<section class="ap-fqs" id="{slug(c)}" aria-labelledby="{slug(c)}-h"><h2 id="{slug(c)}-h">{c}</h2>'
                   + ''.join(f'<div class="ap-fq" id="{k}" data-fq="{tr_lower(FQ[k][1] + " " + FQ[k][2])}"><h3>{FQ[k][1]}</h3><p>{FQ[k][2]}</p></div>' for k in ks) + '</section>'
                   for c, ks in FAQ_CAT)
    body = f'''<div class="grid-container padding-bottom-8">
{head_block('AvrupaPro', 'Almanya’da çalışma hakkında sık sorulan sorular', f'Mesleki denklik, Almanca seviyesi, iş bulma, vize ve ücretler hakkında en çok sorulan {len(FAQ)} soru. Cevaplar avrupapro.com bilgilerine ve resmî kaynaklardan derlediğimiz rehberlere dayanır.')}
<p>Ayrıntı istersen: <a class="usa-link" href="{p.u('rehber/almanya-mesleki-denklik')}">mesleki denklik rehberi</a> · <a class="usa-link" href="{p.u('rehber/firsat-karti-sartlari')}">Fırsat Kartı şartları</a> · <a class="usa-link" href="{p.u('rehber/almanya-mavi-kart')}">Mavi Kart şartları</a> · <a class="usa-link" href="{p.u('meslekler')}">mesleğe göre yol haritaları</a></p>
<div class="ap-fqsearch"><label class="usa-sr-only" for="fq-q">Sorularda ara</label><div class="ap-hc__box">{p.icon('search')}<input class="usa-input" id="fq-q" type="search" placeholder="Ara: denklik, Almanca, vize, ücret…" autocomplete="off" data-fqq></div>
  <p class="ap-fqcount" aria-live="polite" data-fqcount></p></div>
<div class="ap-fqgrid">
  <nav class="ap-fqtoc" aria-label="Konular"><p>Konular</p><ul>{toc}</ul></nav>
  <div><div data-fqlist>{secs}</div>
    <p class="ap-fqempty" data-fqempty hidden>Bu aramaya uyan soru yok.</p>
    <div class="ap-help ap-help--end"><h2>Cevabını bulamadın mı?</h2><p>Mesleğine ve hedefine göre ücretsiz ön görüşmede birlikte bakalım.</p>{start_btn(p, 'Ücretsiz göç analizi iste', 'usa-button')}</div></div>
</div></div>'''
    return p, layout(p, 'SSS: Almanya’da Çalışma, Denklik ve Vize | AvrupaPro',
                     'Denklik hangi meslekte zorunlu, ne kadar sürer, hangi Almanca seviyesi gerekir, Fırsat Kartı ile Mavi Kart farkı, vize ve paket ücretleri: sık sorulan sorular.', body,
                     crumbs=[('Ana sayfa', ''), ('Sık sorulan sorular', 'sss')], ld=[ld_faq([f[0] for f in FAQ])])


def about():
    p = Page('hakkimizda')
    m = MAPS['journey']
    d = 'M' + ' L'.join(f'{x},{y}' for x, y in m['pts']['arc'])
    ax, ay = m['pts']['ankara']
    dots = ''.join(f'<circle class="ap-ab__city" cx="{m["pts"][j["slug"]][0]}" cy="{m["pts"][j["slug"]][1]}" r="9" style="--i:{i}"/>' for i, j in enumerate(JOBS))
    hero_map = f'''<figure class="ap-ab__map" data-draw><div class="ap-ab__frame">
      <img src="{p.a('maps/journey.webp')}" width="{m['w']}" height="{m['h']}" alt="Ankara’dan Almanya’ya rota çizilmiş Avrupa haritası" decoding="async">
      <svg viewBox="0 0 {m['w']} {m['h']}" aria-hidden="true"><path class="ap-sm__route" d="{d}"/><path class="ap-ab__route" d="{d}" pathLength="1"/>{dots}
        <g class="ap-sm__origin"><circle cx="{ax}" cy="{ay}" r="12"/><text x="{ax + 20}" y="{ay + 36}">Ankara ofisi</text></g></svg>{MAP_ATTR}</div>
      <figcaption>Ankara ofisinden Almanya’daki örnek ilan şehirlerine</figcaption></figure>'''
    tiles = ''.join(f'''<a class="ap-mo__t{' ap-mo__t--big' if i == 0 else ''}" href="{p.u('meslekler/' + j['slug'])}"><img src="{p.a(j['img'])}" alt="{j['t']} iş başında" loading="lazy" decoding="async">
      <span class="ap-mo__cap"><b>{j['t']}</b><small>{j['city']} · {j['wage']}</small>{tag(j['rb'])}</span></a>''' for i, j in enumerate(JOBS))
    facts = [('Kimiz?', 'Almanya’ya taşınma ve çalışma süreçlerinde uzmanlaşmış bir danışmanlık platformuyuz. Her meslek grubuna göre özelleştirilmiş yol haritaları hazırlıyoruz.'),
             ('Misyonumuz', 'Doğru bilgi, doğru strateji ve eksiksiz hazırlık ile Almanya süreçlerini herkes için ulaşılabilir, anlaşılır ve stressiz hale getirmek.'),
             ('Vizyonumuz', 'Avrupa’da çalışmak veya yaşamak isteyen herkesin doğru yönlendirme ve profesyonel destek ile hedeflerine sorunsuz ulaşmasını sağlamak.')]
    values = ['Şeffaflık', 'Güven', 'Hız', 'Disiplin', 'Profesyonellik', 'Sürekli iletişim']
    links = {'Uzman kadro ile doğru yönlendirme': ('ucretsiz-goc-analizi', 'Ücretsiz göç analizi'), 'Avrupa standartlarında dosya hazırlığı': ('hizmetler/mesleki-denklik', 'Mesleki denklik'),
             'Denklik başvurusu yönetimi': ('hizmetler/mesleki-denklik', 'Denklik kontrolü'), 'İş bulma ve mülakat hazırlığı': ('hizmetler/ise-yerlestirme', 'İşe yerleştirme'),
             'Vize stratejisi ve evrak desteği': ('hizmetler/firsat-karti', 'Fırsat Kartı ve vize'), 'Sürekli iletişim ve takip kolaylığı': ('sss', 'Sık sorulan sorular')}
    why = ''.join(f'<li><span class="ap-why__n">{i:02d}</span><div><h3>{t}</h3><p>{txt}</p><a class="usa-link" href="{p.u(links[t][0])}">{links[t][1]}</a></div></li>' for i, (_, t, txt) in enumerate(PILLARS, 1))
    body = f'''<div class="grid-container">
<div class="grid-row grid-gap-lg flex-align-center ap-ab__hero">
  <div class="desktop:grid-col-5">{head_block('Hakkımızda', 'Türkiye’den Almanya’ya çalışma başvurularında danışmanlık', 'Mesleki denklik, iş başvuruları ve vize dosyası için danışmanlık veriyoruz. Ön görüşme Ankara ofisimizde ya da online yapılır.')}
    <p>Mesleğine ve başvuru amacına göre gerekli belgeleri belirliyoruz. Denklik, iş başvurusu ve vize dosyası için hangi hizmetleri alacağını ve ücretini ön görüşmeden sonra yazılı teklifle netleştiriyoruz.</p>
    {start_btn(p, 'Ücretsiz göç analizi iste', 'usa-button usa-button--big')}</div>
  <div class="desktop:grid-col-7">{hero_map}</div>
</div>
<section class="margin-top-8" aria-labelledby="mo-h"><h2 id="mo-h">Her meslek grubuna özel yol haritası</h2><p class="usa-intro margin-top-1">avrupapro.com’daki örnek ilanların meslekleri. Birine tıkla, yol haritasını gör.</p>
  <div class="ap-mo">{tiles}</div></section>
<section class="margin-top-8" aria-labelledby="ki-h"><h2 id="ki-h">AvrupaPro kimdir?</h2>
<dl class="ap-svc">{''.join(f'<div><dt>{t}</dt><dd>{d_}</dd></div>' for t, d_ in facts + [('Değerlerimiz', ', '.join(values).capitalize() + '. Her aşamada yanındayız.')])}</dl></section>
<section class="margin-top-8" aria-labelledby="nc-h"><h2 id="nc-h">Nasıl çalışıyoruz?</h2><p class="usa-intro margin-top-1">Her danışan için kişisel bir yol haritası çıkarıyor, gerisini o plana göre yürütüyoruz.</p>
{process([('Ücretsiz ön görüşme', 'Mesleğini, hedefini (iş, denklik ya da vize) ve zaman planını konuşuruz. Görüşme Ankara ofisimizde ya da online yapılır.'),
          ('Yazılı teklif', 'Hangi paketlere ihtiyacın olduğunu ve net fiyatı yazılı teklif olarak paylaşırız. Aşamaya göre bölünebilen planlar var.'),
          ('Dosya ve başvurular', 'Belgelerini toplar ve kontrol eder, doğru kuruma yönlendirir, formları doldururuz. Dosyayı Alman kurumlarının istediği format ve standartlara göre hazırlarız.'),
          ('Takip ve bilgilendirme', 'Sürecin her aşamasını seninle paylaşır, evrak onaylarını ve resmi gelişmeleri bildiririz. Belgelerin KVKK uyumlu süreçle yalnızca hizmet için kullanılır.')])}</section>
<section class="margin-top-8 padding-bottom-8" aria-labelledby="ny-h"><h2 id="ny-h">Hizmetlerimiz ve fiyatlar</h2><p class="usa-intro margin-top-1">avrupapro.com’daki paketler. Net fiyat ücretsiz ön görüşmeden sonra yazılı teklifle verilir.</p>
<dl class="ap-svc">{''.join(f'<div><dt><a class="usa-link" href="{p.u(k_.get("url", "hizmetler"))}">{k_["t"]}</a> · {eur(k_["p"])}</dt><dd>{k_["d"] or "Kapsamı ve sana uyup uymadığı ön görüşmede netleşir."}</dd></div>' for k_ in PKGS)}</dl>
<p class="margin-top-3">Mesleğine göre hangi adımların geçerli olduğunu <a class="usa-link" href="{p.u('meslekler')}">meslek sayfalarında</a>, resmî şartları <a class="usa-link" href="{p.u('rehber')}">Almanya’da çalışma rehberinde</a>, en çok sorulanları <a class="usa-link" href="{p.u('sss')}">sık sorulan sorularda</a> bulabilirsin.</p></section>
</div>'''
    ld = [ORG, {'@context': 'https://schema.org', '@type': 'AboutPage', '@id': p.canon() + '#webpage', 'name': 'AvrupaPro hakkında', 'url': p.canon(),
                'inLanguage': 'tr', 'about': {'@id': ORG_ID}, 'isPartOf': {'@id': WEB_ID}}]
    return p, layout(p, 'Hakkımızda: Almanya’da Çalışma Danışmanlığı | AvrupaPro',
                     'AvrupaPro, Almanya’da çalışmak isteyenlere mesleki denklik, iş bulma, vize ve Almanca CV desteği verir. Ön görüşme Ankara’da ya da online; paketler 100-5.500 €.', body,
                     crumbs=[('Ana sayfa', ''), ('Hakkımızda', 'hakkimizda')], ld=ld)


def wizard():
    p = Page('ucretsiz-goc-analizi')
    opts = '<option value="">Seç ya da yaz</option>' + ''.join(f'<option value="{n}">{n}</option>' for n, _ in CHECK) + '<option value="Diğer">Diğer (listede yok)</option>'
    goals = [('verified', 'Mesleki denklik'), ('work', 'İş bulma'), ('flight', 'Vize'), ('contact_page', 'Alman standartlarında CV')]
    levels = ['Hiç yok', 'A1-A2', 'B1-B2', 'C1 ve üstü']
    labels = ['Meslek', 'Hedef', 'Almanca', 'İletişim', 'Kontrol']
    seg = ''.join(f'<li class="usa-step-indicator__segment{" usa-step-indicator__segment--current" if i == 0 else ""}"{" aria-current=" + chr(34) + "true" + chr(34) if i == 0 else ""}><span class="usa-step-indicator__segment-label">{t}</span></li>' for i, t in enumerate(labels))
    gtiles = ''.join(f'<div class="usa-checkbox"><input class="usa-checkbox__input usa-checkbox__input--tile" id="g-{i}" type="checkbox" name="hedef" value="{t}"><label class="usa-checkbox__label" for="g-{i}"><span class="ap-tile__row"><span class="ap-ic ap-ic--sm">{p.icon(ic)}</span><span class="ap-tile__t">{t}</span></span></label></div>' for i, (ic, t) in enumerate(goals))
    ltiles = ''.join(f'<div class="usa-radio"><input class="usa-radio__input usa-radio__input--tile" id="l-{i}" type="radio" name="almanca" value="{l}"><label class="usa-radio__label" for="l-{i}">{l}</label></div>' for i, l in enumerate(levels))
    # What happens after the form, what to bring and what you get. Meeting place and the written quote come from the FAQ and
    # the rehber guides; the document list is the general recognition list from the official sources in the denklik guide.
    flow = process([
        ('Formu doldurursun', 'Mesleğini, ne için destek istediğini (denklik, iş bulma, vize ya da CV), Almanca seviyeni ve iletişim bilgini yazarsın.'),
        ('Ön görüşme yaparız', 'Görüşme Ankara ofisinde ya da online yapılır. Ön değerlendirme için Almanca bilmen gerekmez.'),
        ('Durumuna birlikte bakarız', 'Mesleğin Almanya’da düzenlenmiş mi ve denklik gerekiyor mu; iş teklifiyle mi, Fırsat Kartı ile mi gitmek sana uygun; hangi Almanca seviyesine ihtiyacın var ve zaman planın ne.'),
        ('Yol haritanı ve yazılı teklifini alırsın', 'Mesleğine, hedefine ve zaman planına göre kişisel yol haritan netleşir. Bir paketle devam etmek istersen net fiyatı yazılı teklif olarak paylaşırız; aşamaya göre bölünebilen planlar var.'),
    ])
    bring = ''.join(f'<li>{x}</li>' for x in ['Diploma ya da meslek belgen', 'Ders içeriklerini ve süresini gösteren transkript ya da diploma eki',
                                               'İş deneyimini gösteren belgeler', 'Varsa Almanca ya da İngilizce dil belgen', 'Varsa güncel CV’n', 'Pasaportun ya da kimlik belgen'])
    explain = f'''<section class="margin-top-8" aria-labelledby="analiz-ne"><h2 id="analiz-ne">Göç analizinde ne olur?</h2>{flow}</section>
<section class="margin-top-6" aria-labelledby="analiz-hazirlik"><h2 id="analiz-hazirlik">Görüşmeden önce neleri hazırlamalısın?</h2>
<p>Şunlar elindeyse yanında bulundur. Denklik ve vize başvurularında bu belgeler istenir; görüşmede hangisinin senin için gerektiğini birlikte netleştiririz.</p>
<ul class="usa-list">{bring}</ul>
<p>Denklik için istenen belgelerin tam listesi ve tercüme kuralları: <a class="usa-link" href="{p.u('rehber/almanya-mesleki-denklik')}">Almanya mesleki denklik rehberi</a>. Fırsat Kartı düşünüyorsan: <a class="usa-link" href="{p.u('rehber/firsat-karti-sartlari')}">Fırsat Kartı şartları ve puan tablosu</a>.</p></section>
<section class="margin-top-6" aria-labelledby="analiz-sonra"><h2 id="analiz-sonra">Analizden sonra hangi hizmetler var?</h2>
<p>Yol haritana göre ihtiyacın olan paketi seçersin: <a class="usa-link" href="{p.u('hizmetler/mesleki-denklik')}">mesleki denklik</a>, <a class="usa-link" href="{p.u('hizmetler/ise-yerlestirme')}">Almanya’da işe yerleştirme</a>, <a class="usa-link" href="{p.u('hizmetler/firsat-karti')}">Fırsat Kartı başvurusu</a> ya da Almanca CV ve motivasyon mektubu. Her paketin kapsamı ve fiyatı <a class="usa-link" href="{p.u('hizmetler')}">hizmetler ve fiyatlar</a> sayfasında.</p></section>
<section class="margin-top-6" aria-labelledby="analiz-sss"><h2 id="analiz-sss">Sık sorulan sorular</h2>{faq_acc(['almanca', 'ucretler', 'belgeler'], aid='analiz-acc')}</section>'''
    body = f'''<div class="grid-container padding-bottom-8"><div class="grid-row grid-gap-lg"><div class="desktop:grid-col-8">
<div class="usa-step-indicator usa-step-indicator--counters-sm margin-top-4" aria-label="Form adımları" data-wz-steps><ol class="usa-step-indicator__segments">{seg}</ol>
  <div class="usa-step-indicator__header"><p class="usa-step-indicator__heading"><span class="usa-step-indicator__heading-counter"><span class="usa-sr-only">Adım</span><span class="usa-step-indicator__current-step" data-wz-cur>1</span> <span class="usa-step-indicator__total-steps">/ {len(labels)}</span></span><span class="usa-step-indicator__heading-text" data-wz-title>Meslek</span></p></div></div>
<h1 class="margin-top-2">Ücretsiz Almanya göç analizi</h1><p class="usa-intro" data-intro>Dört kısa soru: mesleğin, hedefin, Almanca seviyen ve iletişim bilgin. Sonra seninle ön görüşme yapar, mesleğine ve hedefine göre kişisel yol haritanı birlikte çıkarırız.</p>
<form class="usa-form usa-form--large ap-wz" data-wizard novalidate onsubmit="return false">
  <div class="usa-form-group" data-step="meslek"><label class="usa-label ap-big-label" for="w-meslek">Mesleğin ne?</label><span class="usa-hint" id="w-meslek-hint">Yazmaya başla, listeden seç.</span>
    <span class="usa-error-message" data-err hidden>Mesleğini seç.</span>
    <div class="usa-combo-box" data-placeholder="Mesleğini yaz"><select class="usa-select" id="w-meslek" name="meslek" aria-describedby="w-meslek-hint">{opts}</select></div></div>
  <div class="usa-form-group" data-step="hedef" hidden><fieldset class="usa-fieldset"><legend class="usa-legend ap-big-label">Ne için destek istiyorsun?</legend><span class="usa-hint">Birden fazla seçebilirsin.</span>
    <span class="usa-error-message" data-err hidden>En az birini seç.</span><div class="ap-ready__grid">{gtiles}</div></fieldset></div>
  <div class="usa-form-group" data-step="almanca" hidden><fieldset class="usa-fieldset"><legend class="usa-legend ap-big-label">Almanca seviyen ne?</legend><span class="usa-hint">Almanca bilmeden de başlayabilirsin.</span>
    <span class="usa-error-message" data-err hidden>Birini seç.</span><div class="ap-ready__grid">{ltiles}</div></fieldset></div>
  <div class="usa-form-group" data-step="iletisim" hidden><fieldset class="usa-fieldset"><legend class="usa-legend ap-big-label">Sana nasıl ulaşalım?</legend>
    <span class="usa-error-message" data-err hidden>Adını ve telefonunu ya da e-postanı yaz.</span>
    <label class="usa-label" for="w-ad">Ad soyad</label><input class="usa-input" id="w-ad" autocomplete="name">
    <label class="usa-label" for="w-tel">Telefon</label><input class="usa-input" id="w-tel" type="tel" autocomplete="tel" inputmode="tel">
    <label class="usa-label" for="w-mail">E-posta</label><input class="usa-input" id="w-mail" type="email" autocomplete="email">
    <p class="usa-hint margin-top-2">KVKK uyumlu süreç yürütüyoruz. Bilgilerin yalnızca hizmet sunumu için kullanılır, iznin olmadan üçüncü kişilerle paylaşılmaz.</p></fieldset></div>
  <div data-step="kontrol" hidden><h2 class="ap-big-label">Cevaplarını kontrol et</h2><table class="usa-table usa-table--borderless width-full"><caption class="usa-sr-only">Cevapların</caption><tbody data-review></tbody></table></div>
  <div class="margin-top-4"><button type="button" class="usa-button usa-button--big" data-next>Devam et</button> <button type="button" class="usa-button usa-button--unstyled margin-left-2" data-prev hidden>Geri</button></div>
</form>
<div data-done hidden tabindex="-1"><div class="usa-alert usa-alert--success margin-top-4"><div class="usa-alert__body"><h2 class="usa-alert__heading">Talebin alındı</h2><p class="usa-alert__text">Mesleğine, hedefine ve zaman planına göre kişisel yol haritanı ön görüşmede birlikte çıkaracağız.</p></div></div>
  <h2>Beklerken</h2><ul class="usa-icon-list usa-icon-list--size-md"><li class="usa-icon-list__item"><div class="usa-icon-list__icon text-primary">{p.icon('event')}</div><div class="usa-icon-list__content"><a class="usa-link" href="{p.u('', 'webinar')}">Webinar duyurusu al</a>: tüm adımları canlı dinle.</div></li>
  <li class="usa-icon-list__item"><div class="usa-icon-list__icon text-primary">{p.icon('map')}</div><div class="usa-icon-list__content"><a class="usa-link" href="{p.u('meslekler')}">Mesleğine göre yol haritasına bak.</a></div></li></ul>
  <p class="text-base">Bu sayfa bir tasarım örneğidir; bilgiler hiçbir yere gönderilmez.</p></div>
{explain}
</div><aside class="desktop:grid-col-4"><div class="ap-aside margin-top-8">{sidenav(p, 'Merak ettiklerin', [('sss', 'Sık sorulan sorular'), ('hizmetler', 'Paketler ve fiyatlar'), ('hizmetler/mesleki-denklik', 'Mesleğin denklik gerektiriyor mu?')])}</div></aside></div></div>'''
    return p, layout(p, 'Ücretsiz Almanya Göç Analizi: Yol Haritanı Çıkar | AvrupaPro',
                     'Ücretsiz göç analizi: mesleğini, hedefini ve Almanca seviyeni yaz; Ankara ofisinde ya da online ön görüşmede yol haritanı ve teklifini birlikte çıkaralım.', body,
                     crumbs=[('Ana sayfa', ''), ('Ücretsiz göç analizi', 'ucretsiz-goc-analizi')], ld=[ld_faq(['almanca', 'ucretler', 'belgeler'])])


# ---------------------------------------------------------------- build
def copy_uswds_assets():
    """Copy only the USWDS images and fonts that the compiled CSS (and our markup) reference."""
    css = open(os.path.join(ROOT, 'build', 'uswds.css'), encoding='utf-8').read()
    refs = set(re.findall(r'url\("?\.\./((?:uswds-img|fonts)/[^")]+)"?\)', css))
    refs |= {'uswds-img/sprite.svg', 'uswds-img/usa-icons/close.svg', 'uswds-img/usa-icons-bg/search--white.svg'}
    n = 0
    for r in sorted(refs):
        if r.startswith('fonts/') and not r.startswith('fonts/public-sans/'):
            continue  # only Public Sans is used
        src = os.path.join(USWDS, 'img', r[len('uswds-img/'):]) if r.startswith('uswds-img/') else os.path.join(USWDS, r)
        if not os.path.exists(src):
            print('missing asset', r)
            continue
        dst = os.path.join(OUT, r)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if src.endswith('.svg'):  # Artifact hosting rejects SVGs with DTD declarations
            svg = re.sub(r'<!DOCTYPE[^>]*>', '', open(src, encoding='utf-8').read())
            open(dst, 'w', encoding='utf-8').write(svg)
        else:
            shutil.copy(src, dst)
        n += 1
    os.makedirs(os.path.join(OUT, 'assets'), exist_ok=True)
    shutil.copy(os.path.join(ROOT, 'build', 'uswds.css'), os.path.join(OUT, 'assets', 'uswds.css'))
    for f in ('uswds.min.js', 'uswds-init.min.js'):
        shutil.copy(os.path.join(USWDS, 'js', f), os.path.join(OUT, 'assets', f))
    for f in ('site.css', 'site.js'):
        shutil.copy(os.path.join(ROOT, f), os.path.join(OUT, 'assets', f))
    shutil.copy(os.path.join(ROOT, 'vendor', 'maplibre-gl.css'), os.path.join(OUT, 'assets', 'maplibre-gl.css'))
    os.makedirs(os.path.join(OUT, 'maps'), exist_ok=True)
    for f in os.listdir(MAPS_DIR):
        if f.endswith('.webp'):
            shutil.copy(os.path.join(MAPS_DIR, f), os.path.join(OUT, 'maps', f))
    return n


JOB_LINES = '\n'.join(f"- [Almanya’da {tr_lower(j['t'])} olarak çalışmak]({SITE}meslekler/{j['slug']}/): {JOB_TXT[j['slug']]['lead'].split('. ')[0].rstrip('.')}." for j in JOBS)
LLMS = f"""# AvrupaPro

> AvrupaPro, Almanya’ya taşınma ve çalışma süreçlerinde uzmanlaşmış bir danışmanlık platformudur. Almanya’da çalışma ya da yaşama hedefi olanlara mesleki denklik, iş bulma (vasıflı işçi), vize başvurusu ve Alman standartlarında CV (Lebenslauf) hazırlama hizmetleri sunar. Site Türkçedir, fiyatlar € ile verilir.

- Ön görüşme Ankara ofisinde ya da online yapılabilir.
- Net fiyat ücretsiz ön görüşmeden sonra yazılı teklifle verilir; aşamaya göre bölünebilen planlar vardır.

## Hizmetler
- [Paketler ve fiyatlar]({SITE}hizmetler/): 100 € ile 5.500 € arası paketler
- [Mesleki denklik]({SITE}hizmetler/mesleki-denklik/): düzenlenmiş meslek 1.200 €, düzenlenmemiş meslek 1.000 €; belgelerin toplanması, kontrolü, doğru kuruma yönlendirme, başvuru takibi
- [İşe yerleştirme]({SITE}hizmetler/ise-yerlestirme/): 5.500 €; profil analizi, Alman standartlarında CV ve ön yazı, başvuru yönetimi, mülakat koçluğu, teklif ve sözleşme danışmanlığı
- [Fırsat Kartı (Chancenkarte)]({SITE}hizmetler/firsat-karti/): 1.000 €; başvuru formu, gerekli belge listesi, profesyonel başvuru desteği
- CV ve motivasyon mektubu (Almanca, Europass): 150 €. Kişiye özel yol haritası / göç mentörlüğü: 100 €. Diploma denkliği: 600 €. Dil kursu vizesi: 1.500 €.

## Bilgiler
- Denklik şart olan meslekler: sağlık (doktor, hemşire, fizyoterapist vb.), eğitim (öğretmen, pedagog), hukuk (avukat, noter), imza yetkisi gerektiren mühendislik ve mimarlık. Düzenlenmemiş mesleklerde zorunlu değil, işe alımda avantaj sağlar.
- Denklik: yetkili kurum en geç bir ayda eksik belgeyi bildirir; belgeler tamamlanınca yasal karar süresi üç aydır (bir kez uzatılabilir). Süre meslek, eyalet ve belge hazırlığına göre değişir.
- Süreci başlatmak için Almanca şart değildir; meslek ve vize türüne göre B1-B2 gerekebilir. Hemşirelikte meslek izni için B2, Fırsat Kartı puan yolunda en az A1 Almanca (ya da B2 İngilizce) istenir.
- Tam süreç beş aşamadır: ücretsiz göç analizi, mesleki denklik, CV ve iş başvuruları, vize dosyası, Almanya’da işe başlama.
- Mavi Kart iş teklifi olan üniversite mezunları içindir (2026 eşiği yıllık brüt 50.700 €, bazı durumlarda 45.934,20 €); Fırsat Kartı iş sözleşmesi olmadan iş aramak içindir (en az 6 puan ya da tam denklik, aylık 1.091 € geçim kanıtı, en fazla 1 yıl).
- [Sık sorulan sorular]({SITE}sss/)

## Meslekler
- [Mesleğe göre yol haritaları]({SITE}meslekler/): her meslek sayfasında denklik, Almanca seviyesi, vize yolu, adım adım yol haritası, örnek ilan ve uygun paketler var. Sayfalardaki ilanlar örnek ilandır, güncel açık pozisyon listesi değildir.
{JOB_LINES}

## Rehber
- [Mesleki denklik (Anerkennung)]({SITE}rehber/almanya-mesleki-denklik/)
- [Fırsat Kartı şartları]({SITE}rehber/firsat-karti-sartlari/)
- [AB Mavi Kart şartları]({SITE}rehber/almanya-mavi-kart/)
- [Almanya'da hemşire olarak çalışmak]({SITE}rehber/almanyada-hemsire-olarak-calismak/)
- [Almanya'da tır şoförü olmak]({SITE}rehber/almanyada-tir-soforu-olmak/)

## Kurumsal
- [Hakkımızda]({SITE}hakkimizda/)
- [Ücretsiz göç analizi]({SITE}ucretsiz-goc-analizi/)
"""


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    pages = [home(), services(), recognition(), placement(), opportunity(), jobs_hub(), faq_page(), about(), wizard()] + [job_page(j) for j in JOBS]
    pages += ([guides_hub()] + [guide_page(g) for g in GUIDES]) if GUIDES else []
    for p, html in pages:
        assert '—' not in html, p.route
        d = os.path.join(OUT, p.route)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(html)
    n = copy_uswds_assets()
    # Self-contained build: icons, share images and every photo/video the pages use live under OUT.
    shutil.copytree(os.path.join(ROOT, 'static'), OUT, dirs_exist_ok=True)
    IMG = os.path.join(ROOT, '..', 'mockups-v3', 'img')
    for sub in ('', 'v', 'q'):
        os.makedirs(os.path.join(OUT, 'img', sub), exist_ok=True)
        for f in os.listdir(os.path.join(IMG, sub)):
            if f.endswith(('.webp', '.mp4')) and f != 'hamburg-720.mp4':
                shutil.copy(os.path.join(IMG, sub, f), os.path.join(OUT, 'img', sub, f))
    # 404: served for any missing path, so <base href="/"> keeps its relative asset links working from every depth.
    p404 = Page('')
    nf = layout(p404, 'Sayfa bulunamadı | AvrupaPro', 'Aradığın sayfa taşınmış ya da kaldırılmış olabilir.', f'''<div class="grid-container padding-y-8">
<h1 class="margin-top-0">Bu sayfayı bulamadık</h1><p class="usa-intro">Aradığın sayfa taşınmış ya da kaldırılmış olabilir.</p>
<ul class="usa-list"><li><a class="usa-link" href="{p404.u('')}">Ana sayfa</a></li><li><a class="usa-link" href="{p404.u('hizmetler')}">Paketler ve fiyatlar</a></li>
<li><a class="usa-link" href="{p404.u('meslekler')}">Mesleğe göre yol haritası</a></li><li><a class="usa-link" href="{p404.u('sss')}">Sık sorulan sorular</a></li></ul>
{start_btn(p404, 'Ücretsiz göç analizi iste', 'usa-button margin-top-2')}</div>''', robots='noindex')
    with open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8') as f:
        f.write(nf.replace('<head>', '<head>\n<base href="/">', 1))
    with open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8') as f:
        # AI search crawlers are named explicitly so the policy is visible; training crawlers follow the default rule (owner's call).
        f.write('User-agent: *\nAllow: /\n\n' + ''.join(f'User-agent: {b}\nAllow: /\n\n' for b in ('OAI-SearchBot', 'ChatGPT-User', 'Claude-SearchBot', 'PerplexityBot'))
                + f'Sitemap: {SITE}sitemap.xml\n')
    with open(os.path.join(OUT, 'llms.txt'), 'w', encoding='utf-8') as f:
        f.write(LLMS)
    urls = ''.join(f'<url><loc>{p.canon()}</loc></url>' for p, _ in pages)
    with open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    print(f'{len(pages)} pages, {n} USWDS assets -> {OUT}')


if __name__ == '__main__':
    build()
