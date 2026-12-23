"""Önemli yayınlar ve arşiv: resmî kurum, kuruluş ve araştırma yayınlarını tek listede toplar.

Seçim sabit kurala dayanır (puan ya da tahmin yok); her yayının seçilme nedeni ekranda yazar:
  Türkiye    KURAL_TR'deki yayınlar; aynı serinin yalnız son sayısı
  Dünya      ANA_RAPOR'daki raporlar; aynı serinin yalnız son sayısı
  Araştırma  başlığı konu süzgecine giren çalışmalar; Türkiye'yi konu alanlar önce, kurum başına 1 (TCMB tebliği 2)"""
import re
from datetime import date, timedelta

import pandas as pd

from .config import KATEGORILER
from .db import connect
from .kurulus import ANA_RAPOR, GURULTU
from .thinktank import KURUMLAR, TEBLIG
from .topics import kategoriler_of, tag, tr_lower

SUTUNLAR = ["kurum", "baslik", "ozet", "link", "day", "konular", "tur"]
KOTA = {"Dünya": 4, "Araştırma": 4}  # kalan yer Türkiye'nindir
KURUM_BASINA = {TEBLIG: 2}  # ötekiler 1: tek kurum listeyi doldurmasın
ANA_KURULUSLAR = {"IMF", "Dünya Bankası", "ILO", "BIS"}

# (kurum, başlık deseni, neden, sıra): sırası küçük olan önce seçilir
KURAL_TR = [
    ("TCMB", r"^enflasyon raporu", "TCMB ana raporu", 1),
    ("TCMB", r"^finansal istikrar raporu", "TCMB ana raporu", 1),
    ("TCMB", r"^\d{4} (yılı )?para politikası", "Yıllık politika metni", 1),
    ("TCMB", r"^faiz oranlarına ilişkin", "Faiz kararı", 1),
    ("Hazine ve Maliye Bakanlığı", r"^orta vadeli program", "Hükümetin ekonomi programı", 1),
    ("TÜİK", r"^tüketici fiyat endeksi", "Enflasyon verisi", 2),
    ("TÜİK", r"^dönemsel gayrisafi", "Büyüme verisi", 2),
    ("TÜİK", r"^işgücü istatistikleri", "İşgücü verisi", 2),
    ("Hazine ve Maliye Bakanlığı", r"merkezi yönetim bütçe gerçekleşmeleri", "Bütçe verisi", 2),
    ("TÜİK", r"^gelir dağılımı", "Yıllık ana bülten", 3),
    ("TÜİK", r"^yoksulluk ve yaşam", "Yıllık ana bülten", 3),
    ("TÜİK", r"^il bazında gayrisafi", "Yıllık ana bülten", 3),
    ("TÜİK", r"^dış ticaret istatistikleri", "Dış ticaret verisi", 3),
    ("TCMB", r"^ödemeler dengesi istatistikleri", "Cari denge verisi", 3),
    ("TCMB", r"kurulu toplantı özeti", "Faiz kararının gerekçesi", 4),
    ("TÜİK", r"^sanayi üretim endeksi", "Sanayi verisi", 4),
    ("Hazine ve Maliye Bakanlığı", r"merkezi yönetim borç stoku", "Borç verisi", 4),
    ("Hazine ve Maliye Bakanlığı", r"iç borçlanma stratejisi", "Borçlanma programı", 5),
]
# Ana raporun kendisi olmayan sayfalar (bölüm, önsöz, etkinlik, veri tablosu)
ALT_SAYFA = re.compile(r"front matter|executive summary|foreword|datasheet|indicators|annual meetings|\bevent\b|"
                       r"chapter|charts|\bin: |^\d{4}-\d\d-\d\d|statistical appendix|macro poverty", re.I)
AYLAR_EN = {a: i for i, a in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                        "september", "october", "november", "december"], 1)}
TURKIYE = re.compile(r"türkiye|turkey|turkish", re.I)


def _norm(s: str) -> str:
    return re.sub(r"\W+", " ", tr_lower(s)).strip()


def eski_sayi(baslik: str, gun: date) -> bool:
    """'World Economic Outlook, October 2026' aralıkta yeniden dizine girmişse yeni yayın değildir."""
    m = re.search(r"\b(" + "|".join(AYLAR_EN) + r")\s+(20\d\d)\b", baslik or "", re.I)
    return bool(m) and (gun - date(int(m.group(2)), AYLAR_EN[m.group(1).lower()], 1)).days > 45


