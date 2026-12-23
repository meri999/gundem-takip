"""Son güncelleme zamanı ve indirilebilir Word notu (önemli yayınlar, göstergeler, yaklaşan tarihler)."""
import io
from datetime import date, datetime
from zoneinfo import ZoneInfo

from . import theme
from .db import connect


def son_guncelleme() -> str:
    """Son veri toplama zamanı (İstanbul saati), ör. '19.11.2026 11:53'."""
    try:
        with connect() as con:
            v = con.execute("SELECT MAX(fetched) FROM items").fetchone()[0]
        return datetime.fromisoformat(v).astimezone(ZoneInfo("Europe/Istanbul")).strftime("%d.%m.%Y %H:%M") if v else "bilinmiyor"
    except Exception:
        return "bilinmiyor"


def docx_uret(yayinlar, gostergeler: list[dict], yaklasan: list[tuple], bugun: date, guncelleme: str) -> bytes:
    """`yayinlar`: yayin.onemli çıktısı; `gostergeler`: gosterge.son_degerler; `yaklasan`: [(gün, tür, metin)]."""
    from docx import Document
    from docx.opc.constants import RELATIONSHIP_TYPE
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    renk = {k: RGBColor.from_string(getattr(theme, k)[1:]) for k in ("LACIVERT", "GRI", "METIN")}
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size, st.font.color.rgb = "Times New Roman", Pt(11), renk["METIN"]

    def yaz(p, metin, ad="Times New Roman", boy=11, kalin=False, r="METIN"):
        run = p.add_run(metin)
        run.font.name, run.font.size, run.font.bold, run.font.color.rgb = ad, Pt(boy), kalin, renk[r]
        return run

    def baslik(metin, boy=14):
        p = doc.add_paragraph()
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(12), Pt(4)
        p.paragraph_format.keep_with_next = True
        yaz(p, metin, "Montserrat", boy, True, "LACIVERT")

    def baglanti(p, metin, url):
        h = OxmlElement("w:hyperlink")
        h.set(qn("r:id"), doc.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
        run = yaz(p, metin, r="LACIVERT")
        run.font.underline = True
        h.append(run._r)
        p._p.append(h)

    baslik("Önemli Yayınlar", 20)
    yaz(doc.add_paragraph(), f"{bugun:%d.%m.%Y} · veriler {guncelleme} tarihinde güncellendi", boy=10, r="GRI")
    for tur in ("Türkiye", "Dünya", "Araştırma"):
        d = yayinlar[yayinlar["tur"] == tur]
        if len(d):
            baslik(tur)
        for y in d.itertuples():
            p = doc.add_paragraph(style="List Bullet")
            baglanti(p, y.baslik, y.link)
            yaz(p, f" ({y.kurum}, {tarih_metni(y.kurum, y.day)}; {y.neden})", r="GRI")
    if gostergeler:
        baslik("Temel göstergeler")
        for g in gostergeler:
            p = doc.add_paragraph(style="List Bullet")
            onceki = f"; önceki {g['onceki']}, {g['onceki_donem']}" if g["onceki"] else ""
            yaz(p, f"{g['ad']}: ")
            yaz(p, g["deger"], kalin=True)
            yaz(p, f" ({g['donem']}{onceki}; kaynak: {g['kaynak']})", r="GRI")
    if yaklasan:
        baslik("Önümüzdeki 14 gün")
        for gun, tur, metin in yaklasan:
            yaz(doc.add_paragraph(style="List Bullet"), f"{gun:%d.%m.%Y} · {tur}: {metin}")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def tarih_metni(kurum: str, gun: date) -> str:
    """TCMB tebliğlerinin yalnız ayı bilinir; ötekilerde gün yazılır."""
    from .gosterge import donem_metni
    from .thinktank import TEBLIG
    return donem_metni(f"{gun:%Y-%m}") if kurum == TEBLIG else f"{gun:%d.%m.%Y}"
