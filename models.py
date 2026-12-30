from datetime import UTC, datetime

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class Kullanici(db.Model):
    __tablename__ = "kullanicilar"

    id = db.Column(db.Integer, primary_key=True)
    ad_soyad = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    telefon = db.Column(db.String(20), nullable=True)
    sifre_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="kullanici")
    email_dogrulandi = db.Column(db.Boolean, nullable=False, default=False)
    dogrulama_kodu = db.Column(db.String(6), nullable=True)
    sifre_sifirlama_kodu = db.Column(db.String(6), nullable=True)
    sifre_sifirlama_bitis = db.Column(db.DateTime, nullable=True)
    olusturma_tarihi = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(UTC))

    def sifre_ayarla(self, sifre: str) -> None:
        self.sifre_hash = generate_password_hash(sifre)

    def sifre_kontrol(self, sifre: str) -> bool:
        return check_password_hash(self.sifre_hash, sifre)

    def __repr__(self) -> str:
        return f"<Kullanici {self.email}>"


class Saha(db.Model):
    __tablename__ = "sahalar"

    id = db.Column(db.Integer, primary_key=True)
    ad = db.Column(db.String(100), nullable=False)
    saatlik_fiyat = db.Column(db.Integer, nullable=False)
    aciklama = db.Column(db.String(200), nullable=True)
    aktif = db.Column(db.Boolean, default=True, nullable=False)

    rezervasyonlar = db.relationship(
        "Rezervasyon", back_populates="saha"
    )  # rezervasyon sınıfındaki saha ile eşleşir

    def __repr__(self) -> str:  # Saha ismini string döndürür
        return f"<Saha {self.ad}"


class Rezervasyon(db.Model):
    __tablename__ = "rezervasyonlar"

    id = db.Column(db.Integer, primary_key=True)
    saha_id = db.Column(db.Integer, db.ForeignKey("sahalar.id"), nullable=False)
    kullanici_id = db.Column(db.Integer, db.ForeignKey("kullanicilar.id"), nullable=False)
    tarih = db.Column(db.Date, nullable=False)
    saat = db.Column(db.Time, nullable=False)
    durum = db.Column(db.String(20), nullable=False, default="rezervasyon onaylandı")
    olusturulma_tarihi = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(UTC)
    )  # rezervasyon oluşturulduğun o anki bilgisayar saatini alır

    saha = db.relationship("Saha", back_populates="rezervasyonlar")
    kullanici = db.relationship("Kullanici")

    __table_args__ = (
        db.Index(
            "ux_aktif_rezervasyon",
            "saha_id",
            "tarih",
            "saat",
            unique=True,
            sqlite_where=db.text("durum != 'iptal'"),
        ),
    )  # Aynı saha + tarih + saat 1 REZERVASYON Yapılabilir
