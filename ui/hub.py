"""Content Hub — taslakları incele, onayla, reddet, düzenle.

Paylaşım düğmesi YOK: gönderiyi Instagram'da insan paylaşır, sonra burada işaretler.
Hub model çağırmaz (0 $). Yalnız localhost'ta açılır (.streamlit/config.toml).

Çalıştırma (proje kökünden):  streamlit run ui/hub.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from app import review  # noqa: E402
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
            if i.get("kaynak", "").startswith(("https://", "http://")):
                alt.append(f"[kaynak]({i['kaynak']})")
            if alt:
                st.caption(" · ".join(alt))
    for e in data.get("eksik_bilgiler", []):
        st.markdown(f"⚠ *eksik:* {md(e)}")
    audits = repo.audits_for_post(row["id"])
    if audits:
        turlar = " → ".join(f"{'sonradan' if a['round'] == 0 else 'tur ' + str(a['round'])}: {a['verdict']}"
                            for a in audits)
        aile = " · ⚠ denetçi aynı aileden" if any(a["same_family"] for a in audits) else ""
        st.caption(f"🛡 Bekçi: {turlar}{aile}")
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


def taslaklar(repo: Repo, settings) -> None:
    st.title("Taslaklar")
    secim = st.radio("Durum", list(DURUMLAR), horizontal=True, key="durum", label_visibility="collapsed")
    rows = [r for r in repo.list_posts(limit=100, status=DURUMLAR[secim])]
    if not rows:
        st.info("Bu durumda taslak yok.")
    for row in rows:
        kart(repo, row)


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
    sayfa = st.sidebar.radio("Ekran", ["Taslaklar", "Haberler", "Maliyet ve koşular"], key="sayfa")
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
        {"Taslaklar": taslaklar, "Haberler": haberler, "Maliyet ve koşular": maliyet}[sayfa](repo, settings)
    finally:
        repo.close()


main()
