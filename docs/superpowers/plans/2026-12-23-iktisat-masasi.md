# İktisat masası uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Bu oturumda doğrudan uygulanıyor.

**Goal:** Paneli 4 sayfalık, yayın merkezli iktisat masasına çevirmek.
**Architecture:** Toplayıcılar SQLite'a yazar; `yayin.py` üç tabloyu tek listeye indirip önemli olanları seçer; `gosterge.py` göstergeleri tutar; `app.py` yalnız gösterir.
**Tech Stack:** Python 3.12, Streamlit, pandas, pypdf, unittest.
**Spec:** ../specs/2026-12-23-iktisat-masasi-design.md

## Global Constraints
- Palet `theme.py`; palet dışı renk yok. İşveren/üniversite adı hiçbir dosyaya yazılmaz. Commit ve push yok (kullanıcı ister).

## Review Focus
- Eski raporun yeni tarihle dizine girmesi → önemli sayılmaz.
- Aynı bültenin iki ayı → yalnız sonuncusu.
- Gelecek tarihli kayıt (PIIE etkinliği) → gösterilmez.
- Gösterge sayfası biçim değiştirirse → eski değer korunur.
- Boş tablo → sayfa çökmez.

- [x] 1. `config.py`, `topics.py`: 6 kategori, yeni sözlükler. Test: `test_topics`.
- [x] 2. `yayin.py`: `yukle(gun) -> DataFrame[kurum,baslik,ozet,link,day,konular,tur]`, `onemli(df, bugun, n=15) -> DataFrame+neden`. Test: `test_yayin`.
- [x] 3. `gosterge.py`: ayrıştırıcılar, `collect_gosterge(con)`, `son_degerler() -> list[dict]`. Test: `test_gosterge`.
- [x] 4. `takvim.py`: sosyal günler çıkar, 2027 TCMB/Fed/ECB girer. Test: `test_takvim`.
- [x] 5. `thinktank.py`, `resmi.py`, `collect.py`, `backfill.py`, `events.py`: yeni kaynaklar, Meclis ve arXiv çıkar.
- [x] 6. `ozet.py` (Word notu), `app.py`, tema; `AppTest` ile 4 sayfa.
- [x] 7. Veri toplama, tarayıcıda gözle kontrol, README ve CLAUDE.md.
