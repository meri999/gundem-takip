"""Temel göstergeler: resmî sayfalardan okunur, `gosterge` tablosuna dönem dönem yazılır (API anahtarı gerekmez).

Ayrıştırıcılar bulamadığında boş döner ve eldeki son değer dönemiyle birlikte kalır; değer uydurulmaz.
Sayfa biçimi değişirse kırılacak yerler: TCMB enflasyon ve repo tabloları, iki TCMB bülteninin (PDF) ilk cümlesi."""
import csv
import html
import io
import re
from datetime import date, datetime, timedelta, timezone
from xml.etree import ElementTree as ET

import requests

from .db import connect

UA = {"User-Agent": "Mozilla/5.0 (gundem-takip)"}
TCMB = "https://www.tcmb.gov.tr"
MENU = TCMB + "/wps/wcm/connect/TR/TCMB+TR/Main+Menu/"
ENFLASYON = MENU + "Istatistikler/Enflasyon+Verileri/Tuketici+Fiyatlari"
REPO = MENU + "Temel+Faaliyetler/Para+Politikasi/Merkez+Bankasi+Faiz+Oranlari/1+Hafta+Repo"
ODEMELER = MENU + "Istatistikler/Odemeler+Dengesi+ve+Ilgili+Istatistikler/"
CARI, REZERV = ODEMELER + "Odemeler+Dengesi+Istatistikleri", ODEMELER + "Uluslararasi+Rezervler+ve+Doviz+Likiditesi"
KUR = TCMB + "/kurlar/"
OECD = ("https://sdmx.oecd.org/public/rest/data/OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,1.0/"
        "TUR..PT_LF_SUB._Z.Y._T.Y_GE15..M?lastNObservations=13&format=csvfile")
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

# ad -> (ekrandaki ad, birim, ondalık, kaynak, bağlantı); sıra ekrandaki sıradır
TANIM = {
    "faiz": ("Politika faizi", "%", 2, "TCMB", REPO),
    "enflasyon": ("Yıllık enflasyon (TÜFE)", "%", 2, "TÜİK, TCMB sayfasından", ENFLASYON),
    "issizlik": ("İşsizlik oranı, mevsim etkisinden arındırılmış", "%", 1, "TÜİK, OECD üzerinden",
                 "https://data-explorer.oecd.org"),
    "usd": ("ABD doları, döviz satış", "TL", 4, "TCMB", KUR + "today.xml"),
    "eur": ("Avro, döviz satış", "TL", 4, "TCMB", KUR + "today.xml"),
    "cari": ("Aylık cari denge", "milyon $", 0, "TCMB", CARI),
    "rezerv": ("Resmî rezerv varlıkları, brüt", "milyar $", 1, "TCMB", REZERV),
}


def _sayi(s: str) -> float:
    """'144,3' -> 144.3 ; '1.043' -> 1043"""
    return float(s.replace(".", "").replace(",", "."))


def _hucreler(sayfa: str) -> list[list[str]]:
    return [[html.unescape(re.sub(r"<[^>]+>", "", h)).strip() for h in re.findall(r"<td[^>]*>(.*?)</td>", s, re.S)]
            for s in re.findall(r"<tr[^>]*>(.*?)</tr>", sayfa, re.S)]


def oku_enflasyon(sayfa: str) -> list[tuple[str, float]]:
    out = []
    for h in _hucreler(sayfa):
        if len(h) >= 2 and (m := re.fullmatch(r"(\d\d)-(\d{4})", h[0])) and re.fullmatch(r"\d+\.\d+", h[1]):
            out.append((f"{m[2]}-{m[1]}", float(h[1])))
    return sorted(out)


def oku_faiz(sayfa: str) -> list[tuple[str, float]]:
    out = []
    for h in _hucreler(sayfa):
        if len(h) >= 3 and (m := re.fullmatch(r"(\d\d)\.(\d\d)\.(\d{4})", h[0])) and re.fullmatch(r"\d+[.,]\d+", h[2]):
            out.append((f"{m[3]}-{m[2]}-{m[1]}", float(h[2].replace(",", "."))))
    return sorted(out)


def oku_kur(xml: bytes) -> dict:
    kok = ET.fromstring(xml)
    g, a, y = kok.attrib["Tarih"].split(".")
    return {k.lower(): (f"{y}-{a}-{g}", float(kok.find(f"Currency[@Kod='{k}']/ForexSelling").text)) for k in ("USD", "EUR")}


def oku_issizlik(metin: str) -> list[tuple[str, float]]:
    return sorted((r["TIME_PERIOD"], float(r["OBS_VALUE"])) for r in csv.DictReader(io.StringIO(metin)) if r.get("OBS_VALUE"))


