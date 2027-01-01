def test_sahalar_sayfasi_acilir(client):
    yanit = client.get("/sahalar")
    assert yanit.status_code == 200


def test_girissiz_rezervasyon_sayfasi_yonlendirir(client):
    yanit = client.get("/rezervasyon/1")
    assert yanit.status_code == 302
    assert "/giris" in yanit.headers["Location"]


def test_girissiz_rezervasyonlarim_sayfasi_yonlendirir(client):
    yanit = client.get("/rezervasyonlarim")
    assert yanit.status_code == 302
    assert "/giris" in yanit.headers["Location"]
