from werkzeug.security import check_password_hash

from db import baglanti_al


def _kayit_ve_giris(client, email="hilal@ornek.com", sifre="gizli123", ad_soyad="Hilal Cem"):
    client.post(
        "/kayit",
        data={
            "ad_soyad": ad_soyad,
            "email": email,
            "telefon": "05551112233",
            "sifre": sifre,
            "sifre_tekrar": sifre,
        },
    )
    kod = baglanti_al().execute("SELECT dogrulama_kodu FROM kullanicilar WHERE email = ?", (email,)).fetchone()["dogrulama_kodu"]
    client.post("/dogrula", data={"email": email, "kod": kod})
    client.post("/giris", data={"email": email, "sifre": sifre})


def test_giris_yapmadan_profile_erisim_engellenir(client):
    cevap = client.get("/profil", follow_redirects=False)
    assert cevap.status_code == 302
    assert "/giris" in cevap.headers["Location"]


def test_profil_sayfasi_kullanici_bilgilerini_gosterir(client):
    _kayit_ve_giris(client)
    cevap = client.get("/profil")
    assert cevap.status_code == 200
    assert "Hilal Cem".encode() in cevap.data
    assert "hilal@ornek.com".encode() in cevap.data


def test_profil_bilgileri_guncellenir(client):
    _kayit_ve_giris(client)
    cevap = client.post(
        "/profil",
        data={
            "ad_soyad": "Hilal Cem Yeni",
            "email": "yeni@ornek.com",
            "telefon": "05559998877",
        },
        follow_redirects=True,
    )
    assert cevap.status_code == 200
    assert "Profil bilgileriniz güncellendi".encode() in cevap.data

    kullanici = baglanti_al().execute("SELECT * FROM kullanicilar WHERE email = ?", ("yeni@ornek.com",)).fetchone()
    assert kullanici is not None
    assert kullanici["ad_soyad"] == "Hilal Cem Yeni"
    assert kullanici["telefon"] == "05559998877"

    with client.session_transaction() as oturum:
        assert oturum["kullanici_ad"] == "Hilal Cem Yeni"


def test_baska_kullanicinin_emaili_alinamaz(client):
    client.post(
        "/kayit",
        data={
            "ad_soyad": "Diğer Kullanıcı",
            "email": "diger@ornek.com",
            "telefon": "",
            "sifre": "sifre123",
            "sifre_tekrar": "sifre123",
        },
    )
    _kayit_ve_giris(client)

    cevap = client.post(
        "/profil",
        data={
            "ad_soyad": "Hilal Cem",
            "email": "diger@ornek.com",
            "telefon": "05551112233",
        },
        follow_redirects=True,
    )
    assert cevap.status_code == 200
    assert "başka bir hesap tarafından kullanılıyor".encode() in cevap.data


def test_sifre_degistirme_basarili(client):
    _kayit_ve_giris(client)
    cevap = client.post(
        "/profil/sifre",
        data={
            "mevcut_sifre": "gizli123",
            "yeni_sifre": "yenisifre123",
            "yeni_sifre_tekrar": "yenisifre123",
        },
        follow_redirects=True,
    )
    assert cevap.status_code == 200
    assert "Şifreniz başarıyla güncellendi".encode() in cevap.data

    kullanici = baglanti_al().execute("SELECT sifre_hash FROM kullanicilar WHERE email = ?", ("hilal@ornek.com",)).fetchone()
    assert check_password_hash(kullanici["sifre_hash"], "yenisifre123")
    assert not check_password_hash(kullanici["sifre_hash"], "gizli123")


def test_yanlis_mevcut_sifre_ile_degistirme_engellenir(client):
    _kayit_ve_giris(client)
    cevap = client.post(
        "/profil/sifre",
        data={
            "mevcut_sifre": "yanlis123",
            "yeni_sifre": "yenisifre123",
            "yeni_sifre_tekrar": "yenisifre123",
        },
        follow_redirects=True,
    )
    assert cevap.status_code == 200
    assert "Mevcut şifreniz hatalı".encode() in cevap.data
