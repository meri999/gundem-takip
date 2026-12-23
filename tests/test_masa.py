"""python -m unittest tests.test_masa  (ağ gerekmez)"""
import io
import unittest
from datetime import date

import pandas as pd

from gundem import gosterge, ozet, takvim, yayin
from gundem.config import KATEGORILER, TOPICS
from gundem.thinktank import oku_tebligler
from gundem.topics import kategoriler_of, tag

B = date(2026, 12, 23)


def df(*satirlar):
    return pd.DataFrame([dict(zip(["kurum", "baslik", "day", "tur", "konular"], s), ozet="", link=f"https://x/{i}")
                         for i, s in enumerate(satirlar)])


def kat(metin):
    return kategoriler_of(",".join(tag(metin)), 6)


class Konu(unittest.TestCase):
    def test_kategoriler_tanimli(self):
        self.assertTrue(all(t in TOPICS for ts in KATEGORILER.values() for t in ts))

    def test_eslesme(self):
        self.assertIn("Sanayi ve lojistik", kat("Konteyner navlun fiyatları arttı"))
        self.assertIn("Kocaeli ve bölge", kat("Gebze'de yeni sanayi yatırımı"))
        self.assertIn("Makro ve para", kat("Monetary policy and inflation"))
        self.assertIn("Teknoloji ve verimlilik", kat("AI and productivity growth"))
        self.assertNotIn("Sanayi ve lojistik", kat("This is an important report"))


class Secim(unittest.TestCase):
    def test_serinin_yalniz_son_sayisi(self):
        o = yayin.onemli(df(("TÜİK", "Tüketici Fiyat Endeksi (TÜFE) (Kasım 2026)", date(2026, 12, 3), "Türkiye", ""),
                            ("TÜİK", "Tüketici Fiyat Endeksi (TÜFE) (Ekim 2026)", date(2026, 11, 25), "Türkiye", "")))
        self.assertEqual(list(o["baslik"]), ["Tüketici Fiyat Endeksi (TÜFE) (Kasım 2026)"])

    def test_eski_rapor_ve_alt_sayfa_girmez(self):
        o = yayin.onemli(df(("IMF", "World Economic Outlook (October 2026)", date(2026, 12, 9), "Dünya", ""),
                            ("IMF", "Fiscal Monitor, December 2026: Executive Summary", date(2026, 12, 9), "Dünya", "")))
        self.assertTrue(o.empty)
        o = yayin.onemli(df(("Dünya Bankası", "Jobs: Discussing the Poverty, Prosperity, and Planet Report 2026", B, "Dünya", ""),
                            ("Dünya Bankası", "Poverty, Prosperity, and Planet Report 2026", date(2026, 12, 12), "Dünya", "")))
        self.assertEqual(list(o["day"]), [date(2026, 12, 12)])

    def test_rutin_duyuru_girmez(self):
        self.assertTrue(yayin.onemli(df(("TÜİK", "Süt ve Süt Ürünleri Üretimi", B, "Türkiye", ""))).empty)

    def test_kota(self):
        s = [("NBER", f"Inflation {i}", B, "Araştırma", "Ekonomi ve enflasyon") for i in range(9)]
        s += [("BIS", f"Inflation {i}", B, "Araştırma", "Ekonomi ve enflasyon") for i in range(9)]
        o = yayin.onemli(df(*s))
        self.assertEqual(o["kurum"].value_counts().to_dict(), {"NBER": 1, "BIS": 1})

    def test_ana_rapor_yalniz_resmi_kurulustan(self):
        o = yayin.onemli(df(("Deloitte", "2026 Global Impact Report", B, "Dünya", ""),
                            ("IMF", "Fiscal Monitor, December 2026", B, "Dünya", "")))
        self.assertEqual(list(o["kurum"]), ["IMF"])

    def test_bos(self):
        bos = pd.DataFrame(columns=yayin.SUTUNLAR)
        self.assertTrue(yayin.onemli(bos).empty)
        self.assertTrue(yayin.konuya_gore(bos, "Emek ve gelir").empty)


class Gosterge(unittest.TestCase):
    def test_enflasyon_ve_faiz(self):
        s = "<tr><td>11-2026</td><td>30.08</td><td>1.11</td></tr><tr><td>10-2026</td><td>29.77</td><td>2.58</td></tr>"
        self.assertEqual(gosterge.oku_enflasyon(s), [("2026-10", 29.77), ("2026-11", 30.08)])
        self.assertEqual(gosterge.oku_faiz("<tr><td>17.05.2013</td><td>-</td><td>4.50</td></tr>"), [("2013-05-17", 4.5)])

    def test_bultenler(self):
        c = "Ödemeler Dengesi İstatistikleri, Ekim 2026 Ekim ayında cari işlemler hesabı 1.043 milyon ABD doları {} "
        self.assertEqual(gosterge.oku_cari(c.format("fazla kaydetmiştir")), [("2026-10", 1043.0)])
        self.assertEqual(gosterge.oku_cari(c.format("açık vermiştir")), [("2026-10", -1043.0)])
        r = ("Uluslararası Rezervler ve Döviz Likiditesi Ge lişmeleri, 11 Aralık 2026 Resmi rezerv varlıkları, bir önceki "
             "haftaya göre %2,9 artarak 144,3 milyar ABD doları düzeyinde")
        self.assertEqual(gosterge.oku_rezerv(r), [("2026-12-11", 144.3)])

    def test_bicimi_degisen_sayfa_bos_doner(self):
        for f in (gosterge.oku_enflasyon, gosterge.oku_faiz, gosterge.oku_cari, gosterge.oku_rezerv):
            self.assertEqual(f("<html>bakım</html>"), [])

    def test_bicim(self):
        self.assertEqual(gosterge.bicim("cari", -1043), "1.043 milyon $ açık")
        self.assertEqual(gosterge.bicim("enflasyon", 30.08), "%30,08")


class TakvimVeNot(unittest.TestCase):
    def test_karar_gunleri(self):
        ol = takvim.olaylari_topla(None, date(2027, 1, 1), date(2027, 1, 31))
        self.assertEqual(ol[date(2027, 1, 21)][0][2], "TCMB faiz kararı")
        self.assertEqual(ol[date(2027, 1, 27)][0][2], "Fed faiz kararı")
        self.assertNotIn(date(2027, 1, 28), ol)
        self.assertEqual(sum("Davos" in x[2] for v in ol.values() for x in v), 1)

    def test_teblig(self):
        s = ('<a class="collection-title" href="/a/26-25" class="type-link" title="Başlık">Başlık</a><div><p dir="ltr">'
             '(A B, C D; Çalışma Tebliği No:26/25; Aralık 2026)</p>')
        t = oku_tebligler(s)[0]
        self.assertEqual((t["baslik"], t["yazar"], t["tarih"][:10]), ("Başlık", "A B, C D", "2026-12-01"))

    def test_word(self):
        from docx import Document
        o = yayin.onemli(df(("TCMB", "Enflasyon Raporu (2026-IV)", B, "Türkiye", "")))
        d = Document(io.BytesIO(ozet.docx_uret(o, [], [(B, "TÜİK", "Deneme")], B, "-")))
        self.assertIn("23.12.2026 · TÜİK: Deneme", [p.text for p in d.paragraphs])
        self.assertIn("Enflasyon Raporu", d.element.xml)


if __name__ == "__main__":
    unittest.main()
