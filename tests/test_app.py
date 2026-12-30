import os

os.environ["DATABASE_URL"] = (
    "sqlite:///:memory:"  # testlerin veritabanına dokunmaması için app import edilmeden ayarlanmalı
)

from app import app


def test_sahalar_sayfasi_acilir():
    client = app.test_client()
    yanit = client.get("/sahalar")
    assert yanit.status_code == 200


def test_girissiz_rezervasyon_sayfasi_yonlendirir():
    client = app.test_client()
    yanit = client.get("/rezervasyon/1")
    assert yanit.status_code == 302
    assert "/giris" in yanit.headers["Location"]


def test_girissiz_rezervasyonlarim_sayfasi_yonlendirir():
    client = app.test_client()
    yanit = client.get("/rezervasyonlarim")
    assert yanit.status_code == 302
    assert "/giris" in yanit.headers["Location"]
