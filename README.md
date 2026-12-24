# hali-saha-rezervasyon

Halı saha sahiplerinin sahalarını yönetebildiği, kullanıcıların ise online rezervasyon yapabildiği Flask tabanlı web uygulaması.

## Ekip

| Ad Soyad | Öğrenci No | GitHub |
|---|---|---|
| Haşim Berkay ŞAH | 242925034 | @hasimberkaysah |
| Hilal Cem Hamdanoğulları | 242925014 | @hilalcem |

## Özellikler

- Kullanıcı kaydı ve girişi
- Profil görüntüleme ve güncelleme, şifre değiştirme
- Saha listeleme ve müsait saatleri görme
- Rezervasyon oluşturma ve iptal etme
  - Aynı saha, gün ve saat iki kez alınamaz
  - Geçmiş zamana rezervasyon yapılamaz
  - Sadece kendi ve gelecekteki rezervasyonlar iptal edilebilir
- Admin paneli (saha ve rezervasyon yönetimi)

Proje geliştirme aşamasındadır.

## Kullanılan Teknolojiler

- Python 3.12, Flask, Flask-SQLAlchemy
- SQLite
- pytest (test), ruff (kod denetimi)
- GitHub Actions (otomatik test)

## Kurulum

```bash
git clone https://github.com/hasimberkaysah/hali-saha-rezervasyon.git
cd hali-saha-rezervasyon
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

## Çalıştırma

Örnek sahaları veritabanına ekleyin (tablo boşsa 3 saha eklenir):

```bash
python sahalar.py
```

Uygulamayı başlatın:

```bash
python app.py
```

Tarayıcıda `http://127.0.0.1:5000` adresini açın.

## Testler ve Kod Denetimi

```bash
pytest
ruff check .
```

Testler gerçek veritabanına dokunmaz, geçici bir bellek veritabanı kullanır.

## Proje Yapısı

```
app.py            Uygulama, anasayfa, hakkında, saha listesi
auth.py           Kayıt, giriş, çıkış
profil.py         Profil sayfaları
rezervasyon.py    Rezervasyon yapma, listeleme, iptal
yetki.py          Giriş zorunluluğu (giris_gerekli)
models.py         Veritabanı modelleri
sahalar.py        Örnek saha verisi
templates/        HTML şablonları
static/           CSS
tests/            pytest testleri
```

## Çalışma Düzeni

- `main` dalına doğrudan push yapılmaz. Her iş ayrı dalda yapılır, pull request ile birleştirilir ve diğer kişi inceler.
- Görevler GitHub Projects üzerinden takip edilir.