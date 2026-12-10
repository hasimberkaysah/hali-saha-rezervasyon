from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class Kullanici(db.Model):
    __tablename__ = "kullanicilar"

    id = db.Column(db.Integer, primary_key=True)
    ad_soyad = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    telefon = db.Column(db.String(20), nullable=True)
    sifre_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="kullanici")
    olusturma_tarihi = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    def sifre_ayarla(self, sifre: str) -> None:
        self.sifre_hash = generate_password_hash(sifre)

    def sifre_kontrol(self, sifre: str) -> bool:
        return check_password_hash(self.sifre_hash, sifre)

    def __repr__(self) -> str:
        return f"<Kullanici {self.email}>"
