# İktisat Gündem Takip: tasarım

**Amaç:** Günlük haber taramayan, önemli yayınları kaçırmak istemeyen bir iktisatçı ve köşe yazarı için sade panel.
**Hedef olmayan:** haber akışı, şirket/ihale takibi, zamanlanmış öneri üretimi. İşveren ve üniversite bilgisi ekrana, koda ya da depoya yazılmaz.

## Yaklaşımlar
1. 11 sayfalık konu bazlı panel: kapsamlı, ama haber taramaya dayanıyor; kullanıcı reddetti.
2. **4 sayfa, yayın merkezli (seçildi, 23.12.2026):** konular sayfa değil süzgeç.

## Sayfalar
- **Önemli yayınlar** (açılış): son 30 günün en çok 15 yayını; kurum, tarih, bağlantı, seçilme nedeni, varsa özet; Word notu.
- **Veri ve takvim:** kur, politika faizi, enflasyon, işsizlik, cari denge, rezerv (son, önceki, dönem, kaynak); altında TÜİK, TCMB, Fed, ECB tarihleri.
- **Yazı masası:** elle hazırlanan öneriler: tez, rakam, karşı görüş, kaynak; kart başına en çok 2 haber bağlantısı.
- **Arşiv:** bütün yayınlar; konu, kurum, tarih ve sözcükle arama.

Konu süzgeci: Makro ve para, Dış ticaret ve kur, Emek ve gelir, Sanayi ve lojistik, Kocaeli ve bölge, Teknoloji ve verimlilik.

## Seçim kuralı (sabit, puan tahmini yok)
Türkiye (kalan yer; TCMB raporları ve faiz kararı, TÜİK ana bültenleri, Hazine bütçe ve borç), dünya ana raporları en çok 4, araştırma en çok 4 (kurum başına 1, TCMB tebliği 2, yalnız konusu eşleşen).
Aynı serinin yalnız son sayısı alınır. Her yayının yanında nedeni yazar.

## Hata davranışı
Bir kaynak çökerse diğerleri çalışır; gösterge okunamazsa eldeki son değer dönemiyle kalır; hiç yoksa satır gösterilmez. Değer uydurulmaz.

## Uygulayıcıya bırakılan kararlar
Göstergeler anahtarsız resmî sayfalardan okunur (EVDS anahtarı gerekmez). İşsizlik OECD üzerinden gelir. Veritabanına yalnız uygun kaynakların haberi yazılır, arXiv toplanmaz (dosya GitHub'ın 100 MB sınırına yaklaşıyordu). Eski kayıtlar silinmez.
