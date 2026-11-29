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

Puan (1–5): ___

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

Puan (1–5): ___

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

Puan (1–5): ___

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

Puan (1–5): ___

<!-- olcum:2026-11-29-sonnet-5-5:bitis -->
