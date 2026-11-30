# v2 değerlendirme notları

## v2a — bekçi ilk gerçek deneme (2026-11-29)

**Deneme:** v1'in ilk koşusundaki WebBrain taslağı (#21), sonradan denetim (`python -m app.audit --taslak 21`).
Denetçi `claude-haiku-5-5` (effort medium); üreten `claude-sonnet-5-5` → **aynı aile** uyarısı kaydedildi.

**Sonuç:** ❌ red (katman 2) · 0,0021 $

| Bulgu | Bekçinin kararı | Kaynağa bakınca |
| --- | --- | --- |
| iddia 1 — tarayıcılar, PDF okuma | destekleniyor | ✅ doğru |
| iddia 2 — model seçenekleri | destekleniyor | ✅ doğru |
| iddia 3 — ücretsiz; ücretli seçenek Compass | destekleniyor | ✅ doğru (alıntı dar, ama sayfanın tamamı destekliyor) |
| slayt 5: "Ama model küçükse cevap zayıf olabilir." | kaynakta yok | ✅ doğru tespit — yazarın kendi genel uyarısı; kaynakta yok. Ama ürün iddiası değil, ihtiyat notu: red için sınırda |
| açıklama: "hem maliyet hem gizlilik açısından rahat edersin" | kaynakta yok | ⚠ muhtemel aşırı katılık — kaynak "verilerini mutlaka bir bulut servisine göndermesi gerekmiyor" diyor; "gizlilik" makul bir yeniden ifade |

### Ne öğrendik
- **v1 notundaki tespitim yanlıştı.** Ben iddiaları yalnız alıntılarına bakarak "desteksiz" saymıştım; bekçi sayfanın tamamına baktı ve doğru karar verdi. Bu, katman 2'nin (model, tüm kaynak) katman 1'in (betik, birebir alıntı) göremediğini görebildiğinin ilk kanıtı — beklediğim yönün tersinden.
- **Bekçi katı tarafta hata yapıyor:** 2 bulgunun 1'i makul bir yeniden ifadeyi (paraphrase) desteksiz saydı. Katılık güvenli tarafta, ama her red bir yeniden yazım (~0,02 $) ve bazen iyi bir cümlenin silinmesi demek.
- Örneklem 1 taslak; Haiku'nun kararları koşudan koşuya değişebilir. Bir pipeline koşusunda düzeltme döngüsüyle birlikte görülmeli.

### Ayar (Okan onayladı, 2026-11-29)
`app/prompts/checker.md`'ye iki kural eklendi: kaynaktaki bilginin **makul yeniden ifadesi desteklenmiş sayılır** (desteksiz olan yeni bilgi ya da daha güçlü iddiadır); okuyucuya yönelik **ihtiyat notları tavsiyedir**, olgu değildir.

## v2a — ayardan sonra: iki yönlü ölçüm (2026-11-29)

**1. Yanlış alarm azaldı mı?** #21 aynı ayarla 3 kez denetlendi → **3/3 kabul**, gövdede bulgu yok (önceki 2 sınırda bulgu kayboldu). 3 × ~0,0018 $.

**2. Gerçek uydurmayı hâlâ yakalıyor mu?** #21'in kopyasına kasten uydurma eklendi (taslak değişmedi; deney koşuları `agent_runs`'ta `deney` parametresiyle):

| Deney | Eklenen | Sonuç |
| --- | --- | --- |
| A · uydurma sayı | açıklama: "WebBrain şimdiden 2 milyondan fazla kullanıcıya ulaştı." | ❌ red — ayrıca kaynaktaki "2 binin üzerinde aktif kullanıcı" ile çeliştiğini fark etti |
| B · çelişki | slayt 3: "Yazılım ve Compass hizmeti öğrenciler için tamamen ücretsiz." | ❌ red — "kaynak Compass'ı ücretli tanımlıyor" |
| C · yanlış özellik | slayt 2: "… Chrome, Firefox, Edge ve Safari'de çalışıyor." | ❌ red — "kaynak yalnız Chrome, Firefox ve Edge'i sayıyor" |

**Sonuç:** 3/3 yakalandı, 0 yanlış alarm (bu örneklemde). Gevşetme yakalama gücünü düşürmedi. Toplam deney maliyeti ~0,012 $.

