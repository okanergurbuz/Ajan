# v2 kapanış notu (2026-12-02)

v2'nin hedefi: v1'in ürettiği taslakları **doğru** ve **paylaşılabilir** yapmak, bunu ölçerek göstermek.
Ayrıntılar ve ham tablolar: `docs/v2-degerlendirme.md`, `olc/SONUC.md`.

## Ne yapıldı
- **v2a · Bekçi:** her taslak önce betikle (alıntı kaynak sayfada birebir var mı), sonra Haiku ile (iddia kaynağı destekliyor mu) denetlenir. Red → en fazla 2 düzeltme turu.
- **v2b · Ölçüm düzeneği:** dondurulmuş 36 haberlik snapshot + sayfa önbelleği; aynı girdiyle "naif yol" (tek Sonnet ajanı) ve merdiven; kör hakem (Opus) ve kör insan puanı. Sonraki her değişiklik aynı girdiyle yeniden ölçüldü.
- **v2c–v2e · Ayarlar:** kaynak başına 2 haber, dolgu ayrıntı yasağı, niş ve samimi/reklamsız stil, araştırmacıda tekrar okuma engeli ve sayfa sınırı, nicelik/kesinlik kuralı.
- **v2f · Doğruluk katmanı:** nokta düzeltme (model yalnız eski → yeni verir, betik yerleştirir), Opus son kontrol, koşu başına en fazla 2 taslak, yalnız carousel.
- **Hub:** taslak inceleme, onay/ret/düzenleme, Arşiv (elle istatistik, CSV, yedek). Paylaşım düğmesi yok.
- **ANAYASA.md:** hesabın amacı ve ajanların karar sınırları, Okan'ın kendi cümleleriyle.

## Sayılarla (aynı 36 haber, aynı sayfalar)

| Ölçüm | Taslak | Taslak başına | Hakem: temiz | Kaynaksız gövde ifadesi | Kör insan puanı |
| --- | --- | --- | --- | --- | --- |
| Naif (11-29) | 3 | 0,065 $ | 2/3 | 3 | 2,7 |
| Merdiven v2b (11-29) | 1 | 0,177 $ | 1/1 | 0 | 4 |
| v2c (11-30) | 2 | 0,111 $ | 2/2 | 0 | 4,0 |
| v2d (11-30) | 3 | 0,122 $ | 1/2 (biri tavan yüzünden denetlenemedi) | 2 | 3,8 → 4,3* |
| v2e (12-01) | 3 | 0,149 $ | 2/3 | 2 | 4,0 → 5,0* |
| v2f (12-02) | 2 | 0,138 $ | 2/2 | 0 | 5,0 |

\* Aynı taslaklar ertesi gün yeniden puanlandı. Beş ölçümün toplam maliyeti ~2,56 $.

## Dürüst sonuç: merdiven ucuz değil
- **Başlangıç tezi çürüdü.** Tez şuydu: ucuz model eler, pahalı model yalnız seçilene yazar, böylece merdiven ucuz olur. Bu veride naif yol taslak başına 0,065 $; merdiven en iyi hâlinde 0,111 $, son hâlinde 0,138 $ (2,1×). Naif yol beklenenden verimliydi: 3 sayfayı tek adımda okudu, 2 çağrıda bitti. Merdivenin parası araştırmaya (her haber ayrı ajan) ve doğruluk katmanlarına gidiyor.
- **Merdivenin kazandığı yer denetlenebilirlik.** Kaynaksız gövde ifadesi naifte 3, merdivenin son ölçümünde 0. Her taslak betik + iki model katmanından geçiyor. Her karar `audits`, her kuruş `llm_calls` tablosunda. Tavanlar koşuyu durduruyor, durduğunu da yazıyor.
- **Bu karşılaştırmanın zayıf yanları:**
  - Naif yol 11-29'daki prompt'larla koştu; sonraki niş, stil ve nicelik kurallarını görmedi.
  - Hakem Opus; v2f'den beri son kontrol de Opus, yani hakem merdiven için bağımsız değil.
  - Tek snapshot, tek puanlayıcı.
- **Neden yine de merdiven:** Okan'ın önceliği doğruluk, hacmi haftada 3–4 gönderi (pazartesi, çarşamba, cuma koşusu; koşu başına en fazla 2 taslak). Bu hacimde merdiven ayda ~4–5 $ tutuyor, 10 $ sınırının altında. Fark ödenebilir.

## Ne öğrendik
1. **Ölçmeden "ucuz" denmez.** Tasarımın ana tezi ilk ölçümde çürüdü. Dondurulmuş girdi sayesinde sonraki her değişikliğin etkisi ayrı ayrı görülebildi.
2. **En büyük israf modelde değil, döngüdeydi.** Araştırmacı aynı sayfayı 5 kez okuyordu. Betikle engellenince araştırma maliyeti %42 düştü. Her düzeltmede taslağın baştan yazılması da yazar maliyetini ikiye katlamıştı; nokta düzeltme bunun için yazıldı.
3. **Ucuz bekçi sistematik hata türlerini kaçırıyor.** "many" → "çoğu" gibi nicelik kaymasını iki kez kaçırdı (v2d ve v2e; ikincisi ekran yazısındaydı), hakem yakaladı. Çözüm iki katmanlı: kural (nicelik/kesinlik) ve daha güçlü son kontrol.
4. **Doğruluk ≠ paylaşılabilirlik.** Hakemden temiz geçen bir taslak insandan 1 aldı ("reklam gibi"). Niş ve stil kuralları buradan çıktı.
5. **İnsan puanı kayıyor ve tavana dayandı.** Aynı taslak bir gün 3, ertesi gün 5 aldı; v2f'de beş taslağın hepsi 5. Küçük farklar anlamsız. Bundan sonra kalite sinyali gerçek kullanımdan gelecek: onay oranı, düzenleme miktarı, ret nedeni.

## Açık kalanlar
- **Nokta düzeltme ve son kontrol gerçekte ne kazandırıyor?** v2f ölçümünde hiçbir taslak red almadı. İkisi de yalnız testlerle doğrulandı; gerçek kullanımda sayılacak.
- **Araştırmacının "değer" kararı tutarsız.** Okan'dan 5 alan derleme (#14) bir sonraki koşuda "değmez" diye elendi.
- **Stil kuralı adayı ("bülten gibi") doğrulanmadı.** Kendi tekrarında 5 aldı; değişiklik yok.
- **Bekleyen karar:** `ANAYASA.md` §4 (asla paylaşılmayacaklar) boş.
- **Bekleme listesi:** slayt basıcı, liste/araç derlemesi türü, öneri defteri.

## Sırada
Zamanlayıcı (pazartesi, çarşamba, cuma 08:00; 2026-12-02'de yazıldı) → gerçek kullanım (hub'da onay/ret verisi birikir) → v3: istatistikten öğrenme.
