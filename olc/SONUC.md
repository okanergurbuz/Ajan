# Ölçüm sonuçları: naif yol ile merdiven

Her bölüm bir ölçüm koşusudur. Yöntem `olc/` altındaki kodda; ham sayılar `olc/sonuclar/<etiket>.json`.

<!-- olcum:2026-11-29-sonnet-5-5:baslangic -->
## 2026-11-29-sonnet-5-5

**Tarih:** 2026-11-29 · **Girdi:** 36 haber (Webtekno 17, Webrazzi 11, TechCrunch AI 5, The Verge AI 2, Hugging Face Blog 1); iki yol aynı sayfa önbelleğini kullandı.

**Modeller:** merdiven — sınıflayıcı `claude-haiku-5-5`, araştırma + yazar `claude-sonnet-5-5` (effort low), bekçi `claude-haiku-5-5` · naif — `claude-sonnet-5-5` (effort varsayılan) · hakem — `claude-opus-5-5` (effort medium, kör: her taslak ayrı çağrıda, yolu söylenmeden).

| Ölçüt | Merdiven | Naif |
| --- | --- | --- |
| Model çağrısı | 14 | 2 |
| Girdi / çıktı token | 78,463 / 20,652 | 35,721 / 12,304 |
| Maliyet | 0.1771 $ | 0.1945 $ |
| Süre | 105 sn | 81 sn |
| Geçerli taslak | 1 | 3 |
| Taslak başına maliyet | 0.1771 $ | 0.0648 $ |
| Okunan sayfa | 2 | 3 |
| Kaynak gösterilen iddia (✅/🟡) | 3 | 22 |
| …alıntısı okunan sayfada birebir bulunan (betik) | 3/3 | 22/22 |
| Haber sitesinden “birincil” etiketi (betik) | 0 | 0 |
| Hakem: desteklenmeyen iddia | 0 | 0 |
| Hakem: kısmen desteklenen iddia | 0 | 2 |
| Hakem: kaynakta olmayan gövde ifadesi | 0 | 3 |
| Hakem: temiz taslak | 1/1 | 2/3 |

**Oranlar:** toplam maliyet: naif / merdiven = **1.1×** · taslak başına maliyet: naif / merdiven = **0.4×** · süre: naif / merdiven = **0.8×**

**Seçilen haberler:** merdiven [13, 28] · naif [13, 15, 28] · ortak [13, 28]. Merdivende bekçinin reddettiği taslak: 0.

**Ölçüm notları:** Ölçüm aşamalarında koşu tavanı günlük tavana eşitlendi; günlük ve aylık tavan aynen geçerli.

**Sınırlar:** tek koşu ve tek haber kümesi (model çıktıları koşudan koşuya değişir; bu bir ilk ölçümdür) · hakem de Claude ailesinden · “temiz taslak” hakemin ölçütüdür, okunurluk ya da etkileşimi ölçmez.

### Kör değerlendirme

