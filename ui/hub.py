"""Content Hub — taslakları incele, onayla, reddet, düzenle; paylaşılanları arşivde takip et.

Paylaşım düğmesi YOK: gönderiyi Instagram'da insan paylaşır, sonra burada işaretler.
İstatistikleri de insan Instagram'da görüp arşive elle girer; hub Instagram'a bağlanmaz.
Hub model çağırmaz (0 $). Yalnız localhost'ta açılır (.streamlit/config.toml).

Çalıştırma (proje kökünden):  streamlit run ui/hub.py
"""
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from app import arsiv as arsiv_mod  # noqa: E402
from app import config, review, slayt, yedek, zamanla  # noqa: E402
from app.config import load_settings  # noqa: E402
from app.db.repo import Repo  # noqa: E402
from app.schemas import ETIKET_EMOJI, short_error  # noqa: E402

DURUMLAR = {"İncelenecek": "taslak", "Onaylanan": "onaylandi", "Paylaşılan": "paylasildi", "Reddedilen": "reddedildi"}
HABER_DURUMLARI = ["hepsi", "yeni", "elendi", "siniflandi", "secildi", "arastirildi", "yazildi", "reddedildi"]
_MD_OZEL = str.maketrans({c: "\\" + c for c in "\\`*_[]<>#|~$"})


def md(s: str | None) -> str:
    """Model ve kaynak metni markdown/LaTeX olarak yorumlanmasın; satır sonları korunsun."""
    return (s or "").translate(_MD_OZEL).replace("\n", "  \n")


def bildir(mesaj: str) -> None:
    st.session_state["bildirim"] = mesaj


# --- Taslaklar --------------------------------------------------------------------

def icerik(data: dict) -> None:
    for s in data.get("slaytlar", []):
        st.markdown(f"**{s['no']}. {md(s['baslik'])}**  \n{md(s['metin'])}")
    for n, s in enumerate(data.get("sahneler", []), 1):
        st.markdown(f"**Sahne {n}** · {s['sure_sn']} sn · *ekranda:* {md(s['ekranda'])}  \n🎙 {md(s['seslendirme'])}")
    if data.get("gorsel_metni"):
        st.markdown(f"**Görsel metni:** {md(data['gorsel_metni'])}")
    st.markdown("**Açıklama**")
    st.markdown(md(data["aciklama"]))
    st.caption(" ".join(data["hashtagler"]))


def yan_bilgi(repo: Repo, row, data: dict) -> None:
    if data.get("iddialar"):
        st.markdown("**İddialar**")
        for i in data["iddialar"]:
            st.markdown(f"{ETIKET_EMOJI[i['etiket']]} {md(i['metin'])}")
            alt = []
            if i.get("alinti"):
                alt.append(f"“{md(i['alinti'])}”")
            if (i.get("kaynak") or "").startswith(("https://", "http://")):   # ⛔ iddiada kaynak null
                alt.append(f"[kaynak]({i['kaynak']})")
            if alt:
                st.caption(" · ".join(alt))
    for e in data.get("eksik_bilgiler", []):
        st.markdown(f"⚠ *eksik:* {md(e)}")
    audits = repo.audits_for_post(row["id"])
    if audits:
        def etiket(a) -> str:
            if a["layer"] == 3:
                return "son kontrol"
            return "sonradan" if a["round"] == 0 else f"tur {a['round']}"
        turlar = " → ".join(f"{etiket(a)}: {a['verdict']}" for a in audits)
        aile = " · ⚠ denetçi aynı aileden" if any(a["same_family"] for a in audits) else ""
        st.caption(f"🛡 Bekçi: {turlar}{aile}")
    # Makinenin insana bıraktığı uyarılar (ör. son kontrolün çözülemeyen bulgusu, kısmen desteklenen iddia)
    for n in (row["note"] or "").split("; "):
        if n.startswith(("⚠", "⛔")):
            st.warning(md(n[:400]))
    if row["reject_reason"]:
        st.warning(f"Makine reddi: {row['reject_reason'][:300]}")
    gecmis = repo.reviews_for_post(row["id"])
    if gecmis:
        satirlar = []
        for r in gecmis:
            ek = (f" ({review.RET_NEDENLERI.get(r['reason'], r['reason'])})" if r["reason"] else "") \
                 + (f" · %{r['edit_ratio'] * 100:.0f} değişiklik" if r["edit_ratio"] is not None else "") \
                 + (f" · {r['note']}" if r["note"] else "")
            satirlar.append(f"{r['created_at'][:16]} {r['action']}{ek}")
        st.caption("👤 " + " · ".join(md(s) for s in satirlar))


