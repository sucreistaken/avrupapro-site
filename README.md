# AvrupaPro sitesi

avrupapro.com için statik site. Sunucuya yüklenecek klasör: **`mockups-v3/d3/`** (içindeki `index.html` site kökü olur).

## Yayına alma

1. `mockups-v3/d3/` içeriğini sitenin web köküne kopyala (alt klasörler dahil).
2. Sunucuda bulunamayan sayfalar için `404.html` dosyasını hata sayfası olarak ayarla.
3. `robots.txt`, `sitemap.xml` ve `llms.txt` kökte kalmalı; sitemap `https://avrupapro.com/` adresine göre yazıldı.

Sayfalar birbirine göreli linkle bağlı (`hizmetler/index.html` gibi), ek sunucu ayarı gerekmez.

## Canlıya almadan önce bilinmesi gerekenler

- **Formlar bir yere gönderilmiyor.** Ücretsiz göç analizi formu ve webinar duyuru formu şu an yalnızca ekranda teşekkür mesajı gösteriyor; başvurular kaydedilmiyor. Bir form servisine ya da e-posta adresine bağlanmalı.
- **Yasal sayfalar yok:** KVKK aydınlatma metni, gizlilik ve çerez politikası, mesafeli satış sözleşmesi, şirket unvanı ve iletişim bilgileri (telefon, e-posta, adres).
- Eski WordPress adresleri (ürün ve sayfa linkleri) bu siteye yönlendirilmeli.

## Kaynaktan yeniden üretme

Site `d3-site/build.py` ile üretilir (Python 3 + Node.js).

```sh
cd d3-site
npm install
npm run build   # sass + build.py + purge.mjs, çıktı: ../mockups-v3/d3/
```

İçerik `d3-site/build.py` içinde, rehber yazıları `d3-site/rehber/*.md` dosyalarında.