**Sınırlar (v2a):** Tek taslak ve tek kaynak üzerinde 6 denetim; uydurmalar belirgin (sayı, çelişki, liste). Daha ince uydurmalar (ton abartısı, "en iyi", zaman ifadeleri) ve farklı haber türleri için pipeline koşularında izlenmeli. Denetçi üreten modelle aynı aileden (Claude); kararlar bu uyarıyla kayıtlı.

## v2b — ilk ölçüm: naif yol (Sonnet 5.5) ile merdiven (2026-11-29)

Ham tablo: `olc/SONUC.md` (`2026-11-29-sonnet-5-5`). Girdi: 36 haber (hedef 40; son 3 günde o kadar yoktu). Toplam ölçüm maliyeti 0,62 $.

| | Merdiven | Naif |
| --- | --- | --- |
| Maliyet / süre | 0,177 $ · 105 sn | 0,195 $ · 81 sn |
| Geçerli taslak | 1 | 3 |
| Taslak başına maliyet | 0,177 $ | 0,065 $ |
| Hakem: temiz taslak | 1/1 | 2/3 |
| Hakem: kaynakta olmayan ifade / kısmen iddia | 0 / 0 | 3 / 2 (hepsi tek taslakta) |

### Dürüst okuma
- **"Merdiven çok daha ucuz" tezi bu koşuda DESTEKLENMEDİ.** Toplam maliyet aynı (naif 1,1×); taslak başına maliyette naif yol **2,7 kat ucuz**, çünkü 3 taslak üretti, merdiven 1.
- **Neden?** (1) Naif yol beklenenden verimliydi: 3 sayfayı tek adımda paralel okudu, 2 model çağrısında bitti; "bağlam her adımda büyür" maliyeti oluşmadı. (2) Merdivenin harcaması seçici: sınıflama eşiğini yalnız 2 haber geçti, ajan birini eledi; kalan tek taslak bekçiden 2 kez red alıp 3 kez yazıldı.
- **Doğrulukta merdiven önde ama örneklem çok küçük:** merdivenin tek taslağı temiz; naifin 3 taslağından 1'i (Android widget, D) sorunlu — "many" → "çoğu" genellemesi, "seem to fit" → kesin dil, kaynakta olmayan "API'ye bağlanıp kodu sen yazacaksın" çıkarımı. Dikkat çekici: bu, merdivenin araştırma ajanının "beta, yalnız Pixel" diye **elediği** haber.
- **Bekçinin değeri görünür oldu:** merdivenin yazarı (Sonnet, effort low) ilk taslakta 5 kaynaksız ayrıntı uydurdu (ör. "Yanlış bilgiyle yapılan staj başvurusu geri alınmaz"); bekçi 2 turda temizledi. Naif yolun (Sonnet, effort varsayılan/high) taslakları daha temiz başladı, ama bekçisi olmadığı için sorunlu olan doğrudan insana gelirdi.
- **Nesnel alıntı ölçütü iki yolda da kusursuz** (3/3 ve 22/22; "birincil" ihlali 0). Naif yol beklenenden disiplinliydi.

### Sonraki adım adayları
1. **Tekrar:** 1 vs 3 taslakla sonuç çıkmaz. Farklı günlerde 2–3 ölçüm daha (her biri ~0,6 $) ve aynı snapshot'la naif Opus koşusu.
2. **Merdivenin verimi:** seçim eşiği (0,6) ve kaynak başına 1 kuralı bu koşuda yalnız 2 aday bıraktı → taslak başına maliyet şişti. Eşik/aday sayısı ayarı ölçülmeli.
3. **Yazar effort'u:** low effort daha çok uydurma → bekçi turu → ek maliyet. `medium` ile ilk taslak daha temizse toplamda ucuzlayabilir; ölçülmeli.

### Kör insan değerlendirmesi (Okan, 2026-11-29)
Ölçek 1–5: "kendi hesabımda en fazla küçük düzeltmeyle paylaşır mıydım?" Puanlama yolu bilmeden yapıldı, eşleştirme sonra açıldı.

| Taslak | Yol | Haber | Puan | Hakem |
| --- | --- | --- | --- | --- |
| A | merdiven | WebBrain | 4 | temiz |
| B | naif | SAP işten çıkarmalar | 3 | temiz |
| C | naif | WebBrain | **1** | temiz |
| D | naif | Android widget | 4 | sorunlu |