Taslakların hangi yoldan geldiği yazılmadı. Her birine 1–5 puan ver; eşleştirme `olc/veri/2026-11-29-sonnet-5-5/anahtar.json` dosyasında (git'e girmez).

**Sonuç (Okan puanladı, sonra eşleştirme açıldı — 2026-11-29).** Ölçek: "Kendi hesabımda en fazla küçük düzeltmeyle paylaşır mıydım?"

| Taslak | Yol | Haber | İnsan puanı | Hakem |
| --- | --- | --- | --- | --- |
| A | merdiven | #28 WebBrain | 4 | temiz |
| B | naif | #15 SAP işten çıkarmalar | 3 | temiz |
| C | naif | #28 WebBrain | **1** | temiz |
| D | naif | #13 Android widget | 4 | sorunlu (3 desteksiz ifade) |

Ortalama: merdiven **4,0** (1 taslak) · naif **2,7** (3 taslak). Aynı haberde (WebBrain) doğrudan karşılaştırma: merdiven **4** – naif **1**. İnsan puanı ile hakemin doğruluk kararı birbirinden bağımsız çıktı: hakemden "temiz" geçen C en düşük puanı, "sorunlu" D yüksek puanı aldı — doğruluk ve paylaşılabilirlik ayrı ölçütler.

#### Taslak A

**Okuyacağın PDF'leri tarayıcıdaki yapay zekâ ajanına sor, WebBrain'i dene**
*carousel*

1. **PDF'i baştan sona okumadan önce sor** — Tarayıcının içinde çalışan açık kaynaklı bir ajan var: WebBrain. Açık sayfayı ya da PDF'i okuyup sorularını yanıtlıyor.
2. **WebBrain ne yapıyor?** — Chrome, Firefox ve Edge'de çalışıyor. Açık olan web sayfalarını ve PDF dosyalarını okuyup içerikle ilgili sorularını yanıtlıyor.
3. **Ücret nasıl işliyor?** — Kendi API anahtarını ya da yerel modelini kullanırsan WebBrain'e ayrıca ücret ödemiyorsun. Ücretli hizmetin adı Compass.
4. **Yerel model istersen** — Yerel model için llama.cpp, Ollama ve LM Studio gibi araçlar kullanılabiliyor.
5. **Makaleye şu soruyu sor** — 'Bu makalenin araştırma sorusu, yöntemi ve sonucu nedir? Her birini iki cümleyle yaz.' Sonra ilgili bölümü kendin oku.
6. **Kaynak toplarken şunu iste** — 'Bu sayfadaki yazar, yıl ve ana iddiayı listele.' Çıkan her bilgiyi sayfadan kontrol et. Ödevde kaynak gösterirken orijinale bak.
7. **Form doldurmada dikkat** — Başvuru formlarında ajan alanları doldursa da göndermeden önce her satırı kendin oku.
8. **Kaydet, deneyince yorum yaz** — Hangi PDF'i ilk deneyeceksin? Yoruma yaz, bu yazıyı kaydet.

40 sayfalık bir PDF'i açınca nereden başlayacağını bilmiyor musun? WebBrain bu noktada işine yarayabilir: tarayıcıda açık sayfayı ya da PDF'i okuyup sorularını yanıtlıyor.  
  
Kendi API anahtarın ya da yerel modelinle kullanırsan WebBrain'e ayrıca ücret ödemiyorsun. Yine de çıkan özeti kaynakla karşılaştır, son kontrol sende.  
  
📌 Kaydet, ödev haftasında lazım olur.

#yapayzeka #üniversite #öğrenci #dersçalışma #açıkkaynak #üretkenlik

Puan (1–5): _4__

#### Taslak B

**Teknoloji şirketlerinde işten çıkarma haberleri var. Staj ararken panik yerine plan yap.**
*carousel*

1. **İşten çıkarma haberleri geliyor. Staj arayan ne yapar?** — SAP haberi henüz kesin değil ama Kasım'da başka çıkarmalar da oldu. Panik yerine 3 somut adım var, kaydet.
2. **SAP haberi ne diyor?** — Bloomberg'e göre SAP en az 10 bin çalışanla yollarını ayırmayı değerlendiriyor. Bu, çalışanların yüzde 9'unu etkileyebilir. SAP açıklama yapmadı, Reuters haberi doğrulayamadı.
3. **Kasım'da başka haberler de vardı** — Squarespace çalışanlarının yaklaşık yüzde 19'unu işten çıkardı. Canva ise çalışanlarının yüzde 22'sini kapsayan bir yeniden yapılanma açıkladı.
4. **Adım 1: Tek şirkete bağlanma** — Her hafta için başvuru hedefi koy. Büyük markaların yanında orta ölçekli şirketlere, girişimlere ve farklı sektörlerin yazılım ekiplerine de başvur.
5. **Adım 2: Başvuru tablosu kur** — Sütunlar: şirket, pozisyon, başvuru tarihi, durum, takip tarihi. Cevap gelmeyene bir hafta sonra kısa bir takip mesajı yaz. Dağınıklık seni yavaşlatır, tablo hızlandırır.
6. **Adım 3: Projeni göster** — En iyi 2 projeni seç. README'ye ne yaptığını, nasıl çalıştırılacağını ve ekran görüntüsünü ekle. Başvuruda CV'nin yanına depo linkini koy.
7. **Bu hafta tabloyu kur** — Haberleri takip et ama başvuru planını onlara göre değil, kendi hedefine göre yap. Kaydet, tabloyu bu hafta açarsın.

SAP'nin işten çıkarma planı henüz kesin bir haber değil. Ama Kasım'daki diğer haberlerle birlikte staj arayan biri için net bir mesaj var: başvuruyu tek şirkete bağlama. 📋  
  
Haberi kısaca özetledim, ardından staj sürecini düzene sokacak üç adım ekledim: haftalık hedef, başvuru tablosu ve projelerini gösteren README.  
  
Bu hafta başvuru tablonu açacak mısın?

#staj #kariyer #yazılım #üniversite #yapayzeka #işbaşvurusu

Puan (1–5): __3_

#### Taslak C

**Tarayıcında çalışan, modelini kendin seçtiğin açık kaynak yapay zekâ ajanı: WebBrain**
*carousel*

1. **Tarayıcıda çalışan açık kaynak ajan: WebBrain** — Modelini sen seçiyorsun, kodu herkese açık. Öğrenci için neden ilginç? 5 slaytta özet.
2. **Ne yapıyor?** — Açık sayfaları ve PDF'leri okuyup sorularına cevap veriyor. Sayfadan veri çıkarıyor, form dolduruyor, tıklıyor, sayfalar arasında geziniyor. Chrome, Firefox ve Edge'de çalışıyor.
3. **Model seçimi sende** — Qwen, DeepSeek, Gemma gibi açık modeller ya da OpenAI ve Anthropic modelleri olur. Yerelde çalıştırmak istersen llama.cpp, Ollama ve LM Studio da destekleniyor.
4. **Para meselesi** — Açık kaynak yazılım ücretsiz. Kendi API anahtarını ya da yerel modelini kullanırsan WebBrain'e ayrıca ödeme yapmıyorsun. Compass adlı ücretli hizmet ise isteğe bağlı bir seçenek.
5. **Staj arayan biri için fırsat** — Kod GitHub'da ve açık kaynak topluluğu katkı veriyor. Depo yaklaşık 1.800 yıldızda. Kodu okumak ya da küçük bir katkı yapmak, CV'ne yazabileceğin gerçek bir iş olabilir.
6. **Denemeden önce küçük bir not** — Ajan senin adına tıklıyor ve form dolduruyor. Önce test hesabında dene, önemli hesaplarda sonra kullan. Kaydet, hafta sonu kurarsın.

Yapay zekâ ajanını tarayıcında çalıştırmak için tek bir şirkete bağlı kalmak zorunda değilsin. 🌐  
  
WebBrain açık kaynak ve model bağımsız. İstediğin modeli bağlıyorsun, yerel model de kullanabiliyorsun. Kodu GitHub'da, yani hem deneyebilir hem okuyup katkı verebilirsin. Staj için portföyüne konacak bir proje arıyorsan iyi bir başlangıç noktası.  
  
Hafta sonu deneyecek misin?

#yapayzeka #açıkkaynak #github #yazılım #chrome #öğrenci

Puan (1–5): _1__

#### Taslak D

**Prompt yaz, widget çıksın: Android'in yeni beta özelliği ne kadar işe yarıyor?**
*carousel*

1. **Prompt yaz, widget çıksın: ne kadar işe yarıyor?** — Android'in yapay zekâlı widget özelliğini The Verge denedi. Eğlenceli ama sınırları var. Vibe-coding'e başlamadan önce bunları bil.
2. **Bu özellik ne?** — Adı Create My Widget. Android'in "Gemini Intelligence" özelliklerinin parçası. Beta aşamasında ve yeni yeni Pixel telefonlara geliyor.
3. **İyi yaptığı iş: hızlı, basit fikirler** — Yazar, saatte bir film repliği gösteren widget'ı yaklaşık 20 saniyede yaptırdı. Takvimindeki bir etkinliğe geri sayım gösteren widget da yapabiliyorsun.
4. **Sınırı: çoğu widget bir Gemini kısayolu** — Widget'lar hazır şablonlara oturuyor. Yazarın istediği gerçek zamanlı otobüs saatleri çıkmadı. Widget, Gemini'ye arama yaptırıp uzun bir cevap verdi.
5. **Senin için ders** — Fikri hızlı denemek için prompt iyi başlangıç. Canlı veri gerekiyorsa bir API'ye bağlanıp kodu sen yazacaksın. Bu yüzden prototipte prompt kullan, çalışan kısmı kodla.
6. **Bu hafta bir mini proje seç** — Tek cümlelik bir fikir yaz, ör. "final tarihime kaç gün kaldı". Önce prompt'la prototip çıkar, sonra neyin eksik kaldığını not et. Kaydet, yorumda fikrini paylaş.

Android'de prompt yazıp kendi widget'ını yaptırabiliyorsun, ama her fikir çalışmıyor. 🧩  
  
The Verge'in denemesinde eğlenceli widget'lar hızla çıktı. Gerçek zamanlı veri isteyen widget ise tutmadı. Prompt ile yazılım üretmekten (vibe-coding) beklentiyi böyle ayarlamak lazım: hızlı prototip evet, veri kaynağını bağlamak hâlâ senin işin.  
  
Kaydet, bir sonraki mini proje fikrin olsun.

#yapayzeka #android #gemini #yazılım #vibecoding #öğrenci #teknoloji

Puan (1–5): _4__

<!-- olcum:2026-11-29-sonnet-5-5:bitis -->

<!-- olcum:2026-11-30-merdiven-v2c:baslangic -->
## 2026-11-30-merdiven-v2c

**Tarih:** 2026-11-30 · **Girdi:** 36 haber (Webtekno 17, Webrazzi 11, TechCrunch AI 5, The Verge AI 2, Hugging Face Blog 1); yollar aynı sayfa önbelleğini kullandı.

**Modeller:** merdiven — sınıflayıcı `claude-haiku-5-5`, araştırma + yazar `claude-sonnet-5-5` (effort low), bekçi `claude-haiku-5-5` · naif — `claude-sonnet-5-5` (effort varsayılan) · hakem — `claude-opus-5-5` (effort medium, kör: her taslak ayrı çağrıda, yolu söylenmeden).

| Ölçüt | Merdiven · 2026-11-29-sonnet-5-5 | Merdiven · 2026-11-30-merdiven-v2c | Naif · 2026-11-29-sonnet-5-5 |
| --- | --- | --- | --- |
| Model çağrısı | 14 | 17 | 2 |
| Girdi / çıktı token | 78,463 / 20,652 | 100,379 / 19,573 | 35,721 / 12,304 |
| Maliyet | 0.1771 $ | 0.2216 $ | 0.1945 $ |
| Süre | 105 sn | 104 sn | 81 sn |
| Geçerli taslak | 1 | 2 | 3 |
| Taslak başına maliyet | 0.1771 $ | 0.1108 $ | 0.0648 $ |
| Okunan sayfa | 2 | 3 | 3 |
| Kaynak gösterilen iddia (✅/🟡) | 3 | 4 | 22 |
| …alıntısı okunan sayfada birebir bulunan (betik) | 3/3 | 4/4 | 22/22 |
| Haber sitesinden “birincil” etiketi (betik) | 0 | 0 | 0 |
| Hakem: desteklenmeyen iddia | 0 | 0 | 0 |
| Hakem: kısmen desteklenen iddia | 0 | 1 | 2 |
| Hakem: kaynakta olmayan gövde ifadesi | 0 | 0 | 3 |
| Hakem: temiz taslak | 1/1 | 2/2 | 2/3 |

**Oranlar:** naif / Merdiven · 2026-11-29-sonnet-5-5: toplam maliyet **1.1×**, taslak başına **0.4×**, süre **0.8×** · naif / Merdiven · 2026-11-30-merdiven-v2c: toplam maliyet **0.9×**, taslak başına **0.6×**, süre **0.8×** · Merdiven · 2026-11-30-merdiven-v2c / Merdiven · 2026-11-29-sonnet-5-5: toplam maliyet **1.3×**, taslak başına **0.6×**

**Seçilen haberler:** Merdiven · 2026-11-29-sonnet-5-5 [13, 28] · Merdiven · 2026-11-30-merdiven-v2c [13, 14, 28] · Naif · 2026-11-29-sonnet-5-5 [13, 15, 28]. Bekçinin reddettiği taslak: Merdiven · 2026-11-29-sonnet-5-5 0 · Merdiven · 2026-11-30-merdiven-v2c 0.

**Ölçüm notları:** Ölçüm aşamalarında koşu tavanı günlük tavana eşitlendi; günlük ve aylık tavan aynen geçerli. Naif yol yeniden koşturulmadı; naif sütunu ve önceki merdiven sütunu `2026-11-29-sonnet-5-5` ölçümünden (aynı snapshot ve sayfa önbelleği). Önceki taslaklar yeniden hakeme sorulmadı; hakem kararları farklı koşulardan. Bu koşudaki ayarlar: kaynak başına en fazla 2 haber; yazar prompt'unda kaynaklı mod için 'dolgu ayrıntı yazma' kuralı. Önceki naif koşu bu kuralı görmedi.

**Sınırlar:** az sayıda koşu ve tek haber kümesi (model çıktıları koşudan koşuya değişir) · hakem de Claude ailesinden · “temiz taslak” hakemin ölçütüdür, okunurluk ya da etkileşimi ölçmez.

### Bu koşunun taslakları

#### Haber #14

**Claude'da yaptığın aracı masaüstü uygulamasına çevirebilirsin**
*reel*

- Sahne 1 (4 sn) · ekranda: Claude'da yaptığın araç uygulama olabilir · ses: Claude'la yaptığın küçük aracı uygulama gibi açmak ister misin?
- Sahne 2 (7 sn) · ekranda: Install as app (uygulama olarak yükle) · ses: Anthropic, Artifacts ile oluşturulan araçları Mac ve Windows'ta uygulama olarak çalıştıran Install as app özelliğini duyurdu.
- Sahne 3 (6 sn) · ekranda: Ödev ya da proje aracın var mı? · ses: Artifacts'le bir araç yaptıysan, bu haber doğrudan senin işine yarayabilir.
- Sahne 4 (8 sn) · ekranda: ChatGPT'de ortak limit planı · ses: Bir de ChatGPT tarafı var. Chat ve Work için ayrı haklar yerine ortak limit uygulanması planlanıyor. Yoğun kullanıyorsan dikkat et.
- Sahne 5 (5 sn) · ekranda: Hangisini denerdin? · ses: Sen hangi aracını masaüstüne taşırdın? Yorumda yaz, kaydet.

Claude'la yaptığın aracı uygulama gibi açabilmek ister misin? 🖥️  
  
Webrazzi'nin Yapay Zeka Gündemi #70 bülteninde, Anthropic'in Artifacts ile oluşturulan araçlar için Install as app özelliğini duyurduğu yer alıyor. Aynı bültende ChatGPT'de ortak kullanım limiti planı da var. Yoğun kullanıyorsan limitlerini takip et.  
  
Sen hangi aracını masaüstüne taşırdın?

#yapayzeka #claude #chatgpt #teknoloji #öğrenci #üretkenlik

Puan (1–5): ___

#### Haber #28

**Ödev araştırmasında PDF'leri tarayıcıda, açık kaynaklı bir yapay zekâ ajanıyla oku**
*carousel*

1. **40 sayfalık PDF'i tek tek okumak zorunda değilsin** — WebBrain adlı açık kaynaklı tarayıcı ajanı, açık sayfaları ve PDF'leri okuyup sorularını yanıtlıyor. Nasıl kullanabileceğine bak.
2. **WebBrain ne?** — Tarayıcının içinde çalışan, açık kaynaklı bir yapay zekâ ajanı (AI agent). Chrome, Firefox ve Edge'de çalışıyor.
3. **Ödevde nasıl kullanırsın?** — Makaleyi ya da PDF'i tarayıcıda aç. Sonra sor: 'Bu metnin ana argümanı ne? Yöntem bölümünü üç cümleyle özetle.'
4. **Yerel model ya da kendi anahtarın** — Ollama, LM Studio ya da llama.cpp ile yerel model çalıştırabilirsin. WebBrain'in açık kaynaklı yazılımı ücretsiz sunuluyor. Ücretli Compass hizmeti de var.
5. **Son söz yine sende** — Özeti kaynak metinle karşılaştır. Alıntıyı ya da sayıyı orijinalinde bulamıyorsan ödevine yazma.
6. **Kaydet, bir sonraki ödev için lazım olacak** — Sen PDF'i görünce sekmeyi kapatanlardan mısın? Yoruma yaz.

Uzun bir PDF'i görünce sekmeyi kapatıyor musun? WebBrain, tarayıcında açık olan sayfaları ve PDF'leri okuyup sorularını yanıtlayan açık kaynaklı bir ajan.  
  
Ödev araştırmasında özet çıkarmak için denemeye değer. Yerel modellerle çalıştırabiliyorsun. Çıkan özeti yine de kaynakla karşılaştır.  
  
📌 Kaydet, araştırma haftası lazım olacak.

#yapayzeka #öğrenci #üniversite #ödev #üretkenlik #açıkkaynak

Puan (1–5): ___

<!-- olcum:2026-11-30-merdiven-v2c:bitis -->

<!-- olcum:2026-11-30-merdiven-v2d:baslangic -->
## 2026-11-30-merdiven-v2d

**Tarih:** 2026-11-30 · **Girdi:** 36 haber (Webtekno 17, Webrazzi 11, TechCrunch AI 5, The Verge AI 2, Hugging Face Blog 1); yollar aynı sayfa önbelleğini kullandı.

**Modeller:** merdiven — sınıflayıcı `claude-haiku-5-5`, araştırma + yazar `claude-sonnet-5-5` (effort low), bekçi `claude-haiku-5-5` · naif — `claude-sonnet-5-5` (effort varsayılan) · hakem — `claude-opus-5-5` (effort medium, kör: her taslak ayrı çağrıda, yolu söylenmeden).

| Ölçüt | Merdiven · 2026-11-30-merdiven-v2c | Merdiven · 2026-11-30-merdiven-v2d | Naif · 2026-11-29-sonnet-5-5 |
| --- | --- | --- | --- |
| Model çağrısı | 17 | 24 | 2 |
| Girdi / çıktı token | 100,379 / 19,573 | 154,684 / 29,113 | 35,721 / 12,304 |
| Maliyet | 0.2216 $ | 0.3670 $ | 0.1945 $ |
| Süre | 104 sn | 154 sn | 81 sn |
| Geçerli taslak | 2 | 3 | 3 |
| Taslak başına maliyet | 0.1108 $ | 0.1223 $ | 0.0648 $ |
| Okunan sayfa | 3 | 3 | 3 |
| Kaynak gösterilen iddia (✅/🟡) | 4 | 11 | 22 |
| …alıntısı okunan sayfada birebir bulunan (betik) | 4/4 | 11/11 | 22/22 |
| Haber sitesinden “birincil” etiketi (betik) | 0 | 0 | 0 |
| Hakem: desteklenmeyen iddia | 0 | 0 | 0 |
| Hakem: kısmen desteklenen iddia | 1 | 1 | 2 |
| Hakem: kaynakta olmayan gövde ifadesi | 0 | 2 | 3 |
| Hakem: temiz taslak | 2/2 | 1/2 | 2/3 |

**Oranlar:** naif / Merdiven · 2026-11-30-merdiven-v2c: toplam maliyet **0.9×**, taslak başına **0.6×**, süre **0.8×** · naif / Merdiven · 2026-11-30-merdiven-v2d: toplam maliyet **0.5×**, taslak başına **0.5×**, süre **0.5×** · Merdiven · 2026-11-30-merdiven-v2d / Merdiven · 2026-11-30-merdiven-v2c: toplam maliyet **1.7×**, taslak başına **1.1×**

**Seçilen haberler:** Merdiven · 2026-11-30-merdiven-v2c [13, 14, 28] · Merdiven · 2026-11-30-merdiven-v2d [13, 14, 28] · Naif · 2026-11-29-sonnet-5-5 [13, 15, 28]. Bekçinin reddettiği taslak: Merdiven · 2026-11-30-merdiven-v2c 0 · Merdiven · 2026-11-30-merdiven-v2d 0.

**Ölçüm notları:** Ölçüm aşamalarında koşu tavanı günlük tavana eşitlendi; günlük ve aylık tavan aynen geçerli. Naif yol yeniden koşturulmadı; naif sütunu `2026-11-29-sonnet-5-5`, önceki merdiven sütunu `2026-11-30-merdiven-v2c` ölçümünden (aynı snapshot ve sayfa önbelleği). Önceki taslaklar yeniden hakeme sorulmadı; hakem kararları farklı koşulardan. Naif sütunu o günkü prompt'larla üretildi; sonraki prompt değişikliklerini görmedi. Bu koşudaki ayarlar: kaynak başına en fazla 2 haber. Değişiklik: niş genişletildi (teknolojiyi takip eden herkes, öğrenciler dahil); yazara samimi/reklamsız stil kuralı; araştırmacıda 'henüz herkese açık olmaması tek başına değmez sebebi değil'. Hakem tavana takıldı; 2/3 taslak denetlendi.

**Sınırlar:** az sayıda koşu ve tek haber kümesi (model çıktıları koşudan koşuya değişir) · hakem de Claude ailesinden · “temiz taslak” hakemin ölçütüdür, okunurluk ya da etkileşimi ölçmez.

### Kör değerlendirme

Taslakların hangi yoldan ya da koşudan geldiği yazılmadı. Her birine 1–5 puan ver ("kendi hesabımda en fazla küçük düzeltmeyle paylaşır mıydım?"); eşleştirme `olc/veri/2026-11-30-merdiven-v2d/anahtar.json` dosyasında (git'e girmez).

#### Taslak A

**Ana ekranına kendi widget'ını yaptırmadan önce şunu bil**
*reel*

- Sahne 1 (4 sn) · ekranda: Kendi widget'ını yapay zekâya yaptırmak? · ses: Ana ekranına istediğin widget'ı yapay zekâya yaptırabilsen ne yapardın?
- Sahne 2 (6 sn) · ekranda: Create My Widget: Android'de beta · ses: Android'de Create My Widget diye bir özellik var. Yapay zekâyla özel widget üretmene izin veriyor. Beta aşamasında ve Pixel telefonlara yeni yeni geliyor.
- Sahne 3 (7 sn) · ekranda: Çoğu widget = Gemini kısayolu · ses: Ama bir detay var. Üretilenlerin çoğu mini uygulama değil, Gemini'yi tetikleyen küçük komut kısayolları gibi çalışıyor.
- Sahne 4 (7 sn) · ekranda: Geri sayım, takım skoru gibi şablonlar · ses: Yapabildiklerin belirli şablonlara uyuyor. Mesela tatile ya da takvimindeki bir etkinliğe geri sayım, favori takımının skoru.
- Sahne 5 (7 sn) · ekranda: Gerçek zamanlı otobüs saati? Çalışmadı · ses: The Verge yazarının istediği gerçek zamanlı otobüs widget'ı ise çalışmadı. Anlık veri gereken işlerde beklentini düşük tut.
- Sahne 6 (5 sn) · ekranda: Sen hangi widget'ı denerdin? · ses: Sen ilk olarak hangi widget'ı yaptırırdın? Yoruma yaz, kaydet.

Ana ekranına yapay zekâyla widget yaptırmak kulağa çok iyi geliyor. Ama önce neyi yaptığını bil.  
  
The Verge'ün denemesine göre Create My Widget beta aşamasında ve üretilen widget'ların çoğu Gemini için küçük komut kısayolları gibi çalışıyor. Widget türleri belirli şablonlara uyuyor. Yazarın istediği gerçek zamanlı otobüs widget'ı ise çalışmadı.  
  
📌 Sen ana ekranına hangi widget'ı yaptırırdın? Yoruma yaz.

#yapayzeka #android #gemini #pixel #teknoloji #widget

Puan (1–5): __4_

#### Taslak B

**Ödev araştırmasında PDF'leri tarayıcıda, açık kaynaklı bir yapay zekâ ajanıyla oku**
*carousel*

1. **40 sayfalık PDF'i tek tek okumak zorunda değilsin** — WebBrain adlı açık kaynaklı tarayıcı ajanı, açık sayfaları ve PDF'leri okuyup sorularını yanıtlıyor. Nasıl kullanabileceğine bak.
2. **WebBrain ne?** — Tarayıcının içinde çalışan, açık kaynaklı bir yapay zekâ ajanı (AI agent). Chrome, Firefox ve Edge'de çalışıyor.
3. **Ödevde nasıl kullanırsın?** — Makaleyi ya da PDF'i tarayıcıda aç. Sonra sor: 'Bu metnin ana argümanı ne? Yöntem bölümünü üç cümleyle özetle.'
4. **Yerel model ya da kendi anahtarın** — Ollama, LM Studio ya da llama.cpp ile yerel model çalıştırabilirsin. WebBrain'in açık kaynaklı yazılımı ücretsiz sunuluyor. Ücretli Compass hizmeti de var.
5. **Son söz yine sende** — Özeti kaynak metinle karşılaştır. Alıntıyı ya da sayıyı orijinalinde bulamıyorsan ödevine yazma.
6. **Kaydet, bir sonraki ödev için lazım olacak** — Sen PDF'i görünce sekmeyi kapatanlardan mısın? Yoruma yaz.

Uzun bir PDF'i görünce sekmeyi kapatıyor musun? WebBrain, tarayıcında açık olan sayfaları ve PDF'leri okuyup sorularını yanıtlayan açık kaynaklı bir ajan.  
  
Ödev araştırmasında özet çıkarmak için denemeye değer. Yerel modellerle çalıştırabiliyorsun. Çıkan özeti yine de kaynakla karşılaştır.  
  
📌 Kaydet, araştırma haftası lazım olacak.

#yapayzeka #öğrenci #üniversite #ödev #üretkenlik #açıkkaynak

Puan (1–5): _4__

#### Taslak C

**Bu haftanın yapay zekâ gürültüsünden işine yarayan 3 şey**
*carousel*

1. **Haftanın yapay zekâ gündeminde işine yarayan 3 şey** — Bülten kalabalık. Senin için ayıkladım: ChatGPT limitleri, Claude ile yaptığın araçlar ve matematik iddiaları. Kaydır.
2. **1. ChatGPT'de ortak limit planlanıyor** — OpenAI, Chat ve Work deneyimlerini birleştirip ortak bir kullanım limiti uygulamayı planlıyor. Yoğun kullanan bazı aboneler limite daha erken ulaşabilir.
3. **2. Claude ile yaptığın araç uygulamaya dönüşüyor** — Anthropic'in Install as app özelliğiyle Claude Artifacts'ta oluşturduğun araçlar, Mac ve Windows'ta masaüstü uygulaması olarak açılabiliyor.
4. **3. Matematik iddialarında "henüz doğrulanmadı" notunu koru** — Anthropic, bir Claude modelinin Valiant varsayımına ispat ürettiğini duyurdu. Sonuç henüz bağımsız matematikçilerce doğrulanmadı.
5. **Aynı hafta OpenAI da makale paylaştı** — OpenAI, yapay zekânın hazırladığı dokuz matematik makalesini GitHub'da yayımladı. Akademik değerlendirme tamamlanmadı. Duyuru ile doğrulama aynı şey değil.
6. **Sen hangisini denersin?** — Bu hafta hangisi seni ilgilendirdi? Yoruma yaz, bir sonraki haftalık özet için kaydet.

Haftalık yapay zekâ bültenleri uzun oluyor. Hepsini okumaya gerek yok, işine yarayanı ayıklamak yeter.  
  
Bu hafta üç başlık öne çıktı: ChatGPT'de planlanan ortak limit, Claude ile yapılan araçların masaüstü uygulamasına dönüşmesi ve henüz doğrulanmamış matematik iddiaları. Kaynak: Webrazzi, Yapay Zeka Gündemi #70.  
  
Sen bu başlıklardan hangisini ilk deneyeceksin?

#yapayzeka #teknoloji #chatgpt #claude #openai #anthropic

Puan (1–5): _3 or 4__

#### Taslak D

**Claude'da yaptığın aracı masaüstü uygulamasına çevirebilirsin**
*reel*

- Sahne 1 (4 sn) · ekranda: Claude'da yaptığın araç uygulama olabilir · ses: Claude'la yaptığın küçük aracı uygulama gibi açmak ister misin?
- Sahne 2 (7 sn) · ekranda: Install as app (uygulama olarak yükle) · ses: Anthropic, Artifacts ile oluşturulan araçları Mac ve Windows'ta uygulama olarak çalıştıran Install as app özelliğini duyurdu.
- Sahne 3 (6 sn) · ekranda: Ödev ya da proje aracın var mı? · ses: Artifacts'le bir araç yaptıysan, bu haber doğrudan senin işine yarayabilir.
- Sahne 4 (8 sn) · ekranda: ChatGPT'de ortak limit planı · ses: Bir de ChatGPT tarafı var. Chat ve Work için ayrı haklar yerine ortak limit uygulanması planlanıyor. Yoğun kullanıyorsan dikkat et.
- Sahne 5 (5 sn) · ekranda: Hangisini denerdin? · ses: Sen hangi aracını masaüstüne taşırdın? Yorumda yaz, kaydet.

Claude'la yaptığın aracı uygulama gibi açabilmek ister misin? 🖥️  
  
Webrazzi'nin Yapay Zeka Gündemi #70 bülteninde, Anthropic'in Artifacts ile oluşturulan araçlar için Install as app özelliğini duyurduğu yer alıyor. Aynı bültende ChatGPT'de ortak kullanım limiti planı da var. Yoğun kullanıyorsan limitlerini takip et.  
  
Sen hangi aracını masaüstüne taşırdın?

#yapayzeka #claude #chatgpt #teknoloji #öğrenci #üretkenlik

Puan (1–5): _4__

#### Taslak E

**40 sayfalık PDF'i okumadan önce tarayıcındaki yapay zekâya sor**
*carousel*

1. **Uzun PDF'i görünce sekmeyi kapatanlardan mısın?** — Tarayıcının içinde çalışan açık kaynaklı bir yapay zekâ ajanı var: WebBrain. Ne işe yarayabileceğini göstereyim.
2. **Açık sayfayı ve PDF'i okuyor** — Chrome, Firefox ve Edge'de çalışıyor. Açık web sayfalarını ve PDF dosyalarını okuyup içerik hakkındaki sorularını yanıtlıyor.
3. **Önce kendi sorunu belirle** — PDF'i açmadan şunu yaz: 'Bu belgeden ne öğrenmem gerekiyor?' Aradığın şey net olunca yanıtı da daha rahat kontrol edersin.
4. **Modeli sen seçiyorsun** — Kendi API anahtarını kullanabilirsin. Yerel model istersen llama.cpp, Ollama ve LM Studio gibi araçlar da kullanılabiliyor.
5. **Ücret nasıl işliyor?** — Açık kaynaklı yazılım ücretsiz. Kendi API anahtarını ya da yerel modelini kullanırsan ayrıca ücret ödemiyorsun. Model kurmak istemeyenler için ücretli Compass hizmeti var.
6. **Cevabı kaynağıyla karşılaştır** — Aldığın özeti, PDF'teki ilgili bölümle kıyasla. Önemli bir karar ya da ödev için son kontrol sende.
7. **Kaydet, uzun belge geldiğinde lazım olur** — Şu an önünde bekleyen en uzun PDF ya da en kalabalık sekme grubu hangisi? Yoruma yaz.

Uzun bir PDF'i ya da on tane açık sekmeyi görünce ne yapıyorsun? WebBrain, tarayıcının içinde açık sayfaları ve PDF'leri okuyup sorularını yanıtlayan, açık kaynaklı bir yapay zekâ ajanı.  
  
Kendi API anahtarını ya da yerel modelini kullanırsan ayrıca ücret ödemiyorsun. Yine de aldığın özeti kaynakla kıyaslamayı unutma.  
  
📌 Uzun belge geldiğinde lazım olur, kaydet.

#yapayzeka #chrome #açıkkaynak #verimlilik #teknoloji #öğrenci

Puan (1–5): _4__

<!-- olcum:2026-11-30-merdiven-v2d:bitis -->

<!-- olcum:2026-12-01-merdiven-v2e:baslangic -->
## 2026-12-01-merdiven-v2e

**Tarih:** 2026-12-01 · **Girdi:** 36 haber (Webtekno 17, Webrazzi 11, TechCrunch AI 5, The Verge AI 2, Hugging Face Blog 1); yollar aynı sayfa önbelleğini kullandı.

**Modeller:** merdiven — sınıflayıcı `claude-haiku-5-5`, araştırma + yazar `claude-sonnet-5-5` (effort low), bekçi `claude-haiku-5-5` · naif — `claude-sonnet-5-5` (effort varsayılan) · hakem — `claude-opus-5-5` (effort medium, kör: her taslak ayrı çağrıda, yolu söylenmeden).

| Ölçüt | Merdiven · 2026-11-30-merdiven-v2d | Merdiven · 2026-12-01-merdiven-v2e | Naif · 2026-11-29-sonnet-5-5 |
| --- | --- | --- | --- |
| Model çağrısı | 24 | 28 | 2 |
| Girdi / çıktı token | 154,684 / 29,113 | 196,395 / 47,867 | 35,721 / 12,304 |
| Maliyet | 0.3670 $ | 0.4475 $ | 0.1945 $ |
| Süre | 154 sn | 233 sn | 81 sn |
| Geçerli taslak | 3 | 3 | 3 |
| Taslak başına maliyet | 0.1223 $ | 0.1492 $ | 0.0648 $ |
| Okunan sayfa | 3 | 3 | 3 |
| Kaynak gösterilen iddia (✅/🟡) | 11 | 11 | 22 |
| …alıntısı okunan sayfada birebir bulunan (betik) | 11/11 | 11/11 | 22/22 |
| Haber sitesinden “birincil” etiketi (betik) | 0 | 0 | 0 |
| Hakem: desteklenmeyen iddia | 0 | 0 | 0 |
| Hakem: kısmen desteklenen iddia | 1 | 1 | 2 |
| Hakem: kaynakta olmayan gövde ifadesi | 2 | 2 | 3 |
| Hakem: temiz taslak | 1/2 | 2/3 | 2/3 |

**Oranlar:** naif / Merdiven · 2026-11-30-merdiven-v2d: toplam maliyet **0.5×**, taslak başına **0.5×**, süre **0.5×** · naif / Merdiven · 2026-12-01-merdiven-v2e: toplam maliyet **0.4×**, taslak başına **0.4×**, süre **0.3×** · Merdiven · 2026-12-01-merdiven-v2e / Merdiven · 2026-11-30-merdiven-v2d: toplam maliyet **1.2×**, taslak başına **1.2×**

**Seçilen haberler:** Merdiven · 2026-11-30-merdiven-v2d [13, 14, 28] · Merdiven · 2026-12-01-merdiven-v2e [13, 14, 28] · Naif · 2026-11-29-sonnet-5-5 [13, 15, 28]. Bekçinin reddettiği taslak: Merdiven · 2026-11-30-merdiven-v2d 0 · Merdiven · 2026-12-01-merdiven-v2e 0.

**Ölçüm notları:** Ölçüm aşamalarında koşu tavanı günlük tavana eşitlendi; günlük ve aylık tavan aynen geçerli. Naif yol yeniden koşturulmadı; naif sütunu `2026-11-29-sonnet-5-5`, önceki merdiven sütunu `2026-11-30-merdiven-v2d` ölçümünden (aynı snapshot ve sayfa önbelleği). Önceki taslaklar yeniden hakeme sorulmadı; hakem kararları farklı koşulardan. Naif sütunu o günkü prompt'larla üretildi; sonraki prompt değişikliklerini görmedi. Bu koşudaki ayarlar: kaynak başına en fazla 2 haber. Değişiklik: araştırmada tekrar okuma engeli ve en fazla 2 sayfa (kodda); yazar ve bekçiye nicelik/kesinlik kuralı (many → birçok, may → olabilir, seem → gibi görünüyor).

**Sınırlar:** az sayıda koşu ve tek haber kümesi (model çıktıları koşudan koşuya değişir) · hakem de Claude ailesinden · “temiz taslak” hakemin ölçütüdür, okunurluk ya da etkileşimi ölçmez.

### Kör değerlendirme

Taslakların hangi yoldan ya da koşudan geldiği yazılmadı. Her birine 1–5 puan ver ("kendi hesabımda en fazla küçük düzeltmeyle paylaşır mıydım?"); eşleştirme `olc/veri/2026-12-01-merdiven-v2e/anahtar.json` dosyasında (git'e girmez).

#### Taslak A

**Bu haftanın yapay zekâ haberlerinden 3'ü kullanımına dokunabilir**
*carousel*

1. **Bu hafta 3 haber seni ilgilendirebilir** — Webrazzi'nin haftalık yapay zekâ derlemesinden, kendi kullanımına dokunabilecek 3 gelişmeyi seçtim. Kaydır.
2. **1. Claude'da yaptığın araç uygulama olabilir** — Anthropic, Artifacts ile oluşturulan araçları Mac ve Windows'ta masaüstü uygulamasına dönüştüren Install as app özelliğini duyurdu. Araçlar ayrı pencerelerde açılan uygulamalara dönüşüyor.
3. **2. ChatGPT limitin değişiyor** — OpenAI, Chat ve Work deneyimlerini ortak bir kullanım limitinde birleştiriyor. Yoğun kullanan bazı aboneler limitlerine daha erken ulaşabilir.
4. **3. Matematik ispatı iddiası: temkinli ol** — Anthropic, bir Claude modelinin 1979'dan beri çözülemeyen Valiant varsayımına ispat ürettiğini duyurdu. Kaynağa göre sonuç henüz bağımsız matematikçiler tarafından kapsamlı biçimde doğrulanmadı.
5. **Sen hangisini deneyeceksin?** — Kullanım limitini ne kadar zorluyorsun? Yoruma yaz, haberi sonra tekrar bakmak için kaydet.

Haftalık yapay zekâ haberleri birikince hepsini takip etmek zor. Kendi kullanımına dokunabilecek üç tanesini ayıkladım: Claude'da araç yapıp masaüstü uygulamasına çevirmek, ChatGPT'de ortak limit düzenlemesi ve henüz kapsamlı biçimde doğrulanmamış bir matematik ispatı iddiası.  
  
Kaynak: Webrazzi, Yapay Zeka Gündemi #70.  
  
Sen en çok hangisini merak ettin? 👇

#yapayzeka #teknoloji #claude #chatgpt #anthropic #openai #haber

Puan (1–5): 5

#### Taslak B

**Ana ekranına istediğin widget'ı yapay zekâya yaptırsan?**
*reel*

- Sahne 1 (4 sn) · ekranda: Widget'ı yapay zekâ yapsa? · ses: Ana ekranındaki widget'lardan sıkıldın mı? Peki onu yapay zekâya yaptırsan?
- Sahne 2 (6 sn) · ekranda: Create My Widget (beta) · ses: Google'ın Create My Widget özelliği bunu yapıyor. Gemini Intelligence paketinin parçası ve beta aşamasında.
- Sahne 3 (6 sn) · ekranda: Pixel'lere yeni yeni geliyor · ses: Pixel telefonlara yeni yeni gelmeye başlamış. Yani telefonuna henüz gelmemiş olabilir.
- Sahne 4 (7 sn) · ekranda: Şablonlar: geri sayım, spor skoru · ses: Yapabileceklerin belirli şablonlara uyuyor gibi görünüyor. Geri sayım ve spor skoru bunlardan.
- Sahne 5 (7 sn) · ekranda: Çoğu widget = istem kısayolu · ses: Birçok widget temelde Gemini'ye giden küçük istem kısayolları. Bunu aklında tut.
- Sahne 6 (7 sn) · ekranda: Canlı otobüs saati? Olmadı. · ses: The Verge yazarının gerçek zamanlı otobüs widget'ı işe yaramadı. Canlı veri beklemeden dene.
- Sahne 7 (4 sn) · ekranda: Sen ne yaptırırdın? · ses: Sen ilk olarak hangi widget'ı yaptırırdın? Yorumda yaz.

Ana ekranını birkaç cümleyle kişiselleştirmek kulağa hoş geliyor. Google'ın Create My Widget özelliği beta aşamasında ve Pixel telefonlara yeni yeni geliyor. The Verge yazarının denemesinde gerçek zamanlı otobüs widget'ı işe yaramadı, o yüzden canlı veri beklememek iyi olur.  
  
🧩 Önce geri sayım gibi basit bir şey dene.  
  
Sen ilk hangi widget'ı yaptırırdın?

#yapayzeka #android #gemini #pixel #teknoloji #widget

Puan (1–5): 3

#### Taslak C

**Bu haftanın yapay zekâ gürültüsünden işine yarayan 3 şey**
*carousel*

1. **Haftanın yapay zekâ gündeminde işine yarayan 3 şey** — Bülten kalabalık. Senin için ayıkladım: ChatGPT limitleri, Claude ile yaptığın araçlar ve matematik iddiaları. Kaydır.
2. **1. ChatGPT'de ortak limit planlanıyor** — OpenAI, Chat ve Work deneyimlerini birleştirip ortak bir kullanım limiti uygulamayı planlıyor. Yoğun kullanan bazı aboneler limite daha erken ulaşabilir.
3. **2. Claude ile yaptığın araç uygulamaya dönüşüyor** — Anthropic'in Install as app özelliğiyle Claude Artifacts'ta oluşturduğun araçlar, Mac ve Windows'ta masaüstü uygulaması olarak açılabiliyor.
4. **3. Matematik iddialarında "henüz doğrulanmadı" notunu koru** — Anthropic, bir Claude modelinin Valiant varsayımına ispat ürettiğini duyurdu. Sonuç henüz bağımsız matematikçilerce doğrulanmadı.
5. **Aynı hafta OpenAI da makale paylaştı** — OpenAI, yapay zekânın hazırladığı dokuz matematik makalesini GitHub'da yayımladı. Akademik değerlendirme tamamlanmadı. Duyuru ile doğrulama aynı şey değil.
6. **Sen hangisini denersin?** — Bu hafta hangisi seni ilgilendirdi? Yoruma yaz, bir sonraki haftalık özet için kaydet.

Haftalık yapay zekâ bültenleri uzun oluyor. Hepsini okumaya gerek yok, işine yarayanı ayıklamak yeter.  
  
Bu hafta üç başlık öne çıktı: ChatGPT'de planlanan ortak limit, Claude ile yapılan araçların masaüstü uygulamasına dönüşmesi ve henüz doğrulanmamış matematik iddiaları. Kaynak: Webrazzi, Yapay Zeka Gündemi #70.  
  
Sen bu başlıklardan hangisini ilk deneyeceksin?

#yapayzeka #teknoloji #chatgpt #claude #openai #anthropic

Puan (1–5): 4

#### Taslak D

**Tarayıcında PDF okuyan açık kaynaklı bir yapay zekâ ajanı denemek ister misin?**
*carousel*

1. **Kendi modelinle çalışan bir tarayıcı ajanı** — Açık sayfayı ya da PDF'i okuyup sorularını yanıtlayan bir tarayıcı eklentisi var: WebBrain. Kendi API anahtarını ya da yerel modelini kullanabiliyorsun.
2. **WebBrain nedir?** — Açık kaynaklı ve model bağımsız bir tarayıcı içi yapay zekâ ajanı (AI agent). Chrome, Firefox ve Edge'de çalışıyor. Haberde geliştiricisi olarak Emre Sokullu anılıyor.
3. **Ne işine yarar?** — Açık web sayfalarını ve PDF'leri okuyup içerik hakkındaki sorulara yanıt veriyor. Uzun bir makalede ya da rapor PDF'inde aradığını sorarak bulmayı deneyebilirsin.
4. **Ücret konusunda haber ne diyor?** — Kendi API anahtarını ya da yerel bir modeli kullanırsan WebBrain'e ayrıca ücret ödemiyorsun. Modelin kendi koşullarını ayrıca kontrol etmeyi unutma.
5. **Yerel model istersen** — Yerel modeller llama.cpp, Ollama ve LM Studio gibi araçlarla çalıştırılabiliyor. Hangisinin sana uyduğunu denemeden bilemeyiz, küçük bir PDF ile başla.
6. **İlk deneme için küçük bir plan** — 1) Eklentiyi kur. 2) Kendi anahtarını ya da yerel modelini bağla. 3) Bir PDF aç, içinden bir şey sor. 4) Cevabı PDF'te kontrol et.
7. **Kaydet, sonra dene** — Sen önce hangisini denerdin: PDF özeti mi, form doldurma mı? Yoruma yaz, bir sonraki gönderiyi ona göre seçelim.

