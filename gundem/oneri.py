"""Haftalık köşe yazısı önerileri: malzeme listesi, denetim ve yayımlama. Yazım kuralları: docs/oneri_yonergesi.md

python -m gundem.oneri malzeme              öneri yazarken kullanılabilecek kayıtlar (kimlikleriyle)
python -m gundem.oneri yayimla taslak.json  taslağı denetler; kusursuzsa data/kose_yazisi_onerileri.json dosyasına yazar

Taslakta kaynaklar yalnız kimlikle anılır; başlık, kurum, tarih, bağlantı ve gösterge değeri kayıttan doldurulur.
Metinlerde geçen her sayı, kartın andığı kayıtlarda bulunmak zorundadır."""
import hashlib
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import gosterge, takvim, yayin
from .config import KATEGORILER
from .db import connect
from .topics import kategoriler_of, tr_lower
from .veri import load_events, load_items

DOSYA = Path(__file__).resolve().parent.parent / "data" / "kose_yazisi_onerileri.json"
ADET, EN_AZ_KONU, EN_COK_HABER = 5, 3, 2
# alan -> en çok karakter
ALANLAR = {"baslik": 110, "tez": 420, "zaman": 120, "kanca": 320, "acilis": 320, "karsi_gorus": 420, "dikkat": 320}
SAYI = re.compile(r"\d+(?:[.,]\d+)*")
YASAK = re.compile(r"—|https?://|<[a-z/]", re.I)


def bugun() -> date:
    return datetime.now(ZoneInfo("Europe/Istanbul")).date()


def _kimlik(on: str, metin: str) -> str:
    return on + hashlib.sha256(metin.encode()).hexdigest()[:8]


def _kelimeler(s: str) -> set:
    return set(re.findall(r"\w{4,}", tr_lower(s)))


def _haberler(gun: date, n: int = 60) -> list:
    """Konuya giren son 14 günün haberleri; aynı olayı çok kaynak yazmışsa öne geçer."""
    df = load_items(14)
    if df.empty:
        return []
    df = df[(df["category"] != "resmi") & (df["day"] <= gun) & df["topics"].fillna("").apply(lambda t: bool(kategoriler_of(t)))]
    kume = []
    for r in df.sort_values("published", ascending=False).head(2500).itertuples():
        k = _kelimeler(r.title)
        if len(k) < 3:
            continue
        for c in kume:
            if len(k & c["k"]) / len(k | c["k"]) >= 0.45:
                c["kaynak"].add(r.source)
                break
        else:
            kume.append({"k": k, "r": r, "kaynak": {r.source}})
    kume.sort(key=lambda c: -len(c["kaynak"]))  # kararlı sıralama: eşitlikte yeni olan önde kalır
    return [c["r"] for c in kume[:n]]


def malzeme(gun: date | None = None) -> dict:
    """{kimlik: kayıt}. Kayıt türleri: yayin, haber, tarih, gosterge."""
    gun = gun or bugun()
    out = {}
    df = yayin.yukle(30, gun)
    on = set(yayin.onemli(df)["link"]) if len(df) else set()
    adet = 0
    for r in df.itertuples():
        ks = kategoriler_of(r.konular, 6)
        if r.link in on or (ks and r.kurum != "Deloitte" and adet < 90):
            adet += r.link not in on
            out[_kimlik("Y", r.link)] = {"tur": "yayin", "metin": r.baslik, "kaynak": r.kurum, "tarih": r.day.isoformat(),
                                         "link": r.link, "ozet": r.ozet, "konu": ks, "onemli": r.link in on}
    for r in _haberler(gun):
        out[_kimlik("H", r.link)] = {"tur": "haber", "metin": r.title, "kaynak": r.source, "tarih": r.day.isoformat(),
                                     "link": r.link, "ozet": (r.summary or "")[:300], "konu": kategoriler_of(r.topics, 6)}
    ol = takvim.olaylari_topla(load_events(), gun, gun + timedelta(days=21))
    for d in sorted(ol):
        for _, tur, metin, _ in ol[d]:
            out[_kimlik("T", f"{d}{metin}")] = {"tur": "tarih", "metin": metin, "kaynak": tur, "tarih": d.isoformat()}
    for g in gosterge.son_degerler():
        metin = f"{g['ad']}: {g['deger']} ({g['donem']}" + (f"; önceki {g['onceki']}, {g['onceki_donem']}" if g["onceki"] else "")
        out[_kimlik("G", g["ad"])] = {"tur": "gosterge", "metin": f"{metin}; kaynak: {g['kaynak']})", "kaynak": g["kaynak"]}
    return out


def _sayilar(s: str) -> set:
    return set(SAYI.findall(s))


