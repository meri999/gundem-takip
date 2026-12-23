# İktisat Gündem Takip

Bir iktisatçı ve köşe yazarı için yayın takip paneli: önemli yayınlar, temel göstergeler, ekonomi takvimi ve köşe yazısı önerileri.

Canlı panel: https://gundem-takip-hblye6sqvivakr2yp6if3y.streamlit.app/

## Çalıştırma
```
pip install -r requirements.txt
python -m gundem.collect        # günlük veri toplama
python -m gundem.backfill 2     # Google Haberler'den son günlerin haberleri (öneri hazırlığı için)
streamlit run app.py            # paneli açar
python -m unittest tests.test_masa tests.test_oneri
```

## Sayfalar
| Sayfa | Gösterdiği |
|---|---|
| Önemli yayınlar | Son 30 günün en çok 15 yayını, seçilme nedeniyle: Türkiye, Dünya, Araştırma. Word notu olarak indirilir |
| Veri ve takvim | Politika faizi, enflasyon, işsizlik, kur, cari denge, rezerv; altında TÜİK, TCMB, Fed ve ECB tarihleri |
| Yazı masası | Köşe yazısı önerileri: tez, rakam, karşı görüş, kaynak (`data/kose_yazisi_onerileri.json`). Her pazartesi 16.00'da 5 yeni öneriyle kendiliğinden yenilenir |
| Arşiv | Son 100 günün bütün yayınları; konu, kurum, tarih ve sözcükle arama |

Konular sayfa değil süzgeçtir: Makro ve para, Dış ticaret ve kur, Emek ve gelir, Sanayi ve lojistik, Kocaeli ve bölge, Teknoloji ve verimlilik (`gundem/config.py`, `KATEGORILER`).

## Önemli yayın kuralı
Puan ya da tahmin yoktur; kural `gundem/yayin.py` içindedir.
- **Türkiye:** `KURAL_TR` listesindeki TCMB, TÜİK ve Hazine yayınları. Aynı serinin yalnız son sayısı alınır.
- **Dünya:** IMF, Dünya Bankası, ILO ve BIS ana raporları (`kurulus.ANA_RAPOR`), en çok 4. Eski raporun yeniden dizine girmiş sayfası alınmaz.
- **Araştırma:** Konu süzgecine giren çalışmalar, en çok 4, kurum başına 1 (TCMB tebliği 2). Türkiye'yi konu alanlar öne geçer.

Dünya ve Araştırma'da boş kalan yer Türkiye yayınlarına geçer.

## Yapı
- `gundem/config.py`: haber kaynakları, konu sözlüğü, kategoriler
- `gundem/collect.py`: günlük toplama; `gundem/backfill.py`: Google Haberler aramaları
- `gundem/resmi.py`: TCMB, Hazine ve Maliye Bakanlığı, TÜİK duyuruları
- `gundem/kurulus.py`: IMF, Dünya Bankası, ILO, BIS, Deloitte
- `gundem/thinktank.py`: NBER, CEPR, BIS, ECB, PIIE, Resolution Foundation, Equitable Growth ve TCMB çalışma tebliğleri
- `gundem/gosterge.py`: göstergeler; `gundem/events.py`, `gundem/takvim.py`: takvim
- `gundem/yayin.py`: ortak yayın listesi ve seçim; `gundem/ozet.py`: Word notu; `gundem/theme.py`: görünüm
- `.github/workflows/collect.yml`: her sabah otomatik toplama

## Haftalık öneriler
Önerileri zamanlanmış bir Claude görevi yazar; kuralları `docs/oneri_yonergesi.md` dosyasındadır. `gundem/oneri.py` yayından önce denetler: kaynak veritabanında yoksa, metindeki bir sayı kartın kaynaklarında geçmiyorsa, zorunlu alan boşsa ya da veri 48 saatten eskiyse öneriler yayımlanmaz, eskileri kalır. Denetim tezin niteliğini ölçmez.

## Takvime olay eklemek
`gundem/takvim.py` içindeki `PLANLI` listesine bir satır ekleyin: başlangıç, bitiş, ad, kapsam (TR, DUNYA) ve **kaynak**. Doğrulanmamış tarih eklemeyin. 2028 tarihleri Aralık 2027'de eklenmelidir.

## Konu sözlüğü
`TOPICS` içinde `kelime` kelimenin başında eşleşir, `=kelime` yalnızca tam kelime eşleşir, `!kelime` geçiyorsa konu sayılmaz. Sözlük değişince `python -m gundem.collect` eski kayıtları da yeniden etiketler.

## Veri kaynakları ve sınırları
- Göstergeler API anahtarı istemez: enflasyon, faiz, kur, cari denge ve rezerv TCMB sayfalarından, işsizlik OECD üzerinden okunur. Sayfa biçimi değişirse eski değer dönemiyle birlikte kalır.
- NBER beslemesinde tarih yoktur; tarih, kaydın ilk görüldüğü gündür. TCMB tebliğlerinin yalnız ayı bilinir.
- IMF, Dünya Bankası ve Deloitte yayınları Google Haberler `site:` aramalarından gelir; tarih, sayfanın dizine girdiği gündür.
- OECD ve UNCTAD beslemeleri botlara kapalıdır. Bruegel beslemesi yayın değil etkinlik verir.
- Veritabanına yalnız `HABER_KAYNAKLARI` listesindeki kaynakların haberleri yazılır; dosya GitHub'ın 100 MB sınırına yaklaşmasın diye.

Geliştirici: Meryem Türel, 2026