def oku_cari(metin: str) -> list[tuple[str, float]]:
    """PDF metninde sözcük içi boşluk olabildiği için boşluksuz aranır."""
    t = re.sub(r"\s", "", metin)
    m = re.search(r"Ödemeler ?Dengesiİstatistikleri,(\w+?)(20\d\d)", t)
    d = re.search(r"cariişlemlerhesabı([\d.]+)milyonABDdoları(fazla|açık)", t)
    if not (m and d and m[1] in AYLAR):
        return []
    return [(f"{m[2]}-{AYLAR.index(m[1]) + 1:02d}", _sayi(d[1]) * (1 if d[2] == "fazla" else -1))]


def oku_rezerv(metin: str) -> list[tuple[str, float]]:
    t = re.sub(r"\s", "", metin)
    m = re.search(r"Gelişmeleri,(\d{1,2})([^\W\d]+)(20\d\d)", t)
    d = re.search(r"Resmirezervvarlıkları,[^.]*?([\d.]+(?:,\d+)?)milyarABDdoları", t)
    if not (m and d and m[2] in AYLAR):
        return []
    return [(f"{m[3]}-{AYLAR.index(m[2]) + 1:02d}-{int(m[1]):02d}", _sayi(d[1]))]


def _al(url: str) -> requests.Response:
    r = requests.get(url, headers=UA, timeout=40)
    r.raise_for_status()
    return r


def _bulten(sayfa_url: str, desen: str) -> str:
    """Sayfadaki, adresi `desen`e uyan ilk PDF'in metni."""
    from pypdf import PdfReader
    link = next(html.unescape(u) for u in re.findall(r'href="([^"]+\.pdf[^"]*)"', _al(sayfa_url).text) if re.search(desen, u))
    return " ".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(_al(TCMB + link).content)).pages[:3])


def _kurlar() -> dict:
    """Bugünün kuru ve ondan önceki iş gününün kuru."""
    son = oku_kur(_al(KUR + "today.xml").content)
    out = {k: [v] for k, v in son.items()}
    g = date.fromisoformat(son["usd"][0])
    for _ in range(12):  # uzun bayram tatilleri
        g -= timedelta(days=1)
        r = requests.get(f"{KUR}{g:%Y%m}/{g:%d%m%Y}.xml", headers=UA, timeout=40)
        if r.ok:
            for k, v in oku_kur(r.content).items():
                out[k].append(v)
            break
    return out


def collect_gosterge(con) -> int:
    isler = {
        "enflasyon": lambda: {"enflasyon": oku_enflasyon(_al(ENFLASYON).text)},
        "faiz": lambda: {"faiz": oku_faiz(_al(REPO).text)},
        "kur": _kurlar,
        "issizlik": lambda: {"issizlik": oku_issizlik(_al(OECD).text)},
        "cari": lambda: {"cari": oku_cari(_bulten(CARI, r"Dengesi_"))},
        "rezerv": lambda: {"rezerv": oku_rezerv(_bulten(REZERV, r"URDL"))},
    }
    now = datetime.now(timezone.utc).isoformat()
    n = 0
    for ad, fn in isler.items():
        try:
            for k, satirlar in fn().items():
                if not satirlar:
                    print(f"[!] Gösterge {k}: sayfa okunamadı, eski değer korunuyor")
                for donem, deger in satirlar:
                    n += con.execute("INSERT OR REPLACE INTO gosterge(ad,donem,deger,alindi) VALUES(?,?,?,?)",
                                     (k, donem, deger, now)).rowcount
        except Exception as e:
            print(f"[!] Gösterge {ad}: {e}")
    print(f"Göstergeler: {n} kayıt")
    return n


def donem_metni(d: str) -> str:
    p = d.split("-")
    return f"{p[2]}.{p[1]}.{p[0]}" if len(p) == 3 else f"{AYLAR[int(p[1]) - 1]} {p[0]}"


def bicim(ad: str, v: float) -> str:
    _, birim, ond, _, _ = TANIM[ad]
    s = f"{abs(v):,.{ond}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    if ad == "cari":
        return f"{s} {birim} " + ("açık" if v < 0 else "fazla")
    return ("-" if v < 0 else "") + (f"%{s}" if birim == "%" else f"{s} {birim}")


def son_degerler() -> list[dict]:
    """Her göstergenin son ve önceki değeri. Hiç kaydı olmayan gösterge listede yer almaz."""
    out = []
    with connect() as con:
        for ad, (etiket, _, _, kaynak, link) in TANIM.items():
            r = con.execute("SELECT donem,deger FROM gosterge WHERE ad=? ORDER BY donem DESC LIMIT 2", (ad,)).fetchall()
            if r:
                out.append({"ad": etiket, "deger": bicim(ad, r[0][1]),
                            "donem": ("Yürürlük: " if ad == "faiz" else "") + donem_metni(r[0][0]), "kaynak": kaynak,
                            "link": link, "onceki": bicim(ad, r[1][1]) if len(r) > 1 else None,
                            "onceki_donem": donem_metni(r[1][0]) if len(r) > 1 else None})
    return out
