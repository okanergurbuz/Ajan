# Gerçek kullanım notları

Zamanlayıcıyla (pazartesi, çarşamba, cuma 08:00) çalışan gerçek koşuların gözlemleri. Yaklaşık 2 haftada (6 koşu) bir değerlendirme yapılır: onay oranı, düzenleme miktarı, ret nedenleri, nokta düzeltme ve son kontrolün gerçek katkısı, maliyet.

## 2026-12-03 · ANAYASA §4 uygulandı
Okan §4'ü doldurdu (16 madde) ve prompt değişikliğini onayladı. Sınıflayıcı 1–9. maddelerdeki konuları (siyaset, din, yatırım, kumar, sağlık ve hukuk tavsiyesi, korsan yazılım, dolandırıcılık araçları, deepfake) yapay zekâyla ilgili olsa bile "ilgisiz · ANAYASA §4: <konu>" gerekçesiyle eler; yazar kötüleme, özel kişi adı ve yatırım/sağlık/hukuk tavsiyesinden kaçınır. Söylenti ve tık tuzağı zaten "şüpheli" diye eleniyordu; değişmedi.

- **Deneme:** 8 uydurma başlık (5 yasaklı, 3 normal) gerçek sınıflayıcıda → 8/8 beklendiği gibi, 0,0008 $ (hub.db'de `deneme-anayasa4`).
- **İzlenecek:** gerçek haberlerde yanlış eleme var mı (Haberler ekranında "ANAYASA §4" gerekçeli elenenler). Özellikle sınırdaki durumlar: sağlık alanında bir yapay zekâ ürünü haberi "sağlık tavsiyesi" sayılıyor mu?

## 2026-12-02 01:20 · ilk koşu (görev elle tetiklendi)
Windows Görev Zamanlayıcı → `pythonw -m app.zamanla`: `.env` okundu, sonuç kodu 0, yedek alındı. Uçtan uca kurulum doğrulandı.

- **Girdi:** 12 kaynak, 162 yeni haber → sınıflayıcı 42 aday → 3 seçildi (#179 DR Tulu 2, #163 Google yapay zekâ eğitimi ayarı, #165 Google arama planı); araştırmacı üçünü de değerli buldu.
- **Çıktı:** 1 taslak (#179). #163 bekçiden 3 kez red aldı ve reddedildi. #165 "koşu başına en fazla 2 taslak" sınırı yüzünden yazılmadı.
- **Maliyet:** 0,314 $ (25 çağrı): sınıflayıcı 0,007 · araştırma 0,102 · yazar 0,066 (2 taslak) · nokta düzeltme 0,067 (3 çağrı) · bekçi 0,010 · son kontrol (Opus) 0,062. Onaylanabilir taslak başına 0,314 $.

### Gözlemler
- **Nokta düzeltme ilk kez gerçek veride çalıştı:** 3 kez uygulandı, düzeltme çağrısı başına ~0,022 $ (v2e'de baştan yazım ~0,035 $/çağrı). #179'da tek düzeltmeyle kabul aldı: bekçi kaynak metinde geçmeyen yayıncı adını ("Ai2"; yalnız adreste `allenai` var) ve bağlamı eksik verilmiş kıyas puanlarını yakalamıştı.
- **#163'te düzeltmeler yetmedi:** her turda başka bir yerde aynı türden bulgu çıktı. Kaynak, ayarın yalnız gelecekteki etkinliği kapsadığını ve henüz yayılmadığını söylüyor; taslak bunu kancada ve slaytta kesinleştirmeye devam etti. İkinci turdaki "kademeli olarak" bulgusu sınırda (katı) olabilir; kaynağa bakılmadı.
- **Boşa giden yer:** #163'e harcanan ~0,12 $ (araştırma + yazım + 2 düzeltme) taslak vermedi. Değerli bulunan #165 ise sınır yüzünden yazılmadı. **Aday:** bir taslak reddedilirse, bütçe izin veriyorsa sıradaki değerli haber yazılsın. Tek gözlem; değerlendirmede tekrar ederse Okan'ın onayıyla.
- **Biçim hataları tekrarla düzeldi:** sınıflayıcıda 1 bozuk JSON, araştırmacıda 1 JSON'suz final yanıt.
- **Log düzeltmesi:** log dosyası koşu bitene kadar yalnız başlığı gösteriyordu (çıktı bellekte bekliyordu; görev 30 dakikada durdurulsaydı kaybolurdu). Artık satır satır yazılıyor.
