import html
import json
from datetime import date, timedelta
from pathlib import Path

import streamlit as st

from gundem import gosterge, ozet, takvim, theme, yayin
from gundem.config import KATEGORILER
from gundem.topics import kategoriler_of, tr_lower
from gundem.veri import load_events

AD = "İktisat Gündem Takip"
st.set_page_config(page_title=AD, page_icon="📰", layout="wide")
st.markdown(theme.CSS, unsafe_allow_html=True)
st.title(AD)
st.markdown(f'<div class="guncel">Son güncelleme: {ozet.son_guncelleme()} · veriler her sabah yenilenir · '
            'Geliştirici: Meryem Türel, 2026</div>', unsafe_allow_html=True)

TODAY = date.today()
TUM_KONULAR = "Tüm konular"
YAYINLAR, VERI, YAZI, ARSIV = "Önemli yayınlar", "Veri ve takvim", "Yazı masası", "Arşiv"

get_yayin = st.cache_data(ttl=900)(yayin.yukle)
get_events = st.cache_data(ttl=900)(load_events)
get_gosterge = st.cache_data(ttl=900)(gosterge.son_degerler)

secim = st.pills("Sayfa", [YAYINLAR, VERI, YAZI, ARSIV], default=YAYINLAR, key="sayfa",
                 label_visibility="collapsed") or YAYINLAR


def konu_sec(anahtar: str) -> str | None:
    k = st.selectbox("Konu", [TUM_KONULAR] + list(KATEGORILER), key=anahtar)
    return None if k == TUM_KONULAR else k


def baglanti(url: str, metin: str) -> str:
    return f'<a href="{html.escape(url)}" target="_blank">{html.escape(metin)}</a>'


def etiketler(adlar) -> str:
    return "".join(f'<span class="konu">{html.escape(a)}</span>' for a in adlar)


def yayin_listesi(df, neden: bool = False):
    out = []
    for r in df.itertuples():
        oz = r.ozet[:260].rsplit(" ", 1)[0] + "…" if len(r.ozet) > 260 else r.ozet
        out.append(f'<div class="yayin"><span class="bas">{baglanti(r.link, r.baslik)}</span> '
                   f'<span class="hkaynak">· {html.escape(r.kurum)}, {ozet.tarih_metni(r.kurum, r.day)}</span>'
                   + (f'<div class="hkaynak">{html.escape(oz)}</div>' if oz else "")
                   + f"<div>{etiketler([r.neden] if neden else kategoriler_of(r.konular))}</div></div>")
    st.markdown("".join(out), unsafe_allow_html=True)


def yaklasanlar(gun: int, konular=None) -> list[tuple]:
    ol = takvim.olaylari_topla(get_events(), TODAY, TODAY + timedelta(days=gun), konular=konular)
    return [(d, tur, metin) for d in sorted(ol) for _, tur, metin, _ in ol[d]]


