# hali-saha-rezervasyon

Halı saha sahiplerinin sahalarını yönetebildiği, kullanıcıların ise online rezervasyon yapabildiği Flask tabanlı web uygulaması.

## Ekip

| Ad Soyad | Öğrenci No | GitHub |
|---|---|---|
| Haşim Berkay ŞAH | 242925034 | @hasimberkaysah |
| Hilal Cem Hamdanoğulları | 242925014 | @hilalcem |

## Özellikler

- Kullanıcı kaydı ve girişi
- Saha listeleme ve müsait saatleri görme
- Rezervasyon oluşturma ve iptal etme
- Admin paneli (saha ve rezervasyon yönetimi)

> Proje geliştirme aşamasındadır. 
## Kullanılan Teknolojiler

- Python, Flask
- SQLite
- pytest

## Kurulum

```bash
git clone https://github.com/<kullanici-adi>/hali-saha-rezervasyon.git
cd hali-saha-rezervasyon
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Uygulama `http://127.0.0.1:5000` adresinde açılır.

## Proje Yönetimi

- Görevler: [GitHub Projects panosu](<pano-linki>)
- Gereksinimler: [docs/gereksinimler.md](docs/gereksinimler.md)

## Çalışma Düzeni

- `main` branch'ine doğrudan push yapılmaz.
- Her iş ayrı branch'te yapılır (`feature/...`) ve Pull Request ile birleştirilir.
- Pull Request'i diğer ekip üyesi inceler.