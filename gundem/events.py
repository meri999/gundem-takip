"""Takvim kaynağı: TÜİK yayın takvimi (`events` tablosu)."""
from datetime import date, timedelta

import requests

from . import config
from .topics import tag as _tag


def tag(text: str) -> list[str]:
    return [t for t in _tag(text) if t not in config.GENEL_KONULAR]


UA = {"User-Agent": "gundem-takip/1.0"}


def _get(url: str) -> requests.Response:
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    r.encoding = "utf-8"
    return r


def collect_tuik_takvim(con) -> int:
    """TÜİK'in Ulusal Veri Yayımlama Takvimi sayfasının kendi kullandığı herkese açık JSON'u."""
    n = 0
    today = date.today()
    for yil in sorted({today.year, (today + timedelta(days=100)).year}):
        try:
            d = _get(f"https://www.tuik.gov.tr/Kurumsal/GetYillikHaberBulteniListesi?yil={yil}").json()
        except Exception as e:
            print(f"[!] TÜİK takvim {yil}: {e}")
            continue
        for lst, durum in (("yayindaOlmayanlarList", "bekleniyor"), ("yayindaOlanlarList", "yayımlandı")):
            for x in d.get(lst, []):
                if x.get("sorumluKisaAd") not in config.TAKVIM_KURUMLARI:
                    continue
                dt = (x.get("gTarih") or "")[:10]
                if not dt or dt < (today - timedelta(days=90)).isoformat():
                    continue
                ad = (x.get("adi") or "").strip()
                det = " · ".join(p for p in (x.get("donemi"), durum) if p)
                n += con.execute("INSERT OR REPLACE INTO events VALUES(?,?,?,?,?,?,?)",
                                 (dt, "tuik", x["sorumluKisaAd"], ad, det, x.get("link") or "",
                                  ",".join(tag(ad)))).rowcount
    print(f"TÜİK takvim: {n} yeni")
    return n