def duzenleme_formu(repo: Repo, row, data: dict) -> None:
    pid = row["id"]
    with st.form(key=f"form_{pid}"):
        st.markdown("**Düzenle** (iddialar kaynak bütünlüğü için düzenlenemez)")
        kanca = st.text_input("Kanca", data["kanca"], key=f"{pid}_kanca")
        slaytlar = [{"no": s["no"],
                     "baslik": st.text_input(f"Slayt {s['no']} başlık", s["baslik"], key=f"{pid}_sb{s['no']}"),
                     "metin": st.text_area(f"Slayt {s['no']} metin", s["metin"], key=f"{pid}_sm{s['no']}", height=80)}
                    for s in data.get("slaytlar", [])]
        sahneler = [{"sure_sn": s["sure_sn"],
                     "ekranda": st.text_input(f"Sahne {n} ekranda", s["ekranda"], key=f"{pid}_se{n}"),
                     "seslendirme": st.text_area(f"Sahne {n} seslendirme", s["seslendirme"], key=f"{pid}_ss{n}", height=70)}
                    for n, s in enumerate(data.get("sahneler", []), 1)]
        gorsel = (st.text_input("Görsel metni", data["gorsel_metni"], key=f"{pid}_gorsel")
                  if data.get("gorsel_metni") else None)
        aciklama = st.text_area("Açıklama", data["aciklama"], key=f"{pid}_aciklama", height=160)
        etiketler = st.text_input("Hashtag'ler (boşlukla ayır)", " ".join(data["hashtagler"]), key=f"{pid}_tags")
        kaydet, vazgec = st.columns(2)
        k = kaydet.form_submit_button("💾 Kaydet", type="primary")
        v = vazgec.form_submit_button("Vazgeç")
    if v:
        st.session_state[f"edit_{pid}"] = False
        st.rerun()
    if k:
        yeni = {"kanca": kanca, "slaytlar": slaytlar, "sahneler": sahneler, "gorsel_metni": gorsel,
                "aciklama": aciklama, "hashtagler": etiketler.split()}
        try:
            oran = review.duzenle(repo, pid, yeni)
        except ValueError as e:  # şema hatası ya da geçersiz işlem
            st.error(f"Kaydedilmedi: {short_error(e)}")
            return
        st.session_state[f"edit_{pid}"] = False
        bildir(f"#{pid} kaydedildi (%{oran * 100:.0f} değişiklik)." if oran else f"#{pid}: değişiklik yok.")
        st.rerun()


def aksiyonlar(repo: Repo, row) -> None:
    pid, durum = row["id"], row["status"]
    c1, c2, c3, c4 = st.columns(4)
    if durum == "taslak" and c1.button("✅ Onayla", key=f"onay_{pid}", type="primary"):
        oran = review.onayla(repo, pid)
        bildir(f"#{pid} onaylandı" + (f" (toplam %{oran * 100:.0f} düzenleme)." if oran else "."))
        st.rerun()
    if durum in ("taslak", "onaylandi"):
        with c2.popover("❌ Reddet"):
            neden = st.selectbox("Neden", list(review.RET_NEDENLERI), format_func=review.RET_NEDENLERI.get,
                                 key=f"neden_{pid}")
            not_ = st.text_input("Not (isteğe bağlı)", key=f"retnot_{pid}")
            if st.button("Reddi kaydet", key=f"ret_{pid}"):
                review.reddet(repo, pid, neden, not_)
                bildir(f"#{pid} reddedildi: {review.RET_NEDENLERI[neden]}.")
                st.rerun()
        if c3.button("✏️ Düzenle", key=f"duz_{pid}"):
            st.session_state[f"edit_{pid}"] = True
            st.rerun()
    if durum == "onaylandi":
        with c4.popover("📤 Paylaşıldı"):
            st.caption("Gönderiyi Instagram'da kendin paylaştıktan sonra işaretle.")
            link = st.text_input("Gönderi linki (isteğe bağlı)", key=f"link_{pid}")
            if st.button("Paylaşıldı olarak işaretle", key=f"pay_{pid}"):
                try:
                    review.paylasildi_isaretle(repo, pid, link)
                except ValueError as e:
                    st.error(str(e))
                else:
                    bildir(f"#{pid} paylaşıldı olarak işaretlendi.")
                    st.rerun()