# ====================================================================== ÖNEMLİ YAYINLAR
if secim == YAYINLAR:
    konu = konu_sec("konu_yayin")
    df = yayin.konuya_gore(get_yayin(30, TODAY), konu)
    on = yayin.onemli(df)
    if on.empty:
        st.info("Son 30 günde bu konuda önemli yayın yok.")
        st.stop()
    st.caption(f"Son 30 gün · {len(on)} yayın")
    for tur in ("Türkiye", "Dünya", "Araştırma"):
        d = on[on["tur"] == tur]
        if len(d):
            st.subheader(tur)
            yayin_listesi(d, neden=True)
    st.write("")
    st.download_button("Word notu olarak indir",
                       data=ozet.docx_uret(on, get_gosterge(), yaklasanlar(14), TODAY, ozet.son_guncelleme()),
                       file_name=f"onemli_yayinlar_{TODAY:%Y%m%d}.docx",
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

# ====================================================================== VERİ VE TAKVİM
elif secim == VERI:
    st.subheader("Temel göstergeler")
    gs = get_gosterge()
    if not gs:
        st.info("Gösterge verisi şu an yok.")
    for i in range(0, len(gs), 4):
        for kol, g in zip(st.columns(4), gs[i:i + 4]):
            onceki = f'Önceki: {html.escape(g["onceki"])} ({g["onceki_donem"]})<br>' if g["onceki"] else ""
            kol.markdown(f'<div class="gosterge"><div class="ad">{html.escape(g["ad"])}</div>'
                         f'<div class="deger">{html.escape(g["deger"])}</div>'
                         f'<div class="hkaynak">{g["donem"]}<br>{onceki}'
                         f'Kaynak: {baglanti(g["link"], g["kaynak"])}</div></div>', unsafe_allow_html=True)

    st.subheader("Yaklaşan tarihler")
    konu = konu_sec("konu_takvim")
    konular = KATEGORILER[konu] if konu else None
    yak = yaklasanlar(45, konular)
    if yak:
        st.markdown("\n".join(f"- {d:%d.%m.%Y} · **{tur}** · {metin}" for d, tur, metin in yak))
    else:
        st.caption("Önümüzdeki 45 günde bu konuda kayıtlı tarih yok.")
    with st.expander("Üç aylık takvim"):
        bas, bit = takvim.aralik(TODAY)
        ol = takvim.olaylari_topla(get_events(), bas, bit, konular=konular)
        for y, m in takvim.uc_ay(TODAY):
            st.markdown(takvim.ay_html(y, m, ol, TODAY), unsafe_allow_html=True)

# ====================================================================== YAZI MASASI
elif secim == YAZI:
    try:
        veri = json.loads((Path(__file__).parent / "data" / "kose_yazisi_onerileri.json").read_text(encoding="utf-8"))
        hazir = date.fromisoformat(veri["hazirlanma"])
    except (OSError, ValueError, KeyError):
        st.info("Öneriler şu an yok.")
        st.stop()
    yas = (TODAY - hazir).days
    st.caption(f"Hazırlanma tarihi: {hazir:%d.%m.%Y}"
               + (f" · {yas} gün önce hazırlandı, yenilenmesi gerekir" if yas > 10 else ""))
    konu = konu_sec("konu_yazi")
    oneriler = [o for o in veri["oneriler"] if not konu or o["kategori"] == konu]
    if not oneriler:
        st.caption("Bu konuda öneri yok.")

    def satir(m):
        return f'<div class="hb">{m}</div>'

    def bolum(ad, satirlar):
        return f'<div class="alt">{ad}</div>' + "".join(satirlar) if satirlar else ""

    for o in oneriler:
        k = (f'<div class="firsat"><div class="fb">{html.escape(o["baslik"])}</div>{etiketler([o["kategori"]])}'
             f'<div class="tez">{html.escape(o["tez"])}</div>')
        for ad, alan in (("Neden şimdi", "kanca"), ("Açılış önerisi", "acilis"), ("Yayın zamanı", "zaman")):
            if o.get(alan):
                k += f'<div class="ozet">{ad}: {html.escape(o[alan])}</div>'
        bag, haber = [], 0
        for g in o.get("gundem", []):
            gun = f'{date.fromisoformat(g["tarih"]):%d.%m.%Y}'
            if g["tur"] == "haber":
                haber += 1
                if haber > 2:
                    continue
            if g["tur"] in ("haber", "yayin"):
                bag.append(satir(f'{baglanti(g["link"], g["metin"])} <span class="hkaynak">· {html.escape(g["kaynak"])}, {gun}</span>'))
            else:
                bag.append(satir(f'{gun} · {html.escape(g["metin"])}'))
        k += bolum("GÜNDEM BAĞI", bag)
        k += bolum("KULLANILABİLECEK RAKAM", [satir(html.escape(v)) for v in o.get("rakam", [])])
        for ad, alan in (("KARŞI GÖRÜŞ", "karsi_gorus"), ("DÜNYADAN ÖRNEK", "dunya"), ("TÜRKİYE’YE YANSIMA", "turkiye"),
                         ("DİKKAT", "dikkat")):
            k += bolum(ad, [satir(html.escape(o[alan]))] if o.get(alan) else [])
        if o["kategori"] == "Sanayi ve lojistik":
            k += bolum("ÇIKAR İLİŞKİSİ", [satir("Yazıda sektörle mesleki bağ varsa okura belirtin.")])
        kaynak = []
        for a in o.get("atif", []):
            ek = ", ".join(str(x) for x in (a.get("kurum"), a.get("tur"), a.get("yil"), a.get("not")) if x)
            kaynak.append(satir(f'{baglanti(a["link"], a["baslik"])} <span class="hkaynak">· {html.escape(ek)}</span>'))
        kaynak += [satir(f'<span class="hkaynak">Atıf gerekli: {html.escape(a)}</span>') for a in o.get("atif_gerekli", [])]
        st.markdown(k + bolum("KAYNAK", kaynak) + "</div>", unsafe_allow_html=True)

# ====================================================================== ARŞİV
else:
    df = get_yayin(100, TODAY)
    if df.empty:
        st.info("Yayın verisi şu an yok.")
        st.stop()
    c1, c2 = st.columns(2)
    with c1:
        konu = konu_sec("konu_arsiv")
    kurum = c2.selectbox("Kurum", ["Tüm kurumlar"] + sorted(df["kurum"].unique()), key="kurum")
    ara = c1.text_input("Başlık ve özette ara", key="ara")
    aralik = c2.date_input("Tarih aralığı", value=(df["day"].min(), TODAY), min_value=df["day"].min(), max_value=TODAY,
                           format="DD.MM.YYYY", key="aralik")
    df = yayin.konuya_gore(df, konu)
    if kurum != "Tüm kurumlar":
        df = df[df["kurum"] == kurum]
    if len(aralik) == 2:
        df = df[(df["day"] >= aralik[0]) & (df["day"] <= aralik[1])]
    for kelime in tr_lower(ara).split():
        df = df[(df["baslik"] + " " + df["ozet"]).apply(lambda s: kelime in tr_lower(s))]
    n = 50
    st.caption(f"{len(df)} yayın" + (f", en yeni {n} tanesi gösteriliyor" if len(df) > n else ""))
    yayin_listesi(df.head(n))