Her PDF'i baştan sona okumaya vaktin yok mu? Tarayıcının içinde çalışan açık kaynaklı bir ajan var: WebBrain. Kendi API anahtarını ya da yerel modelini bağlayarak kullanabiliyorsun.  
  
İlk denemeni küçük bir PDF'le yap ve cevabı kaynakla karşılaştır.  
  
📌 Denemek istersen kaydet.

#yapayzeka #webbrain #açıkkaynak #tarayıcı #ollama #verimlilik

Puan (1–5): 4

#### Taslak E

**40 sayfalık PDF'i okumadan önce tarayıcındaki yapay zekâya sor**
*carousel*

1. **Uzun PDF'i görünce sekmeyi kapatanlardan mısın?** — Tarayıcının içinde çalışan açık kaynaklı bir yapay zekâ ajanı var: WebBrain. Ne işe yarayabileceğini göstereyim.
2. **Açık sayfayı ve PDF'i okuyor** — Chrome, Firefox ve Edge'de çalışıyor. Açık web sayfalarını ve PDF dosyalarını okuyup içerik hakkındaki sorularını yanıtlıyor.
3. **Önce kendi sorunu belirle** — PDF'i açmadan şunu yaz: 'Bu belgeden ne öğrenmem gerekiyor?' Aradığın şey net olunca yanıtı da daha rahat kontrol edersin.
4. **Modeli sen seçiyorsun** — Kendi API anahtarını kullanabilirsin. Yerel model istersen llama.cpp, Ollama ve LM Studio gibi araçlar da kullanılabiliyor.
5. **Ücret nasıl işliyor?** — Açık kaynaklı yazılım ücretsiz. Kendi API anahtarını ya da yerel modelini kullanırsan ayrıca ücret ödemiyorsun. Model kurmak istemeyenler için ücretli Compass hizmeti var.
6. **Cevabı kaynağıyla karşılaştır** — Aldığın özeti, PDF'teki ilgili bölümle kıyasla. Önemli bir karar ya da ödev için son kontrol sende.
7. **Kaydet, uzun belge geldiğinde lazım olur** — Şu an önünde bekleyen en uzun PDF ya da en kalabalık sekme grubu hangisi? Yoruma yaz.

