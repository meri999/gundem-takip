"""Veri toplama: python -m gundem.collect"""
import hashlib
import re
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from . import config
from .db import connect
from .topics import tag

UA = {"User-Agent": "gundem-takip/1.0"}
TAG_RE = re.compile(r"<[^>]+>")


def _iso(entry) -> str:
    for k in ("published_parsed", "updated_parsed"):
        v = entry.get(k)
        if v:
            return datetime(*v[:6], tzinfo=timezone.utc).isoformat()
    return datetime.now(timezone.utc).isoformat()


def collect_rss(con) -> int:
    n = 0
    now = datetime.now(timezone.utc).isoformat()
    for name, cat, url in config.RSS_SOURCES:
        try:
            r = requests.get(url, headers=UA, timeout=20)
            feed = feedparser.parse(r.content)
        except Exception as e:
            print(f"[!] {name}: {e}")
            continue
        c = 0
        for e in feed.entries:
            title = (e.get("title") or "").strip()
            summ = TAG_RE.sub("", e.get("summary", ""))[:600]
            link = e.get("link")
            if not title or not link:
                continue
            topics = ",".join(tag(f"{title} {summ}"))
            cur = con.execute(
                "INSERT OR IGNORE INTO items(source,category,title,summary,link,published,fetched,topics)"
                " VALUES(?,?,?,?,?,?,?,?)",
                (name, cat, title, summ, link, _iso(e), now, topics),
            )
            c += cur.rowcount
        print(f"{name}: {c} yeni")
        n += c
    return n


def retag(con) -> int:
    """Konu sözlüğü değiştiyse yayınları ve son 14 günün haberlerini yeniden etiketler; değişmediyse iş yapmaz."""
    imza = hashlib.sha256(repr(config.TOPICS).encode()).hexdigest()
    con.execute("CREATE TABLE IF NOT EXISTS ayar(ad TEXT PRIMARY KEY, deger TEXT)")
    if con.execute("SELECT 1 FROM ayar WHERE ad='sozluk' AND deger=?", (imza,)).fetchone():
        return 0
    sinir = (datetime.now(timezone.utc) - timedelta(days=14)).isoformat()
    n = 0
    for tablo, baslik, ozet, konu, kosul, prm in (
            ("items", "title", "summary", "topics", "category='resmi' OR published >= ?", (sinir,)),
            ("thinktank", "baslik", "ozet", "konular", "1", ()), ("kurulus", "baslik", "ozet", "konular", "1", ())):
        for rid, b, o, eski in con.execute(f"SELECT rowid,{baslik},{ozet},{konu} FROM {tablo} WHERE {kosul}", prm).fetchall():
            yeni = ",".join(tag(f"{b} {o}"))
            if yeni != eski:
                con.execute(f"UPDATE {tablo} SET {konu}=? WHERE rowid=?", (yeni, rid))
                n += 1
    con.execute("INSERT OR REPLACE INTO ayar VALUES('sozluk',?)", (imza,))
    print(f"Yeniden etiketlenen: {n}")
    return n


def safe(label, fn, con):
    try:
        fn(con)
    except Exception as e:  # bir kaynak çökse de diğerleri çalışsın
        print(f"[!] {label}: {e}")


def main():
    from .events import collect_tuik_takvim
    from .thinktank import collect_teblig, collect_thinktank
    from .gosterge import collect_gosterge
    from .kurulus import collect_kurulus
    from .resmi import collect_hazine, collect_tcmb, collect_tuik_yayinlari
    with connect() as con:
        collect_rss(con)
        safe("Göstergeler", collect_gosterge, con)
        safe("TÜİK takvim", collect_tuik_takvim, con)
        safe("TCMB duyuruları", collect_tcmb, con)
        safe("Hazine duyuruları", collect_hazine, con)
        safe("TÜİK bültenleri", collect_tuik_yayinlari, con)
        safe("Araştırma", collect_thinktank, con)
        safe("TCMB tebliğleri", collect_teblig, con)
        safe("Kuruluş yayınları", collect_kurulus, con)
        retag(con)
        total = con.execute("SELECT COUNT(*) FROM items").fetchone()[0]
        print("Toplam haber kaydı:", total)


if __name__ == "__main__":
    main()
