# v0 değerlendirme notları

## Koşu #1 — 2026-11-28 (claude-sonnet-5-5, ai-araclari, 5 istendi)

**Sonuç:** `tavan` · 4 taslak, 0 red · 7 çağrı · 32.058 girdi + 12.218 çıktı token · 0,1863 $

### Sayılar
- Taslak başına ~0,047 $ (beklenen 0,01–0,02 $ idi, ~3 kat fazla).
- 4 taslak için 7 çağrı → 3 taslak ilk denemede şemaya uymadı, düzeltme turunda geçti. Hata nedenleri kaydedilmiyor (yalnız son red kaydediliyor) → **görünmüyor**.
- Çağrı başına ~1.750 çıktı token; `max_tokens` = 2000'e çok yakın. Bazı ilk denemeler kesilmiş olabilir.
- 5. taslak, sıradaki çağrının en kötü durumu koşu tavanını (0,20 $) aşacağı için başlamadı. Tavan doğru çalıştı.

### İçerik (ilk izlenim)
İyi:
- Ton tutarlı: "sen" dili, abartı yok, somut prompt örnekleri.
- Uydurma sayı/fiyat/tarih yok; kişisel deneyim yerine `[kişisel deneyim: ...]` yer tutucusu bırakıldı (#2).
- Dört taslakta da "yapay zekâyı kopyalama değil düşünme aracı olarak kullan" çizgisi var.

Sorunlu:
- Dört taslak aynı mesajın varyasyonu (soru sor → kendin cevapla → kontrol et). Açı çeşitliliği düşük.
- #4 tek-görsel: `gorsel_metni` bir görsele sığmayacak kadar uzun (~150 karakter); açıklama blog yazısı uzunluğunda.
- #2 reel: toplam 33 sn, ama sahne 3–4 seslendirmeleri 8 sn'ye sığmayacak kadar uzun.
- `iddialar` listesine olgusal iddia yerine genel uyarılar yazılıyor (#1, #2).
- Hashtag'ler uzun ve birleşik (#mülakathazırlık, #stajhazırlığı) — aranma olasılığı düşük.

## Koşu #2 — 2026-11-28 (aynı ayarlar, çağrı kaydı açık)

**Sonuç:** `tavan` · 4 taslak, 0 red · 7 çağrı · 33.820 + 11.307 token · 0,1807 $

### Kök neden: görünmeyen düşünme token'ları
- 3 düzeltme turunun **üçü de** `stop_reason = max_tokens`: ilk denemeler 2.000 çıktı token'ında kesilmiş.
- Ama kesilen yanıtların metni yalnız 1.180–1.570 karakter (~500 token). Kalan ~1.500 token görünmüyor.
- Neden: `claude-sonnet-5-5`'te `thinking` parametresi verilmezse **adaptive thinking açık** çalışır, effort varsayılanı `high`'tır.
  Düşünme token'ları `output_tokens`'a sayılır, `max_tokens`'tan düşer ve faturalanır; varsayılan `display: "omitted"` olduğu için metinde görünmez.
- Yani maliyetin büyük kısmı düşünmeye gidiyor, sonra yanıt kesiliyor, düzeltme turu bir kez daha ödüyor.

### Düzeltme seçenekleri
- `output_config.effort` → `low`: düşünmeyi azaltır; belgeler sohbet/basit üretim için `low` öneriyor.
- `thinking: {"type": "between_tools"}`: Sonnet 5.5'te düşünmeyi kapatır (araç yoksa tamamen). `{"type": "disabled"}` bu modelde 400 döner.
- `max_tokens`'ı yükseltmek: kesilmeyi önler ama düşünmeyi azaltmaz; ayrıca bütçe bekçisinin en kötü durum hesabını büyütür.

## Koşu #3 — 2026-11-28 (effort = low, max_tokens = 4000, 2 taslak deneme)

**Sonuç:** `tamam` · 2 taslak, 0 red · 2 çağrı · 9.158 + 1.922 token · 0,0375 $

| | Koşu #2 (effort high, 2000) | Koşu #3 (effort low, 4000) |
| --- | --- | --- |
| Taslak başına maliyet | ~0,045 $ | ~0,019 $ |
| Taslak başına çağrı | 1,75 | 1,0 |
| Çağrı başına çıktı token'ı | ~1.600 (kesilenler 2.000) | ~960 |
| Kesilen yanıt | 3/7 | 0/2 |

- Maliyet ~2,4 kat düştü, düzeltme turu kalmadı. Artık maliyetin yaklaşık yarısı girdi (~4.500 token/çağrı; çoğu prompt'taki şema).
- Kalite ilk okumada düşmüş görünmüyor: iki taslak da somut, uydurma yok, yer tutucu kuralına uyuyor. Örneklem küçük (2); 5'lik bir koşuyla teyit edilmeli.
- Hâlâ geçerli: açıklamalar uzun, hashtag'ler birleşik ve uzun.

### İyileştirme adayları (öncelik sırası önerisi)
1. Düzeltme turu nedenlerini kaydet (koşu kaydına) → neden 3/7 çağrı boşa gitti, görelim.
2. Çıktıyı kısalt: prompt'ta uzunluk hedefleri sıkılaştır (görsel metni ≤ 80, açıklama ≤ 600 karakter) → maliyet ve kesilme riski düşer.
3. Çeşitlilik: her istekte farklı bir "açı" ver (araç tanıtımı / hata / karşılaştırma / iş akışı / mit).
4. `iddialar` tanımını netleştir: yalnız doğrulanabilir olgu cümleleri.
5. Koşu tavanını gözden geçir (0,20 $ şu an 4 taslağa yetiyor).
