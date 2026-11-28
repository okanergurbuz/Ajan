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

### İyileştirme adayları (öncelik sırası önerisi)
1. Düzeltme turu nedenlerini kaydet (koşu kaydına) → neden 3/7 çağrı boşa gitti, görelim.
2. Çıktıyı kısalt: prompt'ta uzunluk hedefleri sıkılaştır (görsel metni ≤ 80, açıklama ≤ 600 karakter) → maliyet ve kesilme riski düşer.
3. Çeşitlilik: her istekte farklı bir "açı" ver (araç tanıtımı / hata / karşılaştırma / iş akışı / mit).
4. `iddialar` tanımını netleştir: yalnız doğrulanabilir olgu cümleleri.
5. Koşu tavanını gözden geçir (0,20 $ şu an 4 taslağa yetiyor).