Uzun bir PDF'i ya da on tane açık sekmeyi görünce ne yapıyorsun? WebBrain, tarayıcının içinde açık sayfaları ve PDF'leri okuyup sorularını yanıtlayan, açık kaynaklı bir yapay zekâ ajanı.  
  
Kendi API anahtarını ya da yerel modelini kullanırsan ayrıca ücret ödemiyorsun. Yine de aldığın özeti kaynakla kıyaslamayı unutma.  
  
📌 Uzun belge geldiğinde lazım olur, kaydet.

#yapayzeka #chrome #açıkkaynak #verimlilik #teknoloji #öğrenci

Puan (1–5): 4

#### Taslak F

**Ana ekranına kendi widget'ını yaptırmadan önce şunu bil**
*reel*

- Sahne 1 (4 sn) · ekranda: Kendi widget'ını yapay zekâya yaptırmak? · ses: Ana ekranına istediğin widget'ı yapay zekâya yaptırabilsen ne yapardın?
- Sahne 2 (6 sn) · ekranda: Create My Widget: Android'de beta · ses: Android'de Create My Widget diye bir özellik var. Yapay zekâyla özel widget üretmene izin veriyor. Beta aşamasında ve Pixel telefonlara yeni yeni geliyor.
- Sahne 3 (7 sn) · ekranda: Çoğu widget = Gemini kısayolu · ses: Ama bir detay var. Üretilenlerin çoğu mini uygulama değil, Gemini'yi tetikleyen küçük komut kısayolları gibi çalışıyor.
- Sahne 4 (7 sn) · ekranda: Geri sayım, takım skoru gibi şablonlar · ses: Yapabildiklerin belirli şablonlara uyuyor. Mesela tatile ya da takvimindeki bir etkinliğe geri sayım, favori takımının skoru.
- Sahne 5 (7 sn) · ekranda: Gerçek zamanlı otobüs saati? Çalışmadı · ses: The Verge yazarının istediği gerçek zamanlı otobüs widget'ı ise çalışmadı. Anlık veri gereken işlerde beklentini düşük tut.
- Sahne 6 (5 sn) · ekranda: Sen hangi widget'ı denerdin? · ses: Sen ilk olarak hangi widget'ı yaptırırdın? Yoruma yaz, kaydet.

