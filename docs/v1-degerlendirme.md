# v1 değerlendirme notları

## İlk gerçek pipeline koşusu — 2026-11-28

**Sonuç:** 2 taslak · 14 model çağrısı · 0,1553 $ · tavana takılmadı

| Aşama | Ne oldu | Maliyet |
| --- | --- | --- |
| 1 · Toplama (betik) | 8 kaynak, 2.472 öğe okundu; 81 yeni (son 3 gün), 2.391 eski | 0 $ |
| 2 · Sınıflama (Haiku) | 60 haber (tavan) → 23 aday, 37 elendi; 6 çağrı | ~0,003 $ |
| 3 · Seçim (betik) | 3 haber, her biri farklı kaynaktan (0,85 · 0,75 · 0,70) | 0 $ |
| 4 · Araştırma (ajan) | 3 haber × 2 model adımı; 2 "değer", 1 "değmez" | 0,0884 $ |
| 5 · Yazım + alıntı denetimi | 2 taslak; düşürülen alıntı yok | ~0,064 $ |

### İyi
- **Merdiven çalışıyor:** 2.472 öğenin yalnız 3'ü güçlü modele ulaştı; masrafın çoğu yalnız seçilen haberlere gitti.
- **Ajan verimli:** her haberde ilk adımda `sayfa_oku` ve `gecmis_ara`'yı aynı anda çağırdı, ikinci adımda bitirdi. Adım sınırına (6) yaklaşmadı.
- **Ajan gerçekten karar veriyor:** Android widget haberini "beta, yalnız Pixel'de" diye eledi.
- **Kaynaklı iddialar:** 6 iddianın 6'sı birebir alıntıyla sayfada bulundu; haber sitelerinden geldikleri için hepsi 🟡 ikincil (betik kuralı).
- Taslaklar haberi öğrenci açısından anlatıyor ("grup projesinde 3 kullanım", "ödev PDF'ini buluta yüklemeden oku").

### Sorunlu / sonraki adımlar
- **Alıntı ≠ anlam:** WebBrain taslağındaki bir iddia ("ücretli seçenek Compass") alıntının desteklediğinden fazlasını söylüyor; slayt 5'teki "veri bilgisayarında kalır" çıkarımı kaynakta yok. Birebir alıntı kontrolü bunları göremez → **v2 anlam denetçisi** (model) gerekli.
  - **Düzeltme (2026-11-29, v2a):** Bu tespit yanlıştı. Yalnız alıntılara bakılarak yapılmıştı; sayfanın tamamında ikisi de geçiyor ("Compass isimli ücretli yapay zeka hizmeti sunuluyor", "Yerel model tercih edildiğinde yapay zeka işlemleri kullanıcının kendi cihazında gerçekleştirilebiliyor"). Asıl ders: dar bir alıntı, iddianın desteksiz olduğu anlamına gelmez; denetim kaynak metnin tamamına karşı yapılmalı. Bekçinin bu taslaktaki gerçek bulguları için bkz. `v2-degerlendirme.md`.
- Sınıflama tavanı (60) ilk koşuda doldu; 21 haber "yeni" kaldı (sonraki koşuda sınıflanır). Günlük koşuda sorun değil.
- Resmî kaynaklardan (OpenAI, Google, HF, GitHub) son 3 günde seçime giren olmadı; hepsi haber sitesi. Birincil kaynaklı bir koşu henüz görülmedi.
- Sınıflayıcı puanları kaba (0,85 / 0,75 / 0,70); WhatsApp haberi AI/teknoloji nişinin kenarında. Eşik ve prompt birkaç koşudan sonra gözden geçirilmeli.