def yukle(gun: int = 30, bugun: date | None = None) -> pd.DataFrame:
    """Son `gun` günün bütün yayınları, yeniden eskiye. Gelecek tarihli kayıt ve tekrar alınmaz."""
    bugun = bugun or date.today()
    bas = (bugun - timedelta(days=gun + 1)).isoformat()
    with connect() as con:
        tr = pd.read_sql_query("SELECT source kurum, title baslik, summary ozet, link, published tarih, topics konular "
                               "FROM items WHERE category='resmi' AND published >= ?", con, params=(bas,))
        dn = pd.read_sql_query("SELECT kurum,baslik,ozet,link,tarih,konular FROM kurulus WHERE tarih >= ?", con, params=(bas,))
        ar = pd.read_sql_query("SELECT kurum,baslik,ozet,link,tarih,konular FROM thinktank WHERE tarih >= ?", con, params=(bas,))
    tr["baslik"] = tr["baslik"].str.replace(r"^TÜİK: ", "", regex=True)
    dn = dn[~dn["baslik"].apply(lambda b: bool(GURULTU.search(b) or ALT_SAYFA.search(b)) or len(b.split()) < 4)]
    ar = ar[ar["kurum"].isin(KURUMLAR)]
    parca = [d.assign(tur=t) for d, t in ((tr, "Türkiye"), (dn, "Dünya"), (ar, "Araştırma")) if len(d)]
    if not parca:
        return pd.DataFrame(columns=SUTUNLAR)
    df = pd.concat(parca, ignore_index=True)
    df["day"] = pd.to_datetime(df["tarih"], utc=True, errors="coerce", format="ISO8601").dt.tz_convert("Europe/Istanbul").dt.date
    df = df[df["day"].notna()]
    df = df[(df["day"] >= bugun - timedelta(days=gun)) & (df["day"] <= bugun)]
    df = df.assign(ozet=df["ozet"].fillna(""), konular=df["konular"].fillna(""), _n=df["baslik"].apply(_norm))
    # aynı yayın birkaç kez dizine girebilir: en eski tarih gerçeğe en yakın olandır
    df = df.sort_values("tarih").drop_duplicates(["kurum", "_n"])
    return df.sort_values("tarih", ascending=False)[SUTUNLAR].reset_index(drop=True)


def konuya_gore(df: pd.DataFrame, kategori: str | None) -> pd.DataFrame:
    if not kategori or df.empty:
        return df
    ks = set(KATEGORILER[kategori])
    return df[df["konular"].apply(lambda s: bool(ks & set(s.split(","))))]


def onemli(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Yayın listesinden önemli olanlar; `neden` sütunu eklenir. Sıra: Türkiye, Dünya, Araştırma; içinde yeniden eskiye."""
    if df.empty:
        return df.assign(neden=[])
    sec = {"Türkiye": [], "Dünya": [], "Araştırma": []}
    gorulen = set()
    aday_tr, aday_ar = [], []
    for r in df.sort_values("day", ascending=False).itertuples():
        if r.tur == "Türkiye":
            b = tr_lower(r.baslik)
            for i, (kurum, desen, neden, sira) in enumerate(KURAL_TR):
                if r.kurum == kurum and re.search(desen, b):
                    if ("TR", i) not in gorulen:
                        gorulen.add(("TR", i))
                        aday_tr.append((sira, len(aday_tr), r.Index, neden))
                    break
        elif r.kurum in ANA_KURULUSLAR and r.tur == "Dünya" and (m := re.search(ANA_RAPOR, r.baslik, re.I)):
            seri = (r.kurum, m.group(0).lower())
            # rapor adı başlığın başında olmalı ("October 2026 ..." öneki serbest); sonda geçiyorsa etkinlik ya da yorumdur
            if m.start() <= 15 and seri not in gorulen and not ALT_SAYFA.search(r.baslik) and not eski_sayi(r.baslik, r.day):
                gorulen.add(seri)
                sec["Dünya"].append((r.Index, "Ana rapor"))
        elif r.tur == "Araştırma" or r.kurum == "ILO":
            ks = kategoriler_of(",".join(tag(r.baslik)), 6)  # özet eşleşmesi çok gevşek
            tr = bool(TURKIYE.search(f"{r.baslik} {r.ozet}"))
            if ks:
                neden = "Türkiye üzerine çalışma" if tr else "Konu: " + ", ".join(ks[:2])
                aday_ar.append((not (tr or r.kurum == TEBLIG), len(aday_ar), r.Index, r.kurum, neden))
    sec["Dünya"] = sec["Dünya"][:KOTA["Dünya"]]
    sayi = {}
    for _, _, ix, kurum, neden in sorted(aday_ar):
        if len(sec["Araştırma"]) < KOTA["Araştırma"] and sayi.get(kurum, 0) < KURUM_BASINA.get(kurum, 1):
            sayi[kurum] = sayi.get(kurum, 0) + 1
            sec["Araştırma"].append((ix, neden))
    yer = n - len(sec["Dünya"]) - len(sec["Araştırma"])
    sec["Türkiye"] = [(ix, neden) for _, _, ix, neden in sorted(aday_tr)[:yer]]
    parca = []
    for lst in sec.values():
        if lst:
            d = df.loc[[ix for ix, _ in lst]].assign(neden=[x for _, x in lst])
            parca.append(d.sort_values("day", ascending=False))
    return pd.concat(parca) if parca else df.head(0).assign(neden=[])
