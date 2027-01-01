from datetime import timedelta

from werkzeug.security import check_password_hash

from auth import _simdi_utc
from db import baglanti_al


def _kayit_ol(client, email="hilal@ornek.com", sifre="gizli123", ad_soyad="Hilal Cem"):
    return client.post(
        "/kayit",
        data={
            "ad_soyad": ad_soyad,
            "email": email,
            "telefon": "05551112233",
            "sifre": sifre,
            "sifre_tekrar": sifre,
        },
        follow_redirects=True,
    )


def _kullanici_getir(email):
    return baglanti_al().execute("SELECT * FROM kullanicilar WHERE email = ?", (email,)).fetchone()


def _eposta_dogrula(client, email="hilal@ornek.com"):
    kod = _kullanici_getir(email)["dogrulama_kodu"]
    return client.post("/dogrula", data={"email": email, "kod": kod}, follow_redirects=True)


def test_kayit_sayfasi_aciliyor(client):
    response = client.get("/kayit")
    assert response.status_code == 200
    assert "Kayıt Ol".encode() in response.data


def test_giris_sayfasi_aciliyor(client):
    response = client.get("/giris")
    assert response.status_code == 200
    assert "Giriş Yap".encode() in response.data
    assert "Şifremi Unuttum".encode() in response.data


def test_basarili_kayit_dogrulama_ve_giris(client):
    kayit_cevap = _kayit_ol(client)
    assert kayit_cevap.status_code == 200
    assert "6 haneli kodu girin".encode() in kayit_cevap.data

    kullanici = _kullanici_getir("hilal@ornek.com")
    assert kullanici is not None
    assert kullanici["email_dogrulandi"] == 0
    assert len(kullanici["dogrulama_kodu"]) == 6
    assert kullanici["sifre_hash"] != "gizli123"
    assert check_password_hash(kullanici["sifre_hash"], "gizli123")

    dogrula_cevap = _eposta_dogrula(client)
    assert dogrula_cevap.status_code == 200
    assert "E-posta adresiniz doğrulandı".encode() in dogrula_cevap.data

    kullanici = _kullanici_getir("hilal@ornek.com")
    assert kullanici["email_dogrulandi"] == 1
    assert kullanici["dogrulama_kodu"] is None

    giris_cevap = client.post(
        "/giris",
        data={"email": "hilal@ornek.com", "sifre": "gizli123"},
        follow_redirects=False,
    )
    assert giris_cevap.status_code == 302
    assert giris_cevap.headers["Location"].endswith("/")


def test_dogrulanmamis_kullanici_giris_yapamaz(client):
    _kayit_ol(client, email="bekleyen@ornek.com", sifre="gizli123")
    cevap = client.post(
        "/giris",
        data={"email": "bekleyen@ornek.com", "sifre": "gizli123"},
        follow_redirects=False,
    )
    assert cevap.status_code == 302
    assert "/dogrula" in cevap.headers["Location"]


def test_yanlis_dogrulama_kodu_reddedilir(client):
    _kayit_ol(client, email="kod@ornek.com", sifre="gizli123")
    cevap = client.post(
        "/dogrula",
        data={"email": "kod@ornek.com", "kod": "000000"},
    )
    assert cevap.status_code == 200
    assert "doğrulama kodu hatalı".encode() in cevap.data

    kullanici = _kullanici_getir("kod@ornek.com")
    assert kullanici["email_dogrulandi"] == 0


def test_dogrulama_kodu_tekrar_gonderilir(client):
    _kayit_ol(client, email="tekrar@ornek.com", sifre="gizli123")
    cevap = client.post(
        "/dogrula/tekrar",
        data={"email": "tekrar@ornek.com"},
        follow_redirects=True,
    )
    assert cevap.status_code == 200
    assert "yeni kod gönderildi".encode() in cevap.data