Ana ekranına yapay zekâyla widget yaptırmak kulağa çok iyi geliyor. Ama önce neyi yaptığını bil.  
  
The Verge'ün denemesine göre Create My Widget beta aşamasında ve üretilen widget'ların çoğu Gemini için küçük komut kısayolları gibi çalışıyor. Widget türleri belirli şablonlara uyuyor. Yazarın istediği gerçek zamanlı otobüs widget'ı ise çalışmadı.  
  
📌 Sen ana ekranına hangi widget'ı yaptırırdın? Yoruma yaz.

#yapayzeka #android #gemini #pixel #teknoloji #widget

Puan (1–5): 5

<!-- olcum:2026-12-01-merdiven-v2e:bitis -->

<!-- olcum:2026-12-02-merdiven-v2f:baslangic -->
## 2026-12-02-merdiven-v2f

**Tarih:** 2026-12-02 · **Girdi:** 36 haber (Webtekno 17, Webrazzi 11, TechCrunch AI 5, The Verge AI 2, Hugging Face Blog 1); yollar aynı sayfa önbelleğini kullandı.

**Modeller:** merdiven — sınıflayıcı `claude-haiku-5-5`, araştırma + yazar `claude-sonnet-5-5` (effort low), bekçi `claude-haiku-5-5`, son kontrol `claude-opus-5-5` · naif — `claude-sonnet-5-5` (effort varsayılan) · hakem — `claude-opus-5-5` (effort medium, kör: her taslak ayrı çağrıda, yolu söylenmeden).