# --- Slaytlar (slayt basıcı) ----------------------------------------------------

TASARIM_ALANLARI = ("arka_renk", "yazi_renk", "vurgu_renk", "yazi_tipi", "boyut", "hizalama", "dikey",
                    "kose_yazi", "numara")


def _anahtar(pid: int, alan: str) -> str:
    return f"tas_{pid}_{alan}"


def _tasarimi_yukle(pid: int, t: slayt.Tasarim) -> None:
    for alan in TASARIM_ALANLARI:
        st.session_state[_anahtar(pid, alan)] = getattr(t, alan)
    st.session_state[_anahtar(pid, "gorseller")] = dict(t.gorseller)


def _kayitli_tasarimi_sec(pid: int, tasarimlar: dict[str, str]) -> None:
    ad = st.session_state.get(_anahtar(pid, "sec"))
    if ad in tasarimlar:
        _tasarimi_yukle(pid, slayt.Tasarim.from_json(tasarimlar[ad]))


def _indirildi(pid: int, tasarim_json: str) -> None:
    # Geri çağrı, veritabanı kapalıyken çalışır; kayıt bir sonraki çalıştırmada slayt_bolumu'nda yapılır.
    st.session_state.setdefault("indirilen_slaytlar", []).append((pid, tasarim_json))


@st.cache_data(max_entries=32, show_spinner=False)
def _bas(payload_json: str, tasarim_json: str, sablon_klasoru: str) -> list[tuple[int, bytes, str | None]]:
    sonuc = slayt.uret(json.loads(payload_json), slayt.Tasarim.from_json(tasarim_json), Path(sablon_klasoru))
    return [(s.no, s.png, s.uyari) for s in sonuc]


