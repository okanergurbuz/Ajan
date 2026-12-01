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

### Kör insan değerlendirmesi: v2c ve v2d (Okan, 2026-11-30)
| Taslak | Koşu | Haber | Format | Puan |
| --- | --- | --- | --- | --- |
| A | v2d | #13 Android widget | reel | 4 |
| B | v2c | #28 WebBrain | carousel | 4 |
| C | v2d | #14 Yapay Zeka Gündemi (3 başlıklı derleme) | carousel | 3–4 |
| D | v2c | #14 Install as app | reel | 4 |
| E | v2d | #28 WebBrain | carousel | 4 |

- Ortalama: v2c 4,0 · v2d ≈ 3,8. Beş taslakla bu fark anlamlı değil: niş ve ton değişikliği puanı ne yükseltti ne düşürdü.
- Kitle genişlemesi metne yansıdı: aynı WebBrain haberi v2c'de "Ödev araştırmasında…" (#öğrenci #ödev) diye, v2d'de "40 sayfalık PDF'i…" diye açılıyor; ikisi de 4.
- En düşük puan derleme taslakta (C). `writer.md` "her gönderi tek bir fikir anlatır" diyor; 3 başlıklı bülten bu kuralı esnetiyor.
- Hiçbir taslak 5 almadı; merdiven taslakları üç ölçümdür 4'te. 5 için neyin eksik olduğu henüz bilinmiyor.
- Okan'ın sorusu: reel'lerdeki "ses" satırları nasıl seslendirilecek? Sistem yalnız metin (ekran yazısı + seslendirme metni) üretiyor; görüntü, ses ve montaj insanın işi. Karar gerçek kullanımdan önce verilecek.

## v2e — tekrar okuma engeli + nicelik/kesinlik kuralı (2026-12-01)
Aynı 36 haberlik snapshot ve sayfa önbelleği, `--sadece-merdiven --onceki 2026-11-30-merdiven-v2d`. Merdiven 0,448 $ + hakem 0,214 $ = 0,662 $.

| Aşama | v2d | v2e |
| --- | --- | --- |
| Araştırma | 10 çağrı · 0,188 $ | 6 çağrı · 0,110 $ |
| …#13 (widget) | 6 adım · 0,108 $ | 2 adım · 0,032 $ |
| Yazar | 5 çağrı · 0,167 $ | 9 çağrı · 0,315 $ |
| Bekçi | 5 çağrı · 0,009 $ | 8 çağrı · 0,017 $ |
| Taslak başına | 0,122 $ | 0,149 $ |
| Hakem: temiz taslak | 1/2 | 2/3 |

### Okuma
- **Tekrar okuma engeli işe yaradı:** her araştırma tek sayfa okuması + tek geçmiş araması; araştırma maliyeti %42 düştü, #13'te 0,108 → 0,032 $.
- **Nicelik kuralı bekçiyi keskinleştirdi:** bekçi bu kez "seem to fit → uyuyor", "yalnızca Pixel", "kapsamlı doğrulanmadı → hiç doğrulanmadı", "WebBrain'e ücret yok → hiç ücret yok" kaymalarını yakaladı. Bulguların çoğu yerinde.
- **Bedeli düzeltme turları:** bekçi 3 taslağın üçünü de en az bir kez reddetti (v2d: biri). Yazar çağrısı 5 → 9, yazar maliyeti neredeyse iki katı. Her düzeltme turu araştırma + taslak + bulguların tamamını Sonnet'e yeniden gönderiyor; maliyetin büyük kısmı burada. Ayrıca 1 yazar çıktısı bozuk JSON'du (tekrarla düzeldi), sınıflayıcının bir grubu `max_tokens`'a takılıp tekrarlandı.
- **Hata tamamen bitmedi:** hakem #13'te ekran yazısında "çoğu widget" buldu (seslendirmede doğru "birçok" yazıyor) ve kancadaki "istediğin widget"ı fazla geniş saydı. Bekçi ekran yazısındaki kaymayı kaçırdı.
- **Naif yolla:** taslak başına 0,149 $'a karşı 0,065 $ (2,3×). Hakemde benzer: merdiven 2/3 temiz, 2 desteksiz ifade, 1 kısmen; naif 2/3 temiz, 3 desteksiz ifade, 2 kısmen. Merdiven bu veride ucuz değil ve doğrulukta açık fark yok; farkı tavanlar, kayıt, kaynak zorunluluğu ve haber seçimi.
- **Gerçek kullanım için uyarı:** günde bir koşu ~0,45 $ tutarsa ay ~13,5 $ eder; aylık 10 $ tavanı ayın 22. gününde durdurur. Gerçek kullanımdan önce düzeltme turlarının maliyeti düşürülmeli ya da koşu sıklığı/taslak sayısı azaltılmalı.

