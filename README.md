# hali-saha-rezervasyon

![CI](https://github.com/hasimberkaysah/hali-saha-rezervasyon/actions/workflows/ci.yml/badge.svg)

Halı saha sahiplerinin sahalarını yönetebildiği, kullanıcıların ise online rezervasyon yapabildiği Flask tabanlı web uygulaması.

## Ekip

| Ad Soyad | Öğrenci No | GitHub |
|---|---|---|
| Haşim Berkay ŞAH | 242925034 | @hasimberkaysah |
| Hilal Cem Hamdanoğulları | 242925014 | @hilalcem |

## Özellikler

- Kullanıcı kaydı, e-posta doğrulama (6 haneli kod) ve giriş
- Şifre sıfırlama
- Profil görüntüleme ve güncelleme, şifre değiştirme
- Saha listeleme ve müsait saatleri görme
- Rezervasyon oluşturma ve iptal etme
  - Aynı saha, gün ve saat iki kez alınamaz
  - Geçmiş zamana rezervasyon yapılamaz
  - Sadece kendi ve gelecekteki rezervasyonlar iptal edilebilir
- Admin paneli: saha yönetimi, rezervasyonları görme ve iptal etme


## Görev Dağılımı

| Bölüm | Yapan |
|---|---|
| Anasayfa, Hakkında | Haşim Berkay ŞAH |
| Saha listeleme | Haşim Berkay ŞAH |
| Rezervasyon yapma (müsait saatler, çift rezervasyon engeli) | Haşim Berkay ŞAH |
| Rezervasyonlarım ve rezervasyon iptali | Haşim Berkay ŞAH |
| Giriş zorunluluğu (`giris_gerekli`, `yetki.py`) | Haşim Berkay ŞAH |
| Admin yetkisi kontrolü (`admin_gerekli`, `yetki.py`) | Hilal Cem Hamdanoğulları |
| Rezervasyon ve yetki testleri | Haşim Berkay ŞAH |
| Kayıt, giriş, çıkış | Hilal Cem Hamdanoğulları |
| E-posta doğrulama, şifre sıfırlama | Hilal Cem Hamdanoğulları |
| Profil sayfası ve şifre değiştirme | Hilal Cem Hamdanoğulları |
| Admin paneli ve saha yönetimi | Hilal Cem Hamdanoğulları |
| Kayıt, profil ve admin testleri | Hilal Cem Hamdanoğulları |
| Veritabanı modelleri, sayfa şablonu, CI ve ruff ayarları | Ortak |

## Kullanılan Teknolojiler

- Python 3.14, Flask
- SQLite (`sqlite3`)
- pytest (birim/entegrasyon testi), Playwright (uçtan uca tarayıcı testi), ruff (statik kod denetimi ve formatlama)
- GitHub Actions (CI) ve Dependabot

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
python -m ruff check .
python -m ruff format --check .
python -m pytest -v
```

Birim testleri gerçek veritabanına dokunmaz, geçici bir bellek veritabanı kullanır. Uçtan uca tarayıcı testleri (`tests/test_tarayici.py`) çalışırken uygulamanın `http://127.0.0.1:5000` adresinde açık olması gerekir.

## Proje Yapısı

```
app.py            Uygulama, anasayfa, hakkında, saha listesi
auth.py           Kayıt, e-posta doğrulama, giriş, şifre sıfırlama, çıkış
mail.py           6 haneli kod üretimi ve SMTP e-posta gönderimi
profil.py         Profil sayfaları ve şifre değiştirme
admin.py          Admin paneli ve saha yönetimi
rezervasyon.py    Rezervasyon yapma, listeleme, iptal
yetki.py          Giriş ve admin yetki kontrolü (giris_gerekli, admin_gerekli)
db.py             SQLite bağlantı ve şema kurulum yardımcıları
schema.sql        SQLite veritabanı tablo şeması
sahalar.py        Örnek saha verisi
templates/        HTML şablonları
static/           CSS
tests/            pytest ve Playwright testleri
```

## Çalışma Düzeni

- `main` dalına doğrudan push yapılmaz. Her iş ayrı dalda yapılır, pull request ile birleştirilir ve diğer kişi inceler.
- Görevler GitHub Projects üzerinden takip edilir.