def slayt_bolumu(repo: Repo, row, data: dict, haber) -> None:
    pid = row["id"]
    if not data.get("slaytlar"):
        st.caption("Slayt basıcı yalnız carousel için çalışır.")
        return
    for kayit in [k for k in st.session_state.get("indirilen_slaytlar", []) if k[0] == pid]:
        repo.add_post_design(pid, kayit[1])
        st.session_state["indirilen_slaytlar"].remove(kayit)
    sablon_klasoru = config.DATA_DIR / "sablon"
    if _anahtar(pid, "arka_renk") not in st.session_state:      # her seferinde son kullanılan tasarımla açılır
        try:
            ilk = slayt.Tasarim.from_json(repo.last_used_design())
        except (ValueError, TypeError, json.JSONDecodeError):
            ilk = slayt.Tasarim()
        _tasarimi_yukle(pid, ilk)

    st.markdown("**Tasarım** · her değişiklikte önizleme yenilenir; beğendiğini adlandırıp kaydet.")
    tasarimlar = {r["name"]: r["design_json"] for r in repo.list_designs()}
    if tasarimlar:
        st.selectbox("Kayıtlı tasarım", ["—", *tasarimlar], key=_anahtar(pid, "sec"),
                     on_change=_kayitli_tasarimi_sec, args=(pid, tasarimlar))
    c = st.columns(3)
    c[0].color_picker("Arka plan", key=_anahtar(pid, "arka_renk"))
    c[1].color_picker("Metin", key=_anahtar(pid, "yazi_renk"))
    c[2].color_picker("Başlık / vurgu", key=_anahtar(pid, "vurgu_renk"))
    c = st.columns(4)
    fontlar = slayt.mevcut_fontlar() or list(slayt.FONTLAR)
    if st.session_state[_anahtar(pid, "yazi_tipi")] not in fontlar:
        st.session_state[_anahtar(pid, "yazi_tipi")] = fontlar[0]
    c[0].selectbox("Yazı tipi", fontlar, key=_anahtar(pid, "yazi_tipi"))
    c[1].radio("Yazı boyutu", list(slayt.BOYUTLAR), key=_anahtar(pid, "boyut"), horizontal=True)
    c[2].radio("Hizalama", list(slayt.HIZALAMALAR), key=_anahtar(pid, "hizalama"), horizontal=True)
    c[3].radio("Dikey yerleşim", list(slayt.DIKEYLER), key=_anahtar(pid, "dikey"), horizontal=True)
    c = st.columns([3, 1])
    c[0].text_input("Köşe yazısı (sayfa adı)", key=_anahtar(pid, "kose_yazi"), max_chars=40)
    c[1].checkbox("Slayt numarası", key=_anahtar(pid, "numara"))

    st.caption("Arka plan görseli (isteğe bağlı, yazısız PNG/JPEG; Canva'dan 1080×1350). İç slayt görseli, "
               "görseli olmayan kapak ve son slayta da uygulanır.")
    gorseller = st.session_state[_anahtar(pid, "gorseller")]
    c = st.columns(3)
    for kol, rol, etiket in zip(c, slayt.ROLLER, ("Kapak", "İç slaytlar", "Son slayt")):
        dosya = kol.file_uploader(etiket, type=["png", "jpg", "jpeg"], key=_anahtar(pid, f"yukle_{rol}"))
        if dosya is not None and st.session_state.get(_anahtar(pid, f"yuklendi_{rol}")) != dosya.file_id:
            st.session_state[_anahtar(pid, f"yuklendi_{rol}")] = dosya.file_id
            try:
                gorseller[rol] = slayt.sablon_kaydet(dosya.getvalue(), sablon_klasoru)
            except ValueError as e:
                kol.error(str(e))
        if gorseller.get(rol) and kol.button("Görseli kaldır", key=_anahtar(pid, f"kaldir_{rol}")):
            gorseller.pop(rol, None)      # dosya silinmez; yalnız bu tasarımdan çıkar
            st.rerun()

    try:
        tasarim = slayt.Tasarim(**{a: st.session_state[_anahtar(pid, a)] for a in TASARIM_ALANLARI},
                                gorseller=dict(gorseller)).dogrula()
    except ValueError as e:
        st.error(f"Tasarım geçersiz: {e}")
        return
    basilan = _bas(row["payload_json"], tasarim.json(), str(sablon_klasoru))
    for _, _, uyari in basilan:
        if uyari:
            st.warning(uyari)
    for i in range(0, len(basilan), 4):
        kolonlar = st.columns(4)
        for kol, (no, png, _) in zip(kolonlar, basilan[i:i + 4]):
            kol.image(png, caption=f"{no}/{len(basilan)}", width="stretch")

    c = st.columns([2, 2, 1])
    c[0].download_button("📦 Slaytları indir (ZIP)", data=slayt.zip_uret([slayt.Slayt(n, p) for n, p, _ in basilan]),
                         file_name=f"gonderi-{pid}-slaytlar.zip", mime="application/zip", key=_anahtar(pid, "zip"),
                         type="primary", on_click=_indirildi, args=(pid, tasarim.json()))
    ad = c[1].text_input("Tasarım adı", key=_anahtar(pid, "ad"), max_chars=40, placeholder="ör. koyu-mavi",
                         label_visibility="collapsed")
    if c[2].button("💾 Tasarımı kaydet", key=_anahtar(pid, "kaydet")):
        if not ad.strip():
            st.error("Tasarıma bir ad ver.")
        else:
            repo.save_design(ad.strip(), tasarim.json())
            bildir(f"Tasarım kaydedildi: {ad.strip()}")
            st.rerun()
    indirme = len(repo.designs_for_post(pid))
    if indirme:
        st.caption(f"Bu gönderinin slaytları {indirme} kez indirildi; kullanılan tasarım kayıtlı.")

    st.markdown("**Açıklama** (kopyala, Instagram'a yapıştır)")
    kaynak = f"{haber['source']} — {haber['title'][:80]}" if haber else None
    st.code(slayt.aciklama_metni(data, kaynak), language=None, wrap_lines=True)