def denetle(taslak, kayit: dict, eski: list[dict], gun: date, guncelleme: datetime | None) -> list[str]:
    """Hata listesi; boşsa taslak yayımlanabilir."""
    if not isinstance(taslak, list) or not all(isinstance(o, dict) for o in taslak):
        return ["Taslak, kartlardan oluşan bir JSON listesi olmalı"]
    h = []
    if guncelleme is None or datetime.now(timezone.utc) - guncelleme > timedelta(hours=48):
        h.append("Veritabanı 48 saatten eski: öneriler güncel gündeme dayanmaz")
    if len(taslak) != ADET:
        h.append(f"{ADET} kart olmalı, {len(taslak)} var")
    if len({str(o.get("kategori")) for o in taslak}) < EN_AZ_KONU:
        h.append(f"En az {EN_AZ_KONU} farklı konu olmalı")
    onceki = [str(o.get("baslik", "")) for o in eski]
    for i, o in enumerate(taslak, 1):
        def hata(m):
            h.append(f"Kart {i}: {m}")
        if o.get("kategori") not in KATEGORILER:
            hata(f"kategori geçersiz: {o.get('kategori')}")
        for alan, sinir in ALANLAR.items():
            v = o.get(alan)
            if not isinstance(v, str) or not v.strip():
                hata(f"{alan} boş")
            elif len(v) > sinir:
                hata(f"{alan} {len(v)} karakter, en çok {sinir}")
        ids, bakilacak = o.get("kaynaklar"), o.get("bakilacak_veri", [])
        if not (isinstance(ids, list) and all(isinstance(x, str) for x in ids)
                and isinstance(bakilacak, list) and all(isinstance(x, str) for x in bakilacak)):
            hata("kaynaklar ve bakilacak_veri metin listesi olmalı")
            continue
        for x in ids:
            if x not in kayit:
                hata(f"kaynak kayıtta yok: {x}")
        rs = [kayit[x] for x in dict.fromkeys(ids) if x in kayit]
        turler = [r["tur"] for r in rs]
        if "yayin" not in turler:
            hata("en az bir yayın kaynağı olmalı")
        if len(rs) < 2:
            hata("en az iki kaynak olmalı")
        if turler.count("haber") > EN_COK_HABER:
            hata(f"en çok {EN_COK_HABER} haber olabilir")
        metin = " ".join([str(o.get(a, "")) for a in ALANLAR] + bakilacak)
        if YASAK.search(metin):
            hata("metinde bağlantı, HTML ya da uzun çizgi var")
        izinli = {str(gun.year - 1), str(gun.year), str(gun.year + 1)}
        for r in rs:
            izinli |= _sayilar(f"{r['metin']} {r.get('ozet', '')}")
            if r.get("tarih"):
                izinli |= {str(int(r["tarih"][8:])), r["tarih"][:4]}
        if fazla := sorted(_sayilar(metin) - izinli):
            hata("kaynaklarda olmayan sayı: " + ", ".join(fazla))
        k = _kelimeler(str(o.get("baslik", "")))
        for b in onceki + [str(x.get("baslik", "")) for x in taslak[:i - 1]]:
            if k and len(k & _kelimeler(b)) / len(k | _kelimeler(b)) >= 0.5:
                hata(f"başlık öncekine çok benziyor: {b}")
    return h


def karta_cevir(o: dict, kayit: dict) -> dict:
    """Taslak kartı panelin JSON şemasına çevirir; kaynak bilgisi kayıttan gelir."""
    rs = [kayit[x] for x in dict.fromkeys(o["kaynaklar"])]
    k = {"kategori": o["kategori"], **{a: o[a].strip() for a in ALANLAR}}
    k["gundem"] = [{a: r[a] for a in ("tur", "metin", "kaynak", "tarih", "link") if a in r} for r in rs if r["tur"] in ("haber", "tarih")]
    k["rakam"] = [r["metin"] for r in rs if r["tur"] == "gosterge"]
    k["atif"] = [{"baslik": r["metin"], "kurum": r["kaynak"], "yil": r["tarih"][:4], "link": r["link"]} for r in rs if r["tur"] == "yayin"]
    k["atif_gerekli"] = o.get("bakilacak_veri", [])
    return k


def _guncelleme() -> datetime | None:
    with connect() as con:
        v = con.execute("SELECT MAX(fetched) FROM items").fetchone()[0]
    return datetime.fromisoformat(v) if v else None


def yayimla(yol: str) -> int:
    gun, kayit = bugun(), malzeme()
    eski = json.loads(DOSYA.read_text(encoding="utf-8"))["oneriler"] if DOSYA.exists() else []
    try:
        taslak = json.loads(Path(yol).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"Taslak okunamadı: {e}")
        return 1
    if hatalar := denetle(taslak, kayit, eski, gun, _guncelleme()):
        print("YAYIMLANMADI, eski öneriler duruyor:\n- " + "\n- ".join(hatalar))
        return 1
    DOSYA.write_text(json.dumps({"hazirlanma": gun.isoformat(), "oneriler": [karta_cevir(o, kayit) for o in taslak]},
                                ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(taslak)} öneri yazıldı: {DOSYA.name}")
    return 0


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if argv == ["malzeme"]:
        kayit = malzeme()
        print(f"Bugün: {bugun()} · veri: {_guncelleme()}")
        for ad, tur in (("GÖSTERGELER", "gosterge"), ("TARİHLER (21 gün)", "tarih"), ("YAYINLAR (* önemli)", "yayin"), ("HABERLER", "haber")):
            print(f"\n## {ad}")
            for k, r in kayit.items():
                if r["tur"] == tur:
                    ek = " | ".join(x for x in (r["kaynak"], r.get("tarih", ""), ", ".join(r.get("konu", [])), r.get("ozet", "")) if x)
                    print(f"{k}{' *' if r.get('onemli') else ''} {r['metin']} | {ek}")
        print("\n## ÖNCEKİ ÖNERİLER (tekrarlanmaz)")
        for o in json.loads(DOSYA.read_text(encoding="utf-8"))["oneriler"]:
            print("-", o["baslik"])
        return 0
    if len(argv) == 2 and argv[0] == "yayimla":
        return yayimla(argv[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
