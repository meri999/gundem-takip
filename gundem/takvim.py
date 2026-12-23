"""Ekonomi takvimi: TCMB, Fed ve ECB karar günleri (PLANLI) ile TÜİK yayınları (`events` tablosu)."""
import calendar
import html
from collections import defaultdict
from datetime import date, timedelta

from .topics import tag, tr_lower

AYLAR = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
         "Kasım", "Aralık"]
GUNLER = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]

# (başlangıç, bitiş, ad, kapsam, kaynak)  kapsam: TR | DUNYA
# Kaynak sütunu, tarihin nereden doğrulandığını gösterir. Doğrulanmamış tarih eklemeyin.
# Fed ve ECB'de toplantının ikinci günü (karar günü) yazılır. 2028 tarihleri Aralık 2027'de eklenmeli.
PLANLI = [
    ("2026-12-07", "2026-12-20", "Genel Kurul: 2027 Merkezi Yönetim Bütçesi görüşmeleri", "TR",
     "TBMM Danışma Kurulu önerisi (17.11.2026'da kabul)"),
    ("2027-01-18", "2027-01-22", "Dünya Ekonomik Forumu Yıllık Toplantısı, Davos", "DUNYA", "Davos/WEF"),
    ("2026-12-10", "2026-12-10", "TCMB faiz kararı", "TR", "TCMB basın duyurusu 2026-53"),
    ("2027-01-21", "2027-01-21", "TCMB faiz kararı", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-03-18", "2027-03-18", "TCMB faiz kararı", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-04-22", "2027-04-22", "TCMB faiz kararı", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-06-10", "2027-06-10", "TCMB faiz kararı", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-07-22", "2027-07-22", "TCMB faiz kararı", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-09-16", "2027-09-16", "TCMB faiz kararı", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-10-21", "2027-10-21", "TCMB faiz kararı", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-12-16", "2027-12-16", "TCMB faiz kararı", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-02-11", "2027-02-11", "TCMB Enflasyon Raporu", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-05-13", "2027-05-13", "TCMB Enflasyon Raporu", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-08-12", "2027-08-12", "TCMB Enflasyon Raporu", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-11-18", "2027-11-18", "TCMB Enflasyon Raporu", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-06-04", "2027-06-04", "TCMB Finansal İstikrar Raporu", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2027-12-10", "2027-12-10", "TCMB Finansal İstikrar Raporu", "TR", "TCMB, 2027 Para Politikası metni"),
    ("2026-12-09", "2026-12-09", "Fed faiz kararı", "DUNYA", "Fed 2026 takvimi"),
    ("2027-01-27", "2027-01-27", "Fed faiz kararı", "DUNYA", "Fed 2027 takvimi"),
    ("2027-03-17", "2027-03-17", "Fed faiz kararı", "DUNYA", "Fed 2027 takvimi"),
    ("2027-04-28", "2027-04-28", "Fed faiz kararı", "DUNYA", "Fed 2027 takvimi"),
    ("2027-06-09", "2027-06-09", "Fed faiz kararı", "DUNYA", "Fed 2027 takvimi"),
    ("2027-07-28", "2027-07-28", "Fed faiz kararı", "DUNYA", "Fed 2027 takvimi"),
    ("2027-09-15", "2027-09-15", "Fed faiz kararı", "DUNYA", "Fed 2027 takvimi"),
    ("2027-10-27", "2027-10-27", "Fed faiz kararı", "DUNYA", "Fed 2027 takvimi"),
    ("2027-11-17", "2027-11-17", "Fed faiz kararı", "DUNYA", "Fed 2027 takvimi"),
    ("2026-12-17", "2026-12-17", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
    ("2027-02-04", "2027-02-04", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
    ("2027-03-18", "2027-03-18", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
    ("2027-04-29", "2027-04-29", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
    ("2027-06-10", "2027-06-10", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
    ("2027-07-22", "2027-07-22", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
    ("2027-09-09", "2027-09-09", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
    ("2027-10-28", "2027-10-28", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
    ("2027-12-16", "2027-12-16", "ECB faiz kararı", "DUNYA", "ECB takvimi"),
]

# Konu etiketi taşısa da taşımasa da gösterilen TÜİK bültenleri
TUIK_ONEMLI = ("tüketici fiyat", "işgücü", "gayrisafi yurt içi", "dış ticaret", "yoksulluk", "gelir dağılımı",
               "sanayi üretim", "üretici fiyat", "güven endeks", "ücretli çalışan", "perakende", "konut")


def _k(s) -> list:
    return [x for x in (s or "").split(",") if x]


def olaylari_topla(events, bas: date, bit: date, konular=None) -> dict:
    """{gün: [(sınıf, etiket, metin, konu_listesi), ...]} sözlüğü. `konular` verilirse yalnız o konularla ilgili olaylar."""
    out = defaultdict(list)

    for b, s, ad, kapsam, _kaynak in PLANLI:  # çok günlü olay yalnız ilk gününde, tarih aralığıyla yazılır
        d, son = date.fromisoformat(b), date.fromisoformat(s)
        if bas <= d <= bit:
            metin = ad if d == son else f"{ad} ({d:%d.%m} – {son:%d.%m.%Y})"
            out[d].append(("PLAN", "Türkiye" if kapsam == "TR" else "Dünya", metin, tag(ad)))

    if events is not None and len(events):
        for r in events.itertuples():
            if not (bas <= r.date <= bit):
                continue
            if r.kind == "tuik" and r.source == "TÜİK":
                t = tr_lower(r.title)
                if any(k in t for k in TUIK_ONEMLI):
                    out[r.date].append(("YAYIN", "TÜİK", f"{r.title} ({r.detail.split(' · ')[0]})", _k(r.topics)))
    if konular:
        kset = set(konular)
        out = {d: [x for x in v if kset & set(x[3])] for d, v in out.items()}
    return out


def ay_html(yil: int, ay: int, olaylar: dict, bugun: date) -> str:
    cal = calendar.Calendar(firstweekday=0)
    satirlar = []
    for hafta in cal.monthdatescalendar(yil, ay):
        hucre = []
        for d in hafta:
            if d.month != ay:
                hucre.append('<td class="bos"></td>')
                continue
            sinif = []
            if d == bugun:
                sinif.append("bugun")
            elif d < bugun:
                sinif.append("gecmis")
            if d.weekday() >= 5:
                sinif.append("hs")
            ev = "".join(
                f'<div class="ev">&bull; {html.escape(t)}</div>'
                for c, e, t, _k_ in olaylar.get(d, []))
            hucre.append(f'<td class="{" ".join(sinif)}"><div class="gn">{d.day}</div>{ev}</td>')
        satirlar.append("<tr>" + "".join(hucre) + "</tr>")
    baslik = "".join(f"<th>{g}</th>" for g in GUNLER)
    return (f'<div class="ay-baslik">{AYLAR[ay]} {yil}</div>'
            f'<table class="takvim"><tr>{baslik}</tr>{"".join(satirlar)}</table>')


def uc_ay(bugun: date):
    """Bugünün ayı ve sonraki iki ay: [(yıl, ay), ...]"""
    y, m = bugun.year, bugun.month
    out = []
    for _ in range(3):
        out.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def aralik(bugun: date):
    (y0, m0), (y2, m2) = uc_ay(bugun)[0], uc_ay(bugun)[-1]
    return date(y0, m0, 1), date(y2, m2, calendar.monthrange(y2, m2)[1])
