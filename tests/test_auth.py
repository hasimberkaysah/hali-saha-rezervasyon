import os
import sys

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from app import app
from models import Kullanici, db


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


def test_kayit_sayfasi_aciliyor(client):
    response = client.get("/kayit")
    assert response.status_code == 200
    assert "Kayıt Ol".encode("utf-8") in response.data


def test_giris_sayfasi_aciliyor(client):
    response = client.get("/giris")
    assert response.status_code == 200
    assert "Giriş Yap".encode("utf-8") in response.data


def test_basarili_kayit_ve_giris(client):
    kayit_cevap = client.post(
        "/kayit",
        data={
            "ad_soyad": "Hilal Cem",
            "email": "hilal@ornek.com",
            "telefon": "05551112233",
            "sifre": "gizli123",
            "sifre_tekrar": "gizli123",
        },
        follow_redirects=True,
    )
    assert kayit_cevap.status_code == 200
    assert "Kayıt işlemi tamamlandı".encode("utf-8") in kayit_cevap.data

    with app.app_context():
        kullanici = Kullanici.query.filter_by(email="hilal@ornek.com").first()
        assert kullanici is not None
        assert kullanici.sifre_hash != "gizli123"
        assert kullanici.sifre_kontrol("gizli123")

    giris_cevap = client.post(
        "/giris",
        data={
            "email": "hilal@ornek.com",
            "sifre": "gizli123",
        },
        follow_redirects=False,
    )
    assert giris_cevap.status_code == 302
    assert giris_cevap.headers["Location"].endswith("/")


def test_ayni_email_ile_ikinci_kayit_engellenir(client):
    veri = {
        "ad_soyad": "Test Kullanıcı",
        "email": "ayni@ornek.com",
        "telefon": "",
        "sifre": "sifre123",
        "sifre_tekrar": "sifre123",
    }
    client.post("/kayit", data=veri)
    ikinci = client.post("/kayit", data=veri)
    assert ikinci.status_code == 200
    assert "zaten bir hesap kayıtlı".encode("utf-8") in ikinci.data


def test_uyusmayan_sifre_ile_kayit_hatasi(client):
    cevap = client.post(
        "/kayit",
        data={
            "ad_soyad": "Test Kullanıcı",
            "email": "test@ornek.com",
            "telefon": "",
            "sifre": "sifre123",
            "sifre_tekrar": "farkli123",
        },
    )
    assert cevap.status_code == 200
    assert "uyuşmuyor".encode("utf-8") in cevap.data


def test_hatali_sifre_ile_giris(client):
    client.post(
        "/kayit",
        data={
            "ad_soyad": "Test Kullanıcı",
            "email": "giris@ornek.com",
            "telefon": "",
            "sifre": "dogru123",
            "sifre_tekrar": "dogru123",
        },
    )
    cevap = client.post(
        "/giris",
        data={
            "email": "giris@ornek.com",
            "sifre": "yanlis123",
        },
    )
    assert cevap.status_code == 200
    assert "E-posta adresi veya şifre hatalı".encode("utf-8") in cevap.data


def test_cikis_oturumu_temizler(client):
    client.post(
        "/kayit",
        data={
            "ad_soyad": "Test Kullanıcı",
            "email": "cikis@ornek.com",
            "telefon": "",
            "sifre": "sifre123",
            "sifre_tekrar": "sifre123",
        },
    )
    client.post(
        "/giris",
        data={"email": "cikis@ornek.com", "sifre": "sifre123"},
    )
    with client.session_transaction() as oturum:
        assert "kullanici_id" in oturum

    cevap = client.get("/cikis", follow_redirects=False)
    assert cevap.status_code == 302
    with client.session_transaction() as oturum:
        assert "kullanici_id" not in oturum