## v2f — nokta düzeltme + Opus son kontrol + koşu başına 2 taslak (yazıldı 2026-12-01, ölçüldü 2026-12-02)
Okan'ın önceliği (2026-12-01): haftada 3–4 gönderi, **doğruluk en önemlisi**, olabildiğince ucuz. Bu hacimde bütçe darboğaz değil; para doğruluğa harcanabilir.

- **Nokta düzeltme** (`app/duzelt.py`): bekçi red verince yazar taslağı baştan yazmaz; yalnız `{yer, eski, yeni}` listesi döndürür, betik eski parçayı taslakta birebir ve tek yerde bulursa yerleştirir. Bulamazsa hiçbir düzeltme yarım uygulanmaz; bir kez daha denenir, olmazsa eski yol (baştan yazım). Amaç: daha az çıktı token'ı ve düzeltilirken araya yeni hata girmemesi (v2e'de iki taslak ikinci turda yeni bir bulgudan red almıştı).
- **Bekçi bulgusunda kesin yer:** `sahne 5 ekranda` / `sahne 5 seslendirme`, `slayt 3 başlık` / `slayt 3 metin` (v2e'de kaçan "çoğu widget" ekran yazısındaydı).
- **Son kontrol (katman 3):** bekçiden geçen son taslak aynı denetçi prompt'uyla bir kez `claude-opus-5-5`'e sorulur. Bulgu varsa bir nokta düzeltme + bekçi yeniden denetler; betik bulgunun metinde kalıp kalmadığını birebir arar. Çözülemeyen bulgu taslağı reddetmez: `⚠ son kontrol bulgusu` notu hub'da sarı uyarı olarak görünür, kararı insan verir. Son kontrol yapılamazsa "atlandı" notu düşer (kabul değildir).
- **Koşu başına en fazla 2 taslak** (`WRITE_TOP_N`): 3 haber araştırılır, değer bulunanlardan ilk 2'si yazılır; kalan "yazılmadı" notuyla elenir.
- **Ölçüm notu:** son kontrol ve hakem aynı model (Opus); hakem artık merdiven için bağımsız değil. Bundan sonra doğruluğun asıl ölçüsü kör insan değerlendirmesi ve hub'daki onay/ret verisi.
- Doğrulama: 134 test (nokta düzeltme yerleştirme kuralları, yeniden deneme, baştan yazıma düşme, son kontrolün giderilen/çözülemeyen bulgusu, hub uyarısı, taslak sınırı), kuru pipeline uçtan uca. Gerçek ölçüm (≈0,55 $) günlük tavan nedeniyle 2026-12-02'ye kaldı (bugün 0,662 $ harcandı).

### Kör insan değerlendirmesi: v2d ve v2e (Okan, 2026-12-01)
| Haber | v2d | v2e |
| --- | --- | --- |
| #14 Yapay Zeka Gündemi (carousel) | C · 4 | A · **5** |
| #13 Android widget (reel) | F · **5** | B · 3 |
| #28 WebBrain (carousel) | E · 4 | D · 4 |
| Ortalama | 4,33 | 4,00 |

- **İlk 5'ler geldi:** v2e'nin derleme carousel'i (A) ve v2d'nin widget reel'i (F).
- **Aynı taslaklar iki kez puanlandı:** v2d'nin üç taslağı 2026-11-30'da da puanlanmıştı (widget 4, derleme 3–4, WebBrain 4); bugün 5, 4, 4. Puanlayıcı kayması yaklaşık +0,5 → küçük farklar anlamlı değil.
- **Dikkat çeken tek fark — widget (#13):** v2e'nin reel'i 3, v2d'ninki 5. v2e metni nicelik kuralıyla daha temkinli ("uyuyor gibi görünüyor", "telefonuna henüz gelmemiş olabilir", "Bunu aklında tut") ama daha kopuk okunuyor; v2d'ninki akıcı ("Ama bir detay var…") ama hakeme göre iki kayması vardı ("çoğu", "uyuyor"). **Okan'ın gerekçesi: "çok bülten gibi geldi."** Yani sorun yalnız temkin dili değil: madde madde olgu sıralayan, haber okur gibi bir anlatım; okuyucunun durumuyla bağ kuran bir akış (F'deki "Ama bir detay var…") yok. Stil kuralı adayı: "olguları sıralama; okuyucuya tek bir şey anlat, temkini o akışın içinde ver." Tek veri noktası; gerçek kullanımda ret nedenleriyle ("ton") doğrulanacak, prompt değişikliği Okan'ın onayıyla. Reel artık üretilmiyor (format kararı), ama aynı dil carousel'de de çıkabilir.

### Format kararı (Okan, 2026-12-01)
İlk etapta seslendirme yapılmayacak; taslaklar doğrudan feed gönderisi olarak paylaşılabilmeli. Otomatik üretim **yalnız carousel** (`app/config.py` → `AKTIF_FORMATLAR = ("carousel",)`). Reel ve tek görsel için şema, yazar prompt'u, bekçi ve hub hazır duruyor; listeye eklenince sırayla dönerek üretilir (ör. `("carousel", "reel")`). v2f ölçümü bu ayarla yapılacak. Görseller (slayt tasarımı) şimdilik insanın işi; slayt metinlerini şablona basan bir betik (0 token) gerçek kullanımdan sonra değerlendirilecek.

### v2f ölçümü (2026-12-02)
Aynı 36 haberlik snapshot ve sayfa önbelleği, `--sadece-merdiven --onceki 2026-12-01-merdiven-v2e`, yalnız carousel. Merdiven 0,276 $ + hakem 0,122 $ = 0,397 $.

| Aşama | v2e | v2f |
| --- | --- | --- |
| Sınıflayıcı | 5 çağrı · 0,005 $ | 4 çağrı · 0,004 $ |
| Araştırma (3 haber) | 6 çağrı · 0,110 $ | 6 çağrı · 0,107 $ |
| Yazar | 9 çağrı · 0,315 $ | 2 çağrı · 0,064 $ |
| Bekçi (Haiku) | 8 çağrı · 0,017 $ | 2 çağrı · 0,004 $ |
| Son kontrol (Opus) | — | 2 çağrı · 0,098 $ |
| Taslak | 3 (2 carousel, 1 reel) | 2 carousel |
| Taslak başına | 0,149 $ | 0,138 $ |
| Hakem: temiz taslak | 2/3 | 2/2 (7/7 iddia destekleniyor) |

#### Okuma
- **Bu koşuda hiçbir taslak red almadı.** İki taslak da bekçiden ilk turda, Opus son kontrolden bulgusuz geçti; hakem de ikisini temiz buldu. Yani **nokta düzeltme gerçek veride hiç çalışmadı**: maliyete etkisi ölçülmedi, yalnız testlerle doğrulandı. Gerçek kullanımda `llm_calls` tablosundaki `duzeltme` satırlarıyla izlenecek.
- **Aynı haber, farklı yol:** WebBrain (#28) v2e'de bekçiden iki kez red almıştı, bu kez ilk turda kabul. Yazar prompt'u değişmedi, bekçinin yalnız yer etiketleri değişti; fark büyük ölçüde model çıktısının koşudan koşuya değişmesi. Tek koşudan "yazar iyileşti" sonucu çıkmaz.
- **Son kontrol pahalı kalem:** taslak başına ~0,049 $, merdivenin %35'i; taslak başına yazardan (~0,032 $) pahalı. Okan'ın önceliği doğruluk olduğu için bilinçli bir harcama. Bu koşuda bulgu çıkarmadı; değeri, v2e'deki "çoğu widget" gibi bekçinin kaçırdığını yakaladığı koşularda görülecek. Hakem de Opus olduğundan "2/2 temiz" bağımsız bir doğrulama değil.
- **Araştırmacı derlemeyi bu kez eledi:** v2e'de Okan'dan 5 alan Yapay Zeka Gündemi #70 (#14) bu koşuda "değmez" dendi: tek odak yok, her başlık ikincil kaynaktan özetlenmiş. Aynı sayfa, aynı prompt, farklı karar. Gerekçe doğruluk önceliğiyle tutarlı, ama Okan'ın beğendiği türü kaçırıyor. Bunun düzgün yeri bekleme listesindeki "liste / araç derlemesi" türü; şimdilik değişiklik yok.
- **Bütçe:** koşu 0,276 $, koşu tavanının (0,50 $) yarısı. Gerçek kullanımda sınıflayıcı taze haberle çalışır ve düzeltme turu çıkabilir; koşu başına 0,30–0,40 $ varsayımıyla haftada 4 koşu ayda ~5–7 $ eder, 10 $ tavanının altında. v2e'deki "ayın 22'sinde durur" uyarısı bu hacimle kalktı.
- **Naif yolla:** taslak başına 0,138 $'a karşı 0,065 $ (2,1×). Merdiven hâlâ ucuz değil; farkı doğruluk katmanları (betik alıntı denetimi, bekçi, Opus son kontrol), tavanlar ve kayıt. Dürüst okuması v2 kapanış notunda.
#### Kör insan değerlendirmesi: v2e ve v2f (Okan, 2026-12-02)
| Taslak | Koşu | Haber | 2026-12-01 | 2026-12-02 |
| --- | --- | --- | --- | --- |
| A | v2e | #13 Android widget (reel) | 3 | **5** |
| B | v2f | #1 Rocket kapanıyor (carousel) | — | **5** |
| C | v2f | #28 WebBrain (carousel) | — | **5** |
| D | v2e | #28 WebBrain (carousel) | 4 | **5** |
| E | v2e | #14 Yapay Zeka Gündemi (carousel) | 5 | **5** |

- **v2f'nin iki taslağı da 5:** "en fazla küçük düzeltmeyle paylaşırdım" çıtası geçildi.
- **Puanlayıcı kayması büyük:** v2e'nin aynı üç taslağı dün 3, 4, 5 aldı, bugün 5, 5, 5 (ortalama 4,0 → 5,0). Önceki tekrarda kayma ~+0,5'ti; bu kez +1.
- **"Bülten gibi" yorumu tekrarlanmadı:** dün 3 alan widget reel'i bugün 5 aldı. Stil kuralı adayı tek veri noktasıydı ve kendi tekrarında doğrulanmadı; prompt değişikliği yok. Gerçek kullanımda ret nedenleri ("ton") izlenecek.
- **Ölçek tavana dayandı:** beş taslağın hepsi 5. Bu kör puan artık sürümleri birbirinden ayıramıyor. Bundan sonra kalite sinyali hub'dan gelecek: onay oranı, onaylanan taslaktaki düzenleme miktarı, ret nedenleri.
