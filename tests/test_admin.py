from datetime import date, timedelta

import pytest
from werkzeug.security import generate_password_hash

from db import baglanti_al


def _kullanici_olustur_ve_giris(client, email, sifre="sifre123", rol="kullanici"):
    db = baglanti_al()
    kullanici_id = db.execute(
        "INSERT INTO kullanicilar (ad_soyad, email, sifre_hash, rol, email_dogrulandi) VALUES (?, ?, ?, ?, 1)",
        ("Test Hesap", email, generate_password_hash(sifre), rol),
    ).lastrowid
    db.commit()
    client.post("/giris", data={"email": email, "sifre": sifre})
    return kullanici_id


def _saha_ekle(ad, fiyat, aciklama=None, aktif=1):
    db = baglanti_al()
    saha_id = db.execute(
        "INSERT INTO sahalar (ad, saatlik_fiyat, aciklama, aktif) VALUES (?, ?, ?, ?)",
        (ad, fiyat, aciklama, aktif),
    ).lastrowid
    db.commit()
    return saha_id


def _rezervasyon_ekle(saha_id, kullanici_id, gun_sonra=1, saat="19:00"):
    db = baglanti_al()
    tarih = (date.today() + timedelta(days=gun_sonra)).isoformat()
    rez_id = db.execute(
        "INSERT INTO rezervasyonlar (saha_id, kullanici_id, tarih, saat) VALUES (?, ?, ?, ?)",
        (saha_id, kullanici_id, tarih, saat),
    ).lastrowid
    db.commit()
    return rez_id


@pytest.mark.parametrize("adres", ["/admin/", "/admin/sahalar", "/admin/sahalar/1/duzenle"])
def test_girissiz_admin_sayfalarina_erisim_engellenir(client, adres):
    cevap = client.get(adres, follow_redirects=False)
    assert cevap.status_code == 302
    assert "/giris" in cevap.headers["Location"]


@pytest.mark.parametrize("adres", ["/admin/", "/admin/sahalar"])
def test_normal_kullanici_admin_sayfalarina_giremez(client, adres):
    _kullanici_olustur_ve_giris(client, "uye@ornek.com", rol="kullanici")
    cevap = client.get(adres, follow_redirects=False)
    assert cevap.status_code == 302
    assert cevap.headers["Location"].endswith("/")


def test_admin_paneli_ozet_ve_rezervasyonlari_gosterir(client):
    uye_id = _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    saha_id = _saha_ekle("Merkez Saha", 3000, "Kapalı zemin")
    _rezervasyon_ekle(saha_id, uye_id, gun_sonra=1, saat="19:00")

    cevap = client.get("/admin/")
    assert cevap.status_code == 200
    assert "Admin Paneli".encode() in cevap.data
    assert "Merkez Saha".encode() in cevap.data


def test_admin_rezervasyon_iptal_edebilir(client):
    uye_id = _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    saha_id = _saha_ekle("Kuzey Saha", 2500)
    rez_id = _rezervasyon_ekle(saha_id, uye_id, gun_sonra=2, saat="20:00")

    cevap = client.post(f"/admin/rezervasyon/{rez_id}/iptal", follow_redirects=True)
    assert cevap.status_code == 200
    assert "Rezervasyon iptal edildi".encode() in cevap.data

    durum = baglanti_al().execute("SELECT durum FROM rezervasyonlar WHERE id = ?", (rez_id,)).fetchone()["durum"]
    assert durum == "iptal"


def test_admin_olmayan_rezervasyon_iptali_hata_verir(client):
    _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    cevap = client.post("/admin/rezervasyon/999/iptal", follow_redirects=True)
    assert cevap.status_code == 200
    assert "Rezervasyon bulunamadı".encode() in cevap.data


def test_admin_yeni_saha_ekleyebilir(client):
    _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    cevap = client.post(
        "/admin/sahalar",
        data={
            "ad": "Yeni Kapalı Saha",
            "saatlik_fiyat": "3400",
            "aciklama": "Isıtmalı zemin",
        },
        follow_redirects=True,
    )
    assert cevap.status_code == 200
    assert "Yeni saha başarıyla eklendi".encode() in cevap.data

    saha = baglanti_al().execute("SELECT * FROM sahalar WHERE ad = ?", ("Yeni Kapalı Saha",)).fetchone()
    assert saha is not None
    assert saha["saatlik_fiyat"] == 3400
    assert saha["aktif"] == 1