def test_ayni_email_ile_ikinci_kayit_engellenir(client):
    _kayit_ol(client, email="ayni@ornek.com", sifre="sifre123")
    ikinci = _kayit_ol(client, email="ayni@ornek.com", sifre="sifre123")
    assert ikinci.status_code == 200
    assert "zaten bir hesap kayıtlı".encode() in ikinci.data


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
    assert "uyuşmuyor".encode() in cevap.data


def test_hatali_sifre_ile_giris(client):
    _kayit_ol(client, email="giris@ornek.com", sifre="dogru123")
    _eposta_dogrula(client, email="giris@ornek.com")
    cevap = client.post(
        "/giris",
        data={"email": "giris@ornek.com", "sifre": "yanlis123"},
    )
    assert cevap.status_code == 200
    assert "E-posta adresi veya şifre hatalı".encode() in cevap.data


def test_cikis_oturumu_temizler(client):
    _kayit_ol(client, email="cikis@ornek.com", sifre="sifre123")
    _eposta_dogrula(client, email="cikis@ornek.com")
    client.post("/giris", data={"email": "cikis@ornek.com", "sifre": "sifre123"})
    with client.session_transaction() as oturum:
        assert "kullanici_id" in oturum

    cevap = client.get("/cikis", follow_redirects=False)
    assert cevap.status_code == 302
    with client.session_transaction() as oturum:
        assert "kullanici_id" not in oturum


def test_sifremi_unuttum_ve_sifre_sifirlama_basarili(client):
    _kayit_ol(client, email="unuttum@ornek.com", sifre="eski123")
    _eposta_dogrula(client, email="unuttum@ornek.com")

    istek = client.post(
        "/sifremi-unuttum",
        data={"email": "unuttum@ornek.com"},
        follow_redirects=True,
    )
    assert istek.status_code == 200
    assert "şifre sıfırlama kodu gönderildi".encode() in istek.data

    kod = _kullanici_getir("unuttum@ornek.com")["sifre_sifirlama_kodu"]
    assert kod is not None and len(kod) == 6

    sifirla = client.post(
        "/sifre-sifirla",
        data={
            "email": "unuttum@ornek.com",
            "kod": kod,
            "yeni_sifre": "yeni1234",
            "yeni_sifre_tekrar": "yeni1234",
        },
        follow_redirects=True,
    )
    assert sifirla.status_code == 200
    assert "Şifreniz başarıyla sıfırlandı".encode() in sifirla.data

    kullanici = _kullanici_getir("unuttum@ornek.com")
    assert check_password_hash(kullanici["sifre_hash"], "yeni1234")
    assert kullanici["sifre_sifirlama_kodu"] is None
    assert kullanici["sifre_sifirlama_bitis"] is None

    giris = client.post(
        "/giris",
        data={"email": "unuttum@ornek.com", "sifre": "yeni1234"},
        follow_redirects=False,
    )
    assert giris.status_code == 302


def test_suresi_dolmus_sifirlama_kodu_reddedilir(client):
    _kayit_ol(client, email="sure@ornek.com", sifre="eski123")
    _eposta_dogrula(client, email="sure@ornek.com")
    client.post("/sifremi-unuttum", data={"email": "sure@ornek.com"})

    kullanici = _kullanici_getir("sure@ornek.com")
    kod = kullanici["sifre_sifirlama_kodu"]
    gecmis = (_simdi_utc() - timedelta(minutes=1)).isoformat()
    db = baglanti_al()
    db.execute(
        "UPDATE kullanicilar SET sifre_sifirlama_bitis = ? WHERE id = ?",
        (gecmis, kullanici["id"]),
    )
    db.commit()

    cevap = client.post(
        "/sifre-sifirla",
        data={
            "email": "sure@ornek.com",
            "kod": kod,
            "yeni_sifre": "yeni1234",
            "yeni_sifre_tekrar": "yeni1234",
        },
    )
    assert cevap.status_code == 200
    assert "süresi dolmuş".encode() in cevap.data