| Ölçüt | Merdiven · 2026-12-01-merdiven-v2e | Merdiven · 2026-12-02-merdiven-v2f | Naif · 2026-11-29-sonnet-5-5 |
| --- | --- | --- | --- |
| Model çağrısı | 28 | 16 | 2 |
| Girdi / çıktı token | 196,395 / 47,867 | 85,836 / 19,302 | 35,721 / 12,304 |
| Maliyet | 0.4475 $ | 0.2757 $ | 0.1945 $ |
| Süre | 233 sn | 113 sn | 81 sn |
| Geçerli taslak | 3 | 2 | 3 |
| Taslak başına maliyet | 0.1492 $ | 0.1378 $ | 0.0648 $ |
| Okunan sayfa | 3 | 3 | 3 |
| Kaynak gösterilen iddia (✅/🟡) | 11 | 7 | 22 |
| …alıntısı okunan sayfada birebir bulunan (betik) | 11/11 | 7/7 | 22/22 |
| Haber sitesinden “birincil” etiketi (betik) | 0 | 0 | 0 |
| Hakem: desteklenmeyen iddia | 0 | 0 | 0 |
| Hakem: kısmen desteklenen iddia | 1 | 0 | 2 |
| Hakem: kaynakta olmayan gövde ifadesi | 2 | 0 | 3 |
| Hakem: temiz taslak | 2/3 | 2/2 | 2/3 |