@pytest.mark.parametrize(
    ("ad", "fiyat", "beklenen_hata"),
    [
        ("", "3000", "Saha adı boş bırakılamaz"),
        ("Saha A", "abc", "geçerli bir tam sayı"),
        ("Saha A", "0", "sıfırdan büyük olmalıdır"),
        ("Saha A", "-500", "sıfırdan büyük olmalıdır"),
    ],
)
def test_hatali_saha_ekleme_400_doner(client, ad, fiyat, beklenen_hata):
    _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    cevap = client.post(
        "/admin/sahalar",
        data={"ad": ad, "saatlik_fiyat": fiyat, "aciklama": ""},
    )
    assert cevap.status_code == 400
    assert beklenen_hata.encode() in cevap.data


def test_admin_saha_duzenleyebilir(client):
    _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    saha_id = _saha_ekle("Eski Ad", 2000, "Eski")

    cevap = client.post(
        f"/admin/sahalar/{saha_id}/duzenle",
        data={"ad": "Güncel Saha", "saatlik_fiyat": "2750", "aciklama": "Yenilendi"},
        follow_redirects=True,
    )
    assert cevap.status_code == 200
    assert "Saha bilgileri güncellendi".encode() in cevap.data

    guncel = baglanti_al().execute("SELECT * FROM sahalar WHERE id = ?", (saha_id,)).fetchone()
    assert guncel["ad"] == "Güncel Saha"
    assert guncel["saatlik_fiyat"] == 2750


def test_admin_sahayi_pasife_alinca_listede_gorunmez(client):
    _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    saha_id = _saha_ekle("Bakımdaki Saha", 2800, aktif=1)

    cevap = client.post(f"/admin/sahalar/{saha_id}/durum", follow_redirects=True)
    assert cevap.status_code == 200
    assert "Saha pasife alındı".encode() in cevap.data

    liste_cevap = client.get("/sahalar")
    assert "Bakımdaki Saha".encode() not in liste_cevap.data


def test_rezervasyonsuz_saha_silinebilir_rezervasyonlu_silinemez(client):
    uye_id = _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    bos_id = _saha_ekle("Boş Saha", 2200)
    dolu_id = _saha_ekle("Dolu Saha", 3100)
    _rezervasyon_ekle(dolu_id, uye_id, gun_sonra=1, saat="18:00")

    sil_bos = client.post(f"/admin/sahalar/{bos_id}/sil", follow_redirects=True)
    assert sil_bos.status_code == 200
    assert "kalıcı olarak silindi".encode() in sil_bos.data

    sil_dolu = client.post(f"/admin/sahalar/{dolu_id}/sil", follow_redirects=True)
    assert sil_dolu.status_code == 200
    assert "rezervasyon bulunduğu için silinemez".encode() in sil_dolu.data

    db = baglanti_al()
    assert db.execute("SELECT id FROM sahalar WHERE id = ?", (bos_id,)).fetchone() is None
    assert db.execute("SELECT id FROM sahalar WHERE id = ?", (dolu_id,)).fetchone() is not None


def test_admin_kullaniciyi_yonetici_yapabilir_ve_geri_alabilir(client):
    _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    db = baglanti_al()
    uye_id = db.execute(
        "INSERT INTO kullanicilar (ad_soyad, email, sifre_hash, rol, email_dogrulandi) VALUES (?, ?, ?, 'kullanici', 1)",
        ("Normal Üye", "normal@ornek.com", generate_password_hash("sifre123")),
    ).lastrowid
    db.commit()

    yap = client.post(f"/admin/kullanici/{uye_id}/rol", follow_redirects=True)
    assert yap.status_code == 200
    assert "Kullanıcı yönetici yapıldı".encode() in yap.data
    assert db.execute("SELECT rol FROM kullanicilar WHERE id = ?", (uye_id,)).fetchone()["rol"] == "admin"

    geri_al = client.post(f"/admin/kullanici/{uye_id}/rol", follow_redirects=True)
    assert geri_al.status_code == 200
    assert "Kullanıcı üye yapıldı".encode() in geri_al.data
    assert db.execute("SELECT rol FROM kullanicilar WHERE id = ?", (uye_id,)).fetchone()["rol"] == "kullanici"


def test_admin_kendi_rolunu_degistiremez(client):
    admin_id = _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    cevap = client.post(f"/admin/kullanici/{admin_id}/rol", follow_redirects=True)
    assert cevap.status_code == 200
    assert "Kendi yönetici rolünüzü değiştiremezsiniz".encode() in cevap.data
    assert baglanti_al().execute("SELECT rol FROM kullanicilar WHERE id = ?", (admin_id,)).fetchone()["rol"] == "admin"


def test_normal_kullanici_rol_degistiremez(client):
    uye_id = _kullanici_olustur_ve_giris(client, "uye@ornek.com", rol="kullanici")
    cevap = client.post(f"/admin/kullanici/{uye_id}/rol", follow_redirects=False)
    assert cevap.status_code == 302
    assert cevap.headers["Location"].endswith("/")
