from app import app
from models import Saha, db

with app.app_context():
    if Saha.query.count() == 0:
        db.session.add_all(
            [
                Saha(
                    ad="Büyük Açık Saha",
                    saatlik_fiyat=3200,
                    aciklama="16 kişi rahat oynayabilmektedir.",
                ),
                Saha(
                    ad="Kapalı Saha",
                    saatlik_fiyat=3500,
                    aciklama="14 kişi rahat oynayabilmektedir.",
                ),
                Saha(
                    ad="Küçük Açık Saha",
                    saatlik_fiyat=2800,
                    aciklama="14 kişi rahat oynayabilmektedir.",
                ),
            ]
        )
        db.session.commit()
        print("Sahalar eklendi")
    else:
        print("Sahalar zaten ekli")