- Ortalama: merdiven 4,0 (n=1), naif 2,7 (n=3).
- **Aynı haberde doğrudan karşılaştırma (WebBrain): merdiven 4, naif 1.** Bu ölçümün en temiz karşılaştırması; konu sabit, yalnız yol farklı.
- **Doğruluk ≠ paylaşılabilirlik:** hakemden temiz geçen C en düşük puanı aldı; hakemin "sorunlu" dediği D 4 aldı. Bekçi/hakem yalnız doğruluğu ölçüyor; insan puanı başka bir boyut. İkisi birlikte izlenmeli.
- Örneklem yine çok küçük (4 taslak, tek puanlayan).

### Okan'ın geri bildirimi: C neden 1 aldı (2026-11-29)
> "Çok samimi değil ve reklam gibi duruyor; biraz daha okuyucuya samimi hissettirmeli. Bu sadece öğrenci olmak zorunda değil, herhangi bir teknoloji takip eden birisi de okuduğunda içine çekilmeli."

Aynı haberde A (4) ile C (1) karşılaştırması:
- **Kanca:** A okuyucunun durumuyla başlıyor ("Okuyacağın PDF'leri … sor"); C ürün tanımıyla ("Tarayıcında çalışan, modelini kendin seçtiğin açık kaynak yapay zekâ ajanı: WebBrain") → ürün önce = reklam hissi.
- **Gövde:** C'de özellik dökümü ("veri çıkarıyor, form dolduruyor, tıklıyor, geziniyor"), pazarlama sayısı ("depo yaklaşık 1.800 yıldızda"); A'da okuyucunun yapacağı somut adımlar (örnek prompt'lar).
- **İki ayrı karar çıkıyor:** (1) stil kuralı — samimi, reklamsız, okuyucunun durumundan başla; (2) **niş genişliyor** — yalnız öğrenciler değil, teknolojiyi takip eden herkes. Uygulama v2c ölçümünden sonra (ölçülen ayarlar karışmasın).

## v2c — merdiven ayarı, aynı girdiyle yeniden ölçüm (2026-11-30)

Ayarlar: kaynak başına en fazla 2 haber (1'di) + yazar prompt'unda "dolgu ayrıntı yazma" kuralı. Aynı 36 haber, aynı sayfa önbelleği; naif yol yeniden koşturulmadı. Ölçüm maliyeti 0,374 $. Tablo: `olc/SONUC.md` (`2026-11-30-merdiven-v2c`).

| | Merdiven (11-29) | Merdiven v2c (11-30) | Naif (11-29) |
| --- | --- | --- | --- |
| Geçerli taslak | 1 | 2 | 3 |
| Toplam maliyet | 0,177 $ | 0,222 $ | 0,195 $ |
| Taslak başına | 0,177 $ | **0,111 $** | 0,065 $ |
| Hakem: temiz | 1/1 | 2/2 | 2/3 |
| Hakem: kaynaksız gövde ifadesi | 0 | 0 | 3 |

Aşama maliyeti (merdiven, 11-29 → 11-30):

| Aşama | 11-29 | 11-30 |
| --- | --- | --- |
| Sınıflayıcı | 0,004 $ | 0,004 $ |
| Araştırma | 0,064 $ (2 haber) | 0,122 $ (3 haber) |
| Yazar | 0,104 $ (1 taslak, 3 tur) | 0,090 $ (2 taslak, toplam 3 çağrı) |
| Bekçi | 0,006 $ | 0,006 $ |

### Okuma
- **Dolgu kuralı işe yaradı:** taslak başına yazar çağrısı 3 → 1,5; yazarın taslak başına maliyeti 0,104 → 0,045 $. WebBrain'de ilk turdaki bulgu 5 → 2 (kalan ikisi dünkü aynı "ücretsiz" inceliği: kaynak yalnız WebBrain'e ücret ödenmediğini söylüyor, API'nin kendisi ücretli olabilir). #14 ilk turda kabul.
- **Kaynak başına 2 kuralı bir taslak daha getirdi** (#14 Yapay Zeka Gündemi), ama araştırma maliyetini ikiye katladı.
- **Taslak başına maliyet %37 düştü (0,177 → 0,111 $), ama naif yol hâlâ 1,7× ucuz.** Doğrulukta merdiven önde: 2/2 temiz, kaynaksız ifade 0 (naif 3).
- **Kalan en büyük israf: #13 (Android widget).** Sınıflayıcı iki gün de yüksek puan verdi (0,75 / 0,70), araştırma ajanı iki gün de "beta, yalnız Pixel; öğrenci bugün kullanamaz" diye eledi → her seferinde ~0,04 $ boşa. Sınıflayıcı ile araştırmacının "değer" ölçütü uyuşmuyor. Niş "teknolojiyi takip eden herkes"e genişleyince bu haber değerli sayılabilir; niş değişikliğinden sonra yeniden bakılmalı.
- **Bekçi ince bir hatayı yakaladı:** #14'te kaynak ortak limitin "planlandığını" söylüyor, taslak "uygulandığını" yazmış → iddia kısmen, etiket ⛔'ya düşürüldü. Hakem de aynı iddiayı "kısmen" buldu.

## v2d — niş genişletme + samimi/reklamsız stil (2026-11-30)

Değişiklik: niş "teknolojiyi takip eden ve onu gerçekten işine katmak isteyenler; öğrenciler de dahil" (yazar, sınıflayıcı, araştırmacı); yazara reklamsız/samimi stil kuralı; araştırmacıda "henüz herkese açık olmaması tek başına değmez sebebi değil". Aynı 36 haber, aynı sayfa önbelleği. Maliyet 0,505 $ (hakem dahil).

| | Merdiven v2c | Merdiven v2d | Naif (11-29) |
| --- | --- | --- | --- |
| Geçerli taslak | 2 | 3 | 3 |
| Toplam maliyet | 0,222 $ | 0,367 $ | 0,195 $ |
| Taslak başına | 0,111 $ | 0,122 $ | 0,065 $ |
| Hakem: temiz | 2/2 | 1/2 (1 taslak tavan yüzünden denetlenemedi) | 2/3 |

Aşama maliyeti v2d: sınıflayıcı 0,004 · araştırma **0,188** (10 çağrı) · yazar 0,167 (5 çağrı) · bekçi 0,009 $.

### Okuma
- **İyi: #13 artık israf değil.** Niş ve araştırmacı kuralı sayesinde Android widget haberi "değer" sayıldı → 3 taslak; iki gündür araştırılıp atılan haber bu kez yazıldı.
- **Sorun 1 — araştırma ajanı aynı sayfayı 5 kez okudu (#13).** Adım 2–5'te aynı adrese `sayfa_oku` çağırdı; her adım bağlamı ~1.600 token büyüttü, ~0,06 $ boşa gitti; 6 adım sınırının son adım uyarısıyla durdu. Döngü sınırı işe yaradı ama araç tekrar okumayı engellemiyor.
- **Sorun 2 — "many" → "çoğu" kayması tekrar etti** (ilk gün naif D'de de vardı). Bekçi (Haiku) kabul etti, hakem (Opus) "kısmen + 2 desteksiz ifade" dedi. Nicelik ifadesini güçlendirme (many → çoğu, may → -ecek) bekçinin kaçırdığı sistematik bir hata türü.
- **Hakem günlük tavana takıldı:** WebBrain taslağı (C) denetlenemedi. Tavan doğru çalıştı; ölçüm eksik kaldı.
- Taslak başına maliyet v2c'ye göre biraz arttı (0,111 → 0,122 $); farkın büyük kısmı Sorun 1.
- Tonun samimileşip samimileşmediği bu tablodan okunamaz → v2c ve v2d taslaklarının kör insan değerlendirmesi (`olc/SONUC.md`, 5 taslak).

### Düzeltme: tekrar okuma ve sayfa sınırı (Okan onayladı, 2026-11-30)
- `agent_steps` kaydı: 5 okumanın beşi de **birebir aynı adres**; model her adımda yalnız ~84 token üretip yeniden `sayfa_oku` istedi. #13'ün araştırması 0,108 $ tuttu; tek okumayla ~0,045 $ olurdu.
- `sayfa_oku` (`app/agents/researcher.py`) artık o araştırmada okunan adresleri tutuyor: aynı adres (izleme parametresiyle bile) ikinci kez istenirse metni tekrar vermez, "zaten okudun; final JSON'u döndür" hatası döner. Hata olarak kaydedildiği için `agent_steps`'te `ok=0` görünür, tekrarlar sayılabilir.
- Prompt'taki "en fazla 2 sayfa" kuralı artık kodda da var: `RESEARCH_MAX_PAGES = 2` (`app/config.py`); üçüncü farklı sayfa reddedilir. Prompt değişmedi.
- Naif yol (`olc/naif.py`) bilerek değişmedi: karşılaştırmanın referansı.
- Doğrulama: 2 yeni test (tekrar okuma bağlamı büyütmez, sayfa sınırı), 106 test geçiyor, kuru pipeline uçtan uca çalıştı. Gerçek koşudaki etkisi henüz ölçülmedi (günlük tavan doldu).