def kart(repo: Repo, row) -> None:
    data = json.loads(row["payload_json"])
    with st.container(border=True):
        if "ham" in data:  # şemaya hiç uymamış makine çıktısı
            st.markdown(f"**#{row['id']}** · şemaya uymayan çıktı")
            st.caption(md(row["reject_reason"]))
            return
        haber = repo.news_for_post(row["id"])
        st.markdown(f"#### {md(data['kanca'])}")
        kaynak = f" · kaynak: [{md(haber['source'])}]({haber['url']})" if haber else " · kaynaksız (v0)"
        st.caption(f"#{row['id']} · {row['pillar']} · {row['format']} · {row['created_at'][:16]}{kaynak}")
        sol, sag = st.columns([3, 2], gap="large")
        with sol:
            icerik(data)
        with sag:
            yan_bilgi(repo, row, data)
        aksiyonlar(repo, row)
        if st.session_state.get(f"edit_{row['id']}"):
            duzenleme_formu(repo, row, data)
        if row["status"] in ("onaylandi", "paylasildi"):
            with st.expander("🖼 Slaytlar"):
                slayt_bolumu(repo, row, data, haber)


def taslaklar(repo: Repo, settings) -> None:
    st.title("Taslaklar")
    secim = st.radio("Durum", list(DURUMLAR), horizontal=True, key="durum", label_visibility="collapsed")
    rows = [r for r in repo.list_posts(limit=100, status=DURUMLAR[secim])]
    ayrilan = repo.count_set_aside()
    if ayrilan and DURUMLAR[secim] == "taslak":
        st.caption(f"{ayrilan} eski deneme taslağı **Eski denemeler** ekranında; burada gösterilmiyor.")
    if not rows:
        st.info("Bu durumda taslak yok.")
    for row in rows:
        kart(repo, row)


# --- Eski denemeler -------------------------------------------------------------

def eski_denemeler(repo: Repo, settings) -> None:
    st.title("Eski denemeler")
    st.caption("Gerçek kullanımdan önceki deneme taslakları. Silinmedi: kayıtları, bekçi denemeleri ve maliyetleri "
               "yerinde. İncelenecek listesinde ve metriklerde yoklar; burada onay/ret yapılmaz. "
               "İstersen bir taslağı İncelenecek'e geri alabilirsin.")
    rows = repo.list_set_aside()
    if not rows:
        st.info("Ayrılan taslak yok. Ayırmak için: `python -m app.ayir --once TARİH` (önce önizleme gösterir).")
        return
    st.markdown(f"**{len(rows)} taslak**")
    for row in rows:
        data = json.loads(row["payload_json"])
        baslik = "şemaya uymayan çıktı" if "ham" in data else data.get("kanca", "")
        with st.expander(f"#{row['id']} · {baslik}"):
            st.caption(md(f"{row['format'] or '?'} · üretildi {row['created_at'][:16]} · ayrıldı "
                          f"{row['set_aside_at'][:16]} · {row['set_aside_reason'] or ''}"))
            if "ham" not in data:
                sol, sag = st.columns([3, 2], gap="large")
                with sol:
                    icerik(data)
                with sag:
                    yan_bilgi(repo, row, data)
            if st.button("↩ İncelenecek'e geri al", key=f"geri_{row['id']}"):
                repo.restore_set_aside([row["id"]])
                bildir(f"#{row['id']} İncelenecek listesine geri alındı.")
                st.rerun()


# --- Arşiv ------------------------------------------------------------------------

SUTUNLAR = ["hepsi", "ai-araclari", "teknoloji", "motivasyon"]
ARSIV_AYRINTI_SINIRI = 30


def sayi(x: int | None) -> str:
    return "—" if x is None else f"{x:,}".replace(",", ".")