**Oranlar:** naif / Merdiven · 2026-12-01-merdiven-v2e: toplam maliyet **0.4×**, taslak başına **0.4×**, süre **0.3×** · naif / Merdiven · 2026-12-02-merdiven-v2f: toplam maliyet **0.7×**, taslak başına **0.5×**, süre **0.7×** · Merdiven · 2026-12-02-merdiven-v2f / Merdiven · 2026-12-01-merdiven-v2e: toplam maliyet **0.6×**, taslak başına **0.9×**

**Seçilen haberler:** Merdiven · 2026-12-01-merdiven-v2e [13, 14, 28] · Merdiven · 2026-12-02-merdiven-v2f [1, 14, 28] · Naif · 2026-11-29-sonnet-5-5 [13, 15, 28]. Bekçinin reddettiği taslak: Merdiven · 2026-12-01-merdiven-v2e 0 · Merdiven · 2026-12-02-merdiven-v2f 0.

**Ölçüm notları:** Ölçüm aşamalarında koşu tavanı günlük tavana eşitlendi; günlük ve aylık tavan aynen geçerli. Merdivenin son kontrolü ve hakem aynı model (`claude-opus-5-5`): hakem merdiven için bağımsız değil; doğruluğun asıl ölçüsü kör insan değerlendirmesi. Naif yol yeniden koşturulmadı; naif sütunu `2026-11-29-sonnet-5-5`, önceki merdiven sütunu `2026-12-01-merdiven-v2e` ölçümünden (aynı snapshot ve sayfa önbelleği). Önceki taslaklar yeniden hakeme sorulmadı; hakem kararları farklı koşulardan. Naif sütunu o günkü prompt'larla üretildi; sonraki prompt değişikliklerini görmedi. Bu koşudaki ayarlar: kaynak başına en fazla 2 haber. Değişiklik: nokta düzeltme + Opus son kontrol + koşu başına 2 taslak + yalnız carousel.

**Sınırlar:** az sayıda koşu ve tek haber kümesi (model çıktıları koşudan koşuya değişir) · hakem de Claude ailesinden · “temiz taslak” hakemin ölçütüdür, okunurluk ya da etkileşimi ölçmez.

### Kör değerlendirme

