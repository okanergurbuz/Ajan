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

**Sınırlar:** Tek taslak ve tek kaynak üzerinde 6 denetim; uydurmalar belirgin (sayı, çelişki, liste). Daha ince uydurmalar (ton abartısı, "en iyi", zaman ifadeleri) ve farklı haber türleri için pipeline koşularında izlenmeli. Denetçi üreten modelle aynı aileden (Claude); kararlar bu uyarıyla kayıtlı.
