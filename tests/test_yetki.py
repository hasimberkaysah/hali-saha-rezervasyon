import pytest

from app import app

<<<<<<< HEAD
@pytest.mark.parametrize("adres",["/rezervasyon/1","/rezervasyonlarim"])
=======

@pytest.mark.parametrize("adres", ["/rezervasyon/1", "/rezervasyonlarim"])
>>>>>>> origin/main
def test_girissiz_kullanici_giris_sayfasina_yonlendirir(adres):
    cevap = app.test_client().get(adres)

    assert cevap.status_code == 302
    assert "/giris" in cevap.headers["Location"]