def istatistik_formu(repo: Repo, pid: int) -> None:
    gecmis = repo.stats_for_post(pid)
    if gecmis:
        st.dataframe([{"ölçüm günü": s["measured_on"], "beğeni": s["likes"], "kaydetme": s["saves"],
                       "erişim": s["reach"], "not": s["note"]} for s in gecmis], hide_index=True, width="stretch")
    with st.form(key=f"stat_form_{pid}", clear_on_submit=True):
        st.markdown("**İstatistik ekle** — Instagram'da gönderinin istatistiklerine bakıp gir. "
                    "Boş bıraktığın sayı kaydedilmez.")
        c = st.columns(4)
        gun = c[0].date_input("Ölçüm günü", value=date.today(), max_value=date.today(), format="DD.MM.YYYY",
                              key=f"stat_gun_{pid}")
        begeni = c[1].number_input("Beğeni", min_value=0, step=1, value=None, key=f"stat_begeni_{pid}")
        kaydetme = c[2].number_input("Kaydetme", min_value=0, step=1, value=None, key=f"stat_kaydetme_{pid}")
        erisim = c[3].number_input("Erişim", min_value=0, step=1, value=None, key=f"stat_erisim_{pid}")
        not_ = st.text_input("Not (isteğe bağlı)", key=f"stat_not_{pid}")
        gonder = st.form_submit_button("Kaydet", key=f"stat_kaydet_{pid}")
    if gonder:
        try:
            arsiv_mod.istatistik_ekle(repo, pid, olcum_gunu=gun, begeni=begeni, kaydetme=kaydetme, erisim=erisim,
                                      not_=not_)
        except arsiv_mod.IstatistikHatasi as e:
            st.error(f"Kaydedilmedi: {e}")
        else:
            bildir(f"#{pid} için istatistik kaydedildi.")
            st.rerun()


def arsiv_ayrinti(repo: Repo, s: arsiv_mod.ArsivSatiri) -> None:
    durum = f"paylaşıldı {s.paylasim}" if s.durum == "paylasildi" else f"onaylandı {s.onay or ''}, paylaşılmadı"
    olcum = (f" · beğeni {sayi(s.begeni)} · kaydetme {sayi(s.kaydetme)} · erişim {sayi(s.erisim)}"
             if s.olcum_gunu else "")
    with st.expander(f"#{s.id} · {durum} · {md(s.kanca[:70])}{olcum}"):
        row = repo.get_post(s.id)
        data = json.loads(row["payload_json"])
        bilgi = [f"{s.sutun} · {s.format}"]
        if s.link:
            bilgi.append(f"[Instagram'da aç]({s.link})")
        if s.kaynak_url:
            bilgi.append(f"kaynak: [{md(s.kaynak)}]({s.kaynak_url})")
        st.caption(" · ".join(bilgi))
        sol, sag = st.columns([3, 2], gap="large")
        with sol:
            icerik(data)
        with sag:
            yan_bilgi(repo, row, data)
        if s.durum == "paylasildi":
            istatistik_formu(repo, s.id)
        else:
            st.caption("İstatistik girmek için önce Taslaklar → Onaylanan'da “Paylaşıldı” olarak işaretle.")


def yedek_bolumu(settings) -> None:
    st.subheader("Yedek")
    hedef, ayri = yedek.hedef_klasor(settings)
    son = yedek.son_yedek(settings.db_path, hedef)
    if son is None:
        st.warning("Henüz hiç yedek yok. Veritabanı yalnız bu bilgisayarda; bir yedek al.")
    elif (gecen := (datetime.now() - son).days) >= settings.backup_warn_days:
        st.warning(f"Son yedek {gecen} gün önce ({son:%d.%m.%Y %H:%M}). Yeni bir yedek al.")
    else:
        st.caption(f"Son yedek: {son:%d.%m.%Y %H:%M}")
    st.caption(f"Yedek klasörü: `{hedef}`" + ("" if ayri else
               " — ⚠ veritabanıyla aynı disk; bilgisayar bozulursa korumaz. "
               "`.env` dosyasında `YEDEK_KLASORU`'nu OneDrive ya da Google Drive klasörüne ayarla."))
    if st.button("Şimdi yedekle", key="yedekle"):
        try:
            yol = yedek.yedekle(settings.db_path, hedef)
        except (yedek.YedekHatasi, OSError, sqlite3.Error) as e:
            st.error(f"Yedek alınamadı: {e}")
        else:
            bildir(f"Yedek alındı: {yol.name}")
            st.rerun()