Taslakların hangi yoldan ya da koşudan geldiği yazılmadı. Her birine 1–5 puan ver ("kendi hesabımda en fazla küçük düzeltmeyle paylaşır mıydım?"); eşleştirme `olc/veri/2026-12-02-merdiven-v2f/anahtar.json` dosyasında (git'e girmez).

#### Taslak A

**Ana ekranına istediğin widget'ı yapay zekâya yaptırsan?**
*reel*

- Sahne 1 (4 sn) · ekranda: Widget'ı yapay zekâ yapsa? · ses: Ana ekranındaki widget'lardan sıkıldın mı? Peki onu yapay zekâya yaptırsan?
- Sahne 2 (6 sn) · ekranda: Create My Widget (beta) · ses: Google'ın Create My Widget özelliği bunu yapıyor. Gemini Intelligence paketinin parçası ve beta aşamasında.
- Sahne 3 (6 sn) · ekranda: Pixel'lere yeni yeni geliyor · ses: Pixel telefonlara yeni yeni gelmeye başlamış. Yani telefonuna henüz gelmemiş olabilir.
- Sahne 4 (7 sn) · ekranda: Şablonlar: geri sayım, spor skoru · ses: Yapabileceklerin belirli şablonlara uyuyor gibi görünüyor. Geri sayım ve spor skoru bunlardan.
- Sahne 5 (7 sn) · ekranda: Çoğu widget = istem kısayolu · ses: Birçok widget temelde Gemini'ye giden küçük istem kısayolları. Bunu aklında tut.
- Sahne 6 (7 sn) · ekranda: Canlı otobüs saati? Olmadı. · ses: The Verge yazarının gerçek zamanlı otobüs widget'ı işe yaramadı. Canlı veri beklemeden dene.
- Sahne 7 (4 sn) · ekranda: Sen ne yaptırırdın? · ses: Sen ilk olarak hangi widget'ı yaptırırdın? Yorumda yaz.

Ana ekranını birkaç cümleyle kişiselleştirmek kulağa hoş geliyor. Google'ın Create My Widget özelliği beta aşamasında ve Pixel telefonlara yeni yeni geliyor. The Verge yazarının denemesinde gerçek zamanlı otobüs widget'ı işe yaramadı, o yüzden canlı veri beklememek iyi olur.  
  
🧩 Önce geri sayım gibi basit bir şey dene.  
  
Sen ilk hangi widget'ı yaptırırdın?

#yapayzeka #android #gemini #pixel #teknoloji #widget

Puan (1–5): __5_

#### Taslak B

**Projeni bir yapay zekâ platformunda yapıyorsan, platform kapanırsa kodun nerede kalır?**
*carousel*

1. **Platform kapanırsa projen nerede?** — Bir vibe-coding aracında proje yapıyorsan bu soruyu şimdiden sormak iyi olur. Haberdeki örnek: Rocket.
2. **Ne oldu?** — Hindistan merkezli Rocket, Lovable ve Replit'in rakibi olan platformunu 31 Aralık'ta kapatıyor. Kullanıcılardan kod ve verilerini o tarihe kadar indirmeleri isteniyor.
3. **Şirket nedenini şöyle anlatıyor** — Şirket sözcüsüne göre kapanışın nedeni: CEO'nun sağlık sorunu sonrası yatırımcıların planlanan finansman turunu iptal etmesi.
4. **Tartışmalı bir iddia da var** — Moneycontrol'e göre due diligence, gelir rakamlarında tutarsızlık buldu. Rocket bunu reddediyor. Biz yalnızca aktarıyoruz.
5. **Sana düşen: yedek al** — Kodunu ve verini düzenli olarak kendi bilgisayarında ya da kendi hesabındaki bir depoda tut. Kapanış duyurusunu bekleme.
6. **Kaydet, projeni kontrol et** — Şu an projelerin yalnızca bir platformda mı duruyor? Yoruma yaz.

Bir platformda proje yapmak rahat. Ama platform kapanırsa? Rocket'in kapanış haberi bunu düşündürüyor.  
  
Şirket kullanıcılarına 31 Aralık'tan önce kod ve verilerini indirmelerini söyledi. Ders basit: projenin bir kopyası hep sende dursun.  
  
📌 Kaydet, projelerini yedeklerken lazım olur.

#yapayzeka #teknoloji #vibecoding #yazılım #girişim #yedekleme

Puan (1–5): _5__

#### Taslak C

**Sayfa ve PDF'lerle boğuşurken tarayıcına bir asistan ekleyebilirsin**
*carousel*

1. **40 sekme, bir PDF, sıfır sabır?** — Okuman gereken sayfalar birikti mi? Tarayıcının içinde çalışan, ücretsiz ve açık kaynaklı bir yapay zekâ ajanı var: WebBrain. Kaydır, ne işine yarayacağına bak.
2. **Açık sayfayı ve PDF'i okuyor** — Chrome, Firefox ve Edge üzerinde çalışıyor. Açık web sayfalarını ve PDF dosyalarını okuyup içerikle ilgili sorularını yanıtlıyor. Uzun bir metne girmeden önce ona soru sorabilirsin.
3. **Modeli sen seçiyorsun** — Qwen, DeepSeek ve Gemma gibi açık modeller ya da OpenAI ve Anthropic modelleri seçilebiliyor. Yani tek bir sağlayıcıya bağlı kalmıyorsun.
4. **İstersen kendi bilgisayarında çalışsın** — Yerel model için llama.cpp, Ollama ve LM Studio kullanılabiliyor. Verinin nereye gideceğini düşünüyorsan bu seçenek ilgini çekebilir.
5. **Ücret konusu** — Açık kaynaklı yazılım ücretsiz. Model kurmak istemeyenler için ücretli Compass hizmeti de var. Kendi API anahtarını ya da yerel modelini kullanırsan ek ücret yok.
6. **Önce küçük bir görevle dene** — Önemli bir işe koşmadan, [denemek istediğin bir sayfa ya da PDF] üzerinde bir soruyla başla. Cevabı kaynağıyla karşılaştır. Sen hangi sayfada deneyeceksin? Yorumlara yaz, kaydet.

Sekmeler birikti, PDF uzun, vakit az. Böyle anlarda sayfayı senin yerine okuyup soruları yanıtlayan bir tarayıcı asistanı işe yarayabilir.  
  
WebBrain açık kaynaklı ve ücretsiz. Modeli sen seçiyorsun; istersen kendi bilgisayarındaki yerel bir modelle de çalıştırabiliyorsun.  
  
📌 Kaydet, bir sonraki uzun PDF'te dene.

#yapayzeka #chrome #firefox #opensource #verimlilik #teknoloji

Puan (1–5): _5__

#### Taslak D

**Tarayıcında PDF okuyan açık kaynaklı bir yapay zekâ ajanı denemek ister misin?**
*carousel*

1. **Kendi modelinle çalışan bir tarayıcı ajanı** — Açık sayfayı ya da PDF'i okuyup sorularını yanıtlayan bir tarayıcı eklentisi var: WebBrain. Kendi API anahtarını ya da yerel modelini kullanabiliyorsun.
2. **WebBrain nedir?** — Açık kaynaklı ve model bağımsız bir tarayıcı içi yapay zekâ ajanı (AI agent). Chrome, Firefox ve Edge'de çalışıyor. Haberde geliştiricisi olarak Emre Sokullu anılıyor.
3. **Ne işine yarar?** — Açık web sayfalarını ve PDF'leri okuyup içerik hakkındaki sorulara yanıt veriyor. Uzun bir makalede ya da rapor PDF'inde aradığını sorarak bulmayı deneyebilirsin.
4. **Ücret konusunda haber ne diyor?** — Kendi API anahtarını ya da yerel bir modeli kullanırsan WebBrain'e ayrıca ücret ödemiyorsun. Modelin kendi koşullarını ayrıca kontrol etmeyi unutma.
5. **Yerel model istersen** — Yerel modeller llama.cpp, Ollama ve LM Studio gibi araçlarla çalıştırılabiliyor. Hangisinin sana uyduğunu denemeden bilemeyiz, küçük bir PDF ile başla.
6. **İlk deneme için küçük bir plan** — 1) Eklentiyi kur. 2) Kendi anahtarını ya da yerel modelini bağla. 3) Bir PDF aç, içinden bir şey sor. 4) Cevabı PDF'te kontrol et.
7. **Kaydet, sonra dene** — Sen önce hangisini denerdin: PDF özeti mi, form doldurma mı? Yoruma yaz, bir sonraki gönderiyi ona göre seçelim.

Her PDF'i baştan sona okumaya vaktin yok mu? Tarayıcının içinde çalışan açık kaynaklı bir ajan var: WebBrain. Kendi API anahtarını ya da yerel modelini bağlayarak kullanabiliyorsun.  
  
İlk denemeni küçük bir PDF'le yap ve cevabı kaynakla karşılaştır.  
  
📌 Denemek istersen kaydet.

#yapayzeka #webbrain #açıkkaynak #tarayıcı #ollama #verimlilik

Puan (1–5): _5__

#### Taslak E

**Bu haftanın yapay zekâ haberlerinden 3'ü kullanımına dokunabilir**
*carousel*

1. **Bu hafta 3 haber seni ilgilendirebilir** — Webrazzi'nin haftalık yapay zekâ derlemesinden, kendi kullanımına dokunabilecek 3 gelişmeyi seçtim. Kaydır.
2. **1. Claude'da yaptığın araç uygulama olabilir** — Anthropic, Artifacts ile oluşturulan araçları Mac ve Windows'ta masaüstü uygulamasına dönüştüren Install as app özelliğini duyurdu. Araçlar ayrı pencerelerde açılan uygulamalara dönüşüyor.
3. **2. ChatGPT limitin değişiyor** — OpenAI, Chat ve Work deneyimlerini ortak bir kullanım limitinde birleştiriyor. Yoğun kullanan bazı aboneler limitlerine daha erken ulaşabilir.
4. **3. Matematik ispatı iddiası: temkinli ol** — Anthropic, bir Claude modelinin 1979'dan beri çözülemeyen Valiant varsayımına ispat ürettiğini duyurdu. Kaynağa göre sonuç henüz bağımsız matematikçiler tarafından kapsamlı biçimde doğrulanmadı.
5. **Sen hangisini deneyeceksin?** — Kullanım limitini ne kadar zorluyorsun? Yoruma yaz, haberi sonra tekrar bakmak için kaydet.

Haftalık yapay zekâ haberleri birikince hepsini takip etmek zor. Kendi kullanımına dokunabilecek üç tanesini ayıkladım: Claude'da araç yapıp masaüstü uygulamasına çevirmek, ChatGPT'de ortak limit düzenlemesi ve henüz kapsamlı biçimde doğrulanmamış bir matematik ispatı iddiası.  
  
Kaynak: Webrazzi, Yapay Zeka Gündemi #70.  
  
Sen en çok hangisini merak ettin? 👇

#yapayzeka #teknoloji #claude #chatgpt #anthropic #openai #haber

Puan (1–5): _5__

<!-- olcum:2026-12-02-merdiven-v2f:bitis -->
