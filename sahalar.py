from app import app
from db import baglanti_al

ORNEK_SAHALAR = [
    ("Büyük Açık Saha", "16 kişi rahat oynayabilmektedir.", 3200),
    ("Kapalı Saha", "14 kişi rahat oynayabilmektedir.", 3500),
    ("Küçük Açık Saha", "14 kişi rahat oynayabilmektedir.", 2800),
]

with app.app_context():
    db = baglanti_al()
    if db.execute("SELECT COUNT (*) FROM SAHALAR").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO sahalar (ad, aciklama , saatlik_fiyat) VALUES (?,?,?)",
            ORNEK_SAHALAR,
        )
        db.commit()
    
        print("Sahalar eklendi")
    else:
        print("Sahalar zaten ekli")