def arsiv(repo: Repo, settings) -> None:
    st.title("Arşiv")
    st.caption("Onayladığın ve paylaştığın gönderiler. İstatistikleri Instagram'da görüp buraya sen girersin.")
    o = arsiv_mod.ozet(arsiv_mod.satirlar(repo))
    m = review.metrikler(repo, settings)
    c = st.columns(4)
    c[0].metric("Paylaşılan", o.paylasilan)
    c[1].metric("Bu ay paylaşılan", o.bu_ay_paylasilan)
    c[2].metric("Ort. kaydetme", "—" if o.ort_kaydetme is None else f"{o.ort_kaydetme:.1f}",
                help=f"İstatistik girilen {o.istatistikli} gönderide, her birinin en son ölçümüne göre")
    c[3].metric("Onay başına maliyet", "—" if m.onay_basina_usd is None else f"{m.onay_basina_usd:.3f} $",
                help="Tüm zamanların gerçek harcaması / tüm onaylar")

    f = st.columns([3, 2, 2])
    arama = f[0].text_input("Ara", key="arsiv_ara", placeholder="kanca, açıklama, hashtag…")
    durum = f[1].selectbox("Durum", list(arsiv_mod.DURUMLAR), key="arsiv_durum")
    sutun = f[2].selectbox("Sütun", SUTUNLAR, key="arsiv_sutun")
    rows = arsiv_mod.satirlar(repo, durum, arama, None if sutun == "hepsi" else sutun)

    if not rows:
        st.info("Bu filtreyle gönderi yok." if (arama or durum != "Hepsi" or sutun != "hepsi") else
                "Henüz onaylanan ya da paylaşılan gönderi yok. Taslaklar ekranında onayladıkların burada birikir.")
    else:
        st.dataframe(
            [{"#": s.id, "durum": arsiv_mod.DURUM_ADI[s.durum], "paylaşım": s.paylasim or "", "kanca": s.kanca,
              "sütun": s.sutun, "format": s.format, "instagram": s.link or "", "beğeni": s.begeni,
              "kaydetme": s.kaydetme, "erişim": s.erisim, "gün": s.kacinci_gun} for s in rows],
            hide_index=True, width="stretch", key="arsiv_tablo",
            column_config={"instagram": st.column_config.LinkColumn("instagram", display_text="aç"),
                           "gün": st.column_config.NumberColumn(
                               "gün", help="İstatistik paylaşımdan kaç gün sonra ölçüldü")})
        st.download_button("CSV indir (Excel)", data=arsiv_mod.csv_metni(rows), file_name=f"arsiv-{date.today()}.csv",
                           mime="text/csv", key="arsiv_csv", on_click="ignore")
        st.subheader("Ayrıntı ve istatistik girişi")
        st.caption("Bir gönderiye tıkla: paylaşılan metin, kaynak, bekçi kararı ve istatistik formu açılır.")
        for s in rows[:ARSIV_AYRINTI_SINIRI]:
            arsiv_ayrinti(repo, s)
        if len(rows) > ARSIV_AYRINTI_SINIRI:
            st.caption(f"İlk {ARSIV_AYRINTI_SINIRI} gönderi gösteriliyor; aramayla ya da filtreyle daralt.")

    st.divider()
    yedek_bolumu(settings)


# --- Haberler ---------------------------------------------------------------------

def haberler(repo: Repo, settings) -> None:
    st.title("Haberler")
    durum = st.selectbox("Durum", HABER_DURUMLARI, key="haber_durum")
    rows = repo.list_news(limit=300, status=None if durum == "hepsi" else durum)
    st.caption(f"{len(rows)} haber (en yeniler)")
    st.dataframe(
        [{"#": r["id"], "durum": r["status"], "puan": r["score"], "kaynak": r["source"], "başlık": r["title"],
          "neden": r["drop_reason"], "taslak": r["post_id"], "adres": r["url"]} for r in rows],
        hide_index=True, width="stretch",
        column_config={"adres": st.column_config.LinkColumn("adres", display_text="aç"),
                       "puan": st.column_config.NumberColumn(format="%.2f")},
    )


# --- Maliyet ve koşular -------------------------------------------------------

def yuzde(x: float | None) -> str:
    return "—" if x is None else f"%{x * 100:.0f}"


