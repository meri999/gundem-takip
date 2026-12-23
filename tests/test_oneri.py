import unittest
from datetime import date, datetime, timedelta, timezone

from gundem import oneri

G = date(2026, 12, 28)
K = {"Y1": {"tur": "yayin", "metin": "İşgücü İstatistikleri (Kasım 2026)", "kaynak": "TÜİK", "tarih": "2026-12-30", "link": "https://x/y", "ozet": "oran %8,3"},
     "G1": {"tur": "gosterge", "metin": "Yıllık enflasyon: %30,08 (Kasım 2026)", "kaynak": "TÜİK"},
     "T1": {"tur": "tarih", "metin": "TCMB faiz kararı", "kaynak": "Türkiye", "tarih": "2027-01-21"},
     **{f"H{i}": {"tur": "haber", "metin": f"Haber {i}", "kaynak": "AA", "tarih": "2026-12-27", "link": f"https://x/{i}"} for i in range(3)}}
BASLIK = ["Ücretler enflasyona yetişiyor mu", "Limanlar neden yavaşladı", "Faiz inerken krediler", "Yapay zekâ kimin işini alıyor", "Kiralar niçin durmuyor"]
KONU = ["Makro ve para", "Emek ve gelir", "Sanayi ve lojistik", "Emek ve gelir", "Makro ve para"]


def kartlar():
    return [{"kategori": k, **{a: "Metin" for a in oneri.ALANLAR}, "baslik": b, "kaynaklar": ["Y1", "G1"], "bakilacak_veri": []}
            for b, k in zip(BASLIK, KONU)]


class Denetim(unittest.TestCase):
    def d(self, t, eski=(), saat=1):
        return oneri.denetle(t, K, list(eski), G, datetime.now(timezone.utc) - timedelta(hours=saat))

    def test_kusursuz(self):
        t = kartlar()
        t[0]["tez"] = "Enflasyon %30,08 iken 21 Ocak 2027 kararı bekleniyor."
        t[0]["kaynaklar"].append("T1")
        self.assertEqual(self.d(t), [])
        k = oneri.karta_cevir(t[0], K)
        self.assertEqual((k["atif"][0]["kurum"], k["rakam"][0], k["gundem"][0]["tarih"]), ("TÜİK", K["G1"]["metin"], "2027-01-21"))

    def bozuk(self, beklenen, **alan):
        t = kartlar()
        t[1].update(alan)
        self.assertTrue(any(beklenen in x for x in self.d(t)), self.d(t))

    def test_bozuklar(self):
        self.bozuk("kaynaklarda olmayan sayı: 45,2", tez="İşsizlik %45,2 oldu")
        self.bozuk("kaynak kayıtta yok", kaynaklar=["Y1", "Yuydurma"])
        self.bozuk("en çok 2 haber", kaynaklar=["Y1", "H0", "H1", "H2"])
        self.bozuk("yayın kaynağı", kaynaklar=["G1", "H1"])
        self.bozuk("karsi_gorus boş", karsi_gorus=" ")
        self.bozuk("kategori geçersiz", kategori="Magazin")
        self.bozuk("bağlantı, HTML", kanca="bkz. https://kotu.example")
        self.bozuk("metin listesi", kaynaklar="Y1")
        self.bozuk("çok benziyor", baslik=BASLIK[0])

    def test_genel(self):
        self.assertTrue(any("5 kart" in x for x in self.d(kartlar()[:4])))
        self.assertTrue(any("48 saatten" in x for x in self.d(kartlar(), saat=60)))
        self.assertTrue(any("benziyor" in x for x in self.d(kartlar(), eski=[{"baslik": BASLIK[2]}])))
        self.assertEqual(len(self.d({"a": 1})), 1)


if __name__ == "__main__":
    unittest.main()
