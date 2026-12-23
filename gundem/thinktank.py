"""Araştırma yayınları: iktisat odaklı kurumların beslemeleri ve TCMB çalışma tebliğleri (`thinktank` tablosu).

Yalnızca erişilebilen beslemeler listededir. OECD ve UNCTAD beslemeleri botlara kapalı (403); Bruegel beslemesi yayın
değil etkinlik oturumu veriyor. NBER beslemesinde tarih yok: kaydın tarihi, listede ilk görüldüğü gündür."""
import html
import re
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from .topics import tag

UA = {"User-Agent": "Mozilla/5.0 (gundem-takip)"}
TAG_RE = re.compile(r"<[^>]+>")
TARIHSIZ = {"NBER"}

THINKTANKLER = [
    ("NBER", "https://www.nber.org/rss/new.xml"),
    ("CEPR (VoxEU)", "https://cepr.org/rss/vox-content"),
    ("BIS", "https://www.bis.org/doclist/wppubls.rss"),
    ("ECB", "https://www.ecb.europa.eu/rss/wppub.html"),
    ("PIIE", "https://www.piie.com/rss/update.xml"),
    ("Resolution Foundation", "https://www.resolutionfoundation.org/feed/"),
    ("Washington Center for Equitable Growth", "https://equitablegrowth.org/feed/"),
]
TEBLIG = "TCMB çalışma tebliği"
TEBLIG_ADRES = ("https://www.tcmb.gov.tr/wps/wcm/connect/TR/TCMB+TR/Main+Menu/Yayinlar/Arastirma+Yayinlari/"
                "Calisma+Tebligleri/")
KURUMLAR = [k for k, _ in THINKTANKLER] + [TEBLIG]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def oku_tebligler(sayfa: str) -> list[dict]:
    """TCMB yıl sayfası -> [{baslik, yazar, tarih, link}]. Sayfa yalnız ayı verir; tarih ayın ilk günüdür."""
    out = []
    for m in re.finditer(r'<a class="collection-title" href="([^"]+)"[^>]*title="([^"]+)".*?'
                         r'<p[^>]*>\((.*?);\s*Çalışma Tebliği No:\s*[\d/]+;\s*(\w+) (\d{4})\)', sayfa, re.S):
        link, baslik, yazar, ay, yil = m.groups()
        if ay in AYLAR:
            out.append({"baslik": html.unescape(baslik).strip(), "yazar": html.unescape(TAG_RE.sub("", yazar)).strip(),
                        "tarih": datetime(int(yil), AYLAR.index(ay) + 1, 1, 9, tzinfo=timezone.utc).isoformat(),
                        "link": "https://www.tcmb.gov.tr" + html.unescape(link)})
    return out


def collect_teblig(con) -> int:
    simdi = datetime.now(timezone.utc)
    n = 0
    for yil in {simdi.year, (simdi - timedelta(days=60)).year}:
        r = requests.get(f"{TEBLIG_ADRES}{yil}", headers=UA, timeout=30)
        if r.status_code == 404:
            continue  # yılın ilk tebliği henüz çıkmamış
        r.raise_for_status()
        r.encoding = "utf-8"
        for t in oku_tebligler(r.text):
            if t["tarih"] < (simdi - timedelta(days=90)).isoformat() or con.execute(
                    "SELECT 1 FROM thinktank WHERE link=?", (t["link"],)).fetchone():
                continue
            ozet = t["yazar"]
            try:  # Türkçe özet tebliğin kendi sayfasındadır
                s = requests.get(t["link"], headers=UA, timeout=30)
                s.encoding = "utf-8"
                m = re.search(r"Özet:\s*(.*?)\s*Anahtar Kelimeler", re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", s.text))))
                ozet = m[1][:400] if m else ozet
            except requests.RequestException:
                pass
            n += con.execute("INSERT OR IGNORE INTO thinktank(kurum,baslik,ozet,link,tarih,konular,alindi) VALUES(?,?,?,?,?,?,?)",
                             (TEBLIG, t["baslik"], ozet, t["link"], t["tarih"],
                              ",".join(tag(f"{t['baslik']} {ozet}")), simdi.isoformat())).rowcount
    print(f"{TEBLIG}: {n} yeni")
    return n


def collect_thinktank(con) -> int:
    now = datetime.now(timezone.utc).isoformat()
    n = 0
    for kurum, url in THINKTANKLER:
        try:
            r = requests.get(url, headers=UA, timeout=25)
            r.raise_for_status()
            feed = feedparser.parse(r.content)
        except Exception as e:
            print(f"[!] {kurum}: {e}")
            continue
        c = 0
        for e in feed.entries:
            t = e.get("published_parsed") or e.get("updated_parsed")
            title = re.sub(r"\s+", " ", html.unescape(e.get("title") or "")).split(" -- by ")[0].strip()
            link = (e.get("link") or "").split("#")[0]
            if not (title and link and (t or kurum in TARIHSIZ)) or "/events/" in link:
                continue  # tarihsiz kayıt ve etkinlik duyurusu "güncel yayın" sayılmaz
            ozet = re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", e.get("summary", "")))).strip()[:400]
            tarih = datetime(*t[:6], tzinfo=timezone.utc).isoformat() if t else now
            if tarih > now:
                continue
            c += con.execute(
                "INSERT OR IGNORE INTO thinktank(kurum,baslik,ozet,link,tarih,konular,alindi) VALUES(?,?,?,?,?,?,?)",
                (kurum, title, ozet, link, tarih, ",".join(tag(f"{title} {ozet}")), now)).rowcount
        n += c
        print(f"{kurum}: {c} yeni")
    # 90 günden eski kayıtları temizle
    con.execute("DELETE FROM thinktank WHERE tarih < ?", ((datetime.now(timezone.utc) - timedelta(days=90)).isoformat(),))
    return n