def maliyet(repo: Repo, settings) -> None:
    st.title("Maliyet ve koşular")
    son = repo.last_schedule_run()
    if son is None:
        st.caption("Zamanlayıcı henüz çalışmadı. Kurulum: `scripts\\zamanlayici.ps1 -Kur` (pazartesi, çarşamba, cuma 08:00).")
    else:
        (st.warning if zamanla.sorunlu(son) else st.info)(f"Son zamanlanmış koşu: {zamanla.ozet_satiri(son)}")
    m = review.metrikler(repo, settings)
    c = st.columns(4)
    c[0].metric(f"Bugün · tavan {m.gunluk_tavan:g} $", f"{m.bugun_usd:.3f} $")
    c[1].metric(f"Bu ay · tavan {m.aylik_tavan:g} $", f"{m.ay_usd:.2f} $")
    c[2].metric("Onay oranı", yuzde(m.onay_orani), help="İnsanın karar verdiği taslaklarda onay / (onay + ret)")
    c[3].metric("Ort. düzenleme", yuzde(m.ort_duzenleme), help="Onaylanan taslakta makinenin ilk hâline göre değişen metin")
    c = st.columns(4)
    c[0].metric("Onaylanan", m.onaylanan)
    c[1].metric("Reddedilen", m.reddedilen)
    c[2].metric("Paylaşılan", m.paylasilan)
    c[3].metric("Onay başına maliyet", "—" if m.onay_basina_usd is None else f"{m.onay_basina_usd:.3f} $",
                help="Tüm zamanların gerçek harcaması / tüm onaylar")

    sol, sag = st.columns(2, gap="large")
    with sol:
        st.subheader("Bu ay aşama maliyeti")
        st.dataframe([{"aşama": r["agent"], "koşu": r["kosu"], "çağrı": r["cagri"], "maliyet $": r["maliyet"]}
                      for r in m.asama_maliyeti], hide_index=True, width="stretch",
                     column_config={"maliyet $": st.column_config.NumberColumn(format="%.4f")})
    with sag:
        st.subheader("Ret nedenleri")
        if m.ret_nedenleri:
            st.dataframe([{"neden": n, "adet": k} for n, k in m.ret_nedenleri], hide_index=True, width="stretch")
        else:
            st.caption("Henüz ret yok.")
        st.subheader("Bekçi (pipeline, ilk tur)")
        toplam = sum(m.bekci_ilk_tur.values())
        if toplam:
            st.caption(", ".join(f"{k}: {v}" for k, v in m.bekci_ilk_tur.items()) + f" · toplam {toplam} · "
                       f"ilk turda red oranı %{m.bekci_ilk_tur.get('red', 0) / toplam * 100:.0f}")
        else:
            st.caption("Pipeline içinde henüz denetim yok (sonradan yapılan `app.audit` denetimleri burada sayılmaz).")

    st.subheader("Son koşular")
    st.dataframe([{"#": r["id"], "aşama": r["agent"], "mod": r["mode"], "durum": r["status"],
                   "başlangıç": r["started_at"][:16], "çağrı": r["llm_calls"],
                   "maliyet $": r["cost_usd"] if r["mode"] == "gercek" else r["est_cost_usd"], "not": r["error"]}
                  for r in repo.list_runs(25)], hide_index=True, width="stretch",
                 column_config={"maliyet $": st.column_config.NumberColumn(format="%.4f")})


# --- Giriş ----------------------------------------------------------------------

def main() -> None:
    st.set_page_config(page_title="Content Hub", page_icon="📝", layout="wide")
    st.sidebar.title("📝 Content Hub")
    mod = st.sidebar.radio("Veritabanı", ["Gerçek", "Kuru (deneme)"], key="db")
    sayfa = st.sidebar.radio("Ekran", ["Taslaklar", "Arşiv", "Haberler", "Maliyet ve koşular", "Eski denemeler"],
                             key="sayfa")
    st.sidebar.divider()
    st.sidebar.caption("Paylaşım düğmesi yok: gönderiyi Instagram'da sen paylaşırsın, sonra burada işaretlersin. "
                       "Hub model çağırmaz.")

    if "bildirim" in st.session_state:
        st.toast(st.session_state.pop("bildirim"))

    kuru = mod.startswith("Kuru")
    settings = load_settings(dry=kuru)
    if not settings.db_path.exists():
        st.info(f"Veritabanı yok ({settings.db_path.name}). Önce pipeline'ı çalıştır: "
                f"`python -m app.pipeline{' --kuru' if kuru else ''}`")
        return
    repo = Repo(settings.db_path)
    try:
        {"Taslaklar": taslaklar, "Arşiv": arsiv, "Haberler": haberler,
         "Maliyet ve koşular": maliyet, "Eski denemeler": eski_denemeler}[sayfa](repo, settings)
    finally:
        repo.close()


main()
