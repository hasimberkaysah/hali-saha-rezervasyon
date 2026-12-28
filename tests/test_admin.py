import os
import sys
from datetime import date, time, timedelta

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest

from app import app
from models import Kullanici, Rezervasyon, Saha, db


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.app_context():
        db.drop_all()
        db.create_all()
        with app.test_client() as test_client:
            yield test_client
        db.session.remove()
        db.drop_all()
        db.create_all()


def _kullanici_olustur_ve_giris(client, email, sifre="sifre123", rol="kullanici"):
    with app.app_context():
        kullanici = Kullanici(
            ad_soyad="Test Hesap", email=email, rol=rol, email_dogrulandi=True
        )
        kullanici.sifre_ayarla(sifre)
        db.session.add(kullanici)
        db.session.commit()
        kullanici_id = kullanici.id
    client.post("/giris", data={"email": email, "sifre": sifre})
    return kullanici_id


def test_girissiz_admin_paneline_erisim_engellenir(client):
    cevap = client.get("/admin/", follow_redirects=False)
    assert cevap.status_code == 302
    assert "/giris" in cevap.headers["Location"]


def test_normal_kullanici_admin_paneline_giremez(client):
    _kullanici_olustur_ve_giris(client, "uye@ornek.com", rol="kullanici")
    cevap = client.get("/admin/", follow_redirects=False)
    assert cevap.status_code == 302
    assert cevap.headers["Location"].endswith("/")


def test_admin_paneli_ozet_ve_rezervasyonlari_gosterir(client):
    uye_id = _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    with app.app_context():
        saha = Saha(ad="Merkez Saha", saatlik_fiyat=3000, aciklama="Kapalı zemin")
        db.session.add(saha)
        db.session.commit()
        rezervasyon = Rezervasyon(
            saha_id=saha.id,
            kullanici_id=uye_id,
            tarih=date.today() + timedelta(days=1),
            saat=time(19, 0),
        )
        db.session.add(rezervasyon)
        db.session.commit()

    cevap = client.get("/admin/")
    assert cevap.status_code == 200
    assert "Admin Paneli".encode() in cevap.data
    assert "Merkez Saha".encode() in cevap.data


def test_admin_rezervasyon_iptal_edebilir(client):
    uye_id = _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    with app.app_context():
        saha = Saha(ad="Kuzey Saha", saatlik_fiyat=2500)
        db.session.add(saha)
        db.session.commit()
        rez = Rezervasyon(
            saha_id=saha.id,
            kullanici_id=uye_id,
            tarih=date.today() + timedelta(days=2),
            saat=time(20, 0),
        )
        db.session.add(rez)
        db.session.commit()
        rez_id = rez.id

    cevap = client.post(f"/admin/rezervasyon/{rez_id}/iptal", follow_redirects=True)
    assert cevap.status_code == 200
    assert "Rezervasyon iptal edildi".encode() in cevap.data

    with app.app_context():
        guncel = db.session.get(Rezervasyon, rez_id)
        assert guncel.durum == "iptal"


def test_admin_olmayan_rezervasyon_iptali_hata_verir(client):
    _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    cevap = client.post("/admin/rezervasyon/999/iptal", follow_redirects=True)
    assert cevap.status_code == 200
    assert "Rezervasyon bulunamadı".encode() in cevap.data
