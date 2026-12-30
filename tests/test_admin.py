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

    with app.app_context():
        saha = Saha.query.filter_by(ad="Yeni Kapalı Saha").first()
        assert saha is not None
        assert saha.saatlik_fiyat == 3400
        assert saha.aktif is True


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
    with app.app_context():
        saha = Saha(ad="Eski Ad", saatlik_fiyat=2000, aciklama="Eski")
        db.session.add(saha)
        db.session.commit()
        saha_id = saha.id

    cevap = client.post(
        f"/admin/sahalar/{saha_id}/duzenle",
        data={"ad": "Güncel Saha", "saatlik_fiyat": "2750", "aciklama": "Yenilendi"},
        follow_redirects=True,
    )
    assert cevap.status_code == 200
    assert "Saha bilgileri güncellendi".encode() in cevap.data

    with app.app_context():
        guncel = db.session.get(Saha, saha_id)
        assert guncel.ad == "Güncel Saha"
        assert guncel.saatlik_fiyat == 2750


def test_admin_sahayi_pasife_alinca_listede_gorunmez(client):
    _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    with app.app_context():
        saha = Saha(ad="Bakımdaki Saha", saatlik_fiyat=2800, aktif=True)
        db.session.add(saha)
        db.session.commit()
        saha_id = saha.id

    cevap = client.post(f"/admin/sahalar/{saha_id}/durum", follow_redirects=True)
    assert cevap.status_code == 200
    assert "Saha pasife alındı".encode() in cevap.data

    liste_cevap = client.get("/sahalar")
    assert "Bakımdaki Saha".encode() not in liste_cevap.data


def test_rezervasyonsuz_saha_silinebilir_rezervasyonlu_silinemez(client):
    uye_id = _kullanici_olustur_ve_giris(client, "admin@ornek.com", rol="admin")
    with app.app_context():
        bos_saha = Saha(ad="Boş Saha", saatlik_fiyat=2200)
        dolu_saha = Saha(ad="Dolu Saha", saatlik_fiyat=3100)
        db.session.add_all([bos_saha, dolu_saha])
        db.session.commit()
        bos_id = bos_saha.id
        dolu_id = dolu_saha.id

        db.session.add(
            Rezervasyon(
                saha_id=dolu_id,
                kullanici_id=uye_id,
                tarih=date.today() + timedelta(days=1),
                saat=time(18, 0),
            )
        )
        db.session.commit()

    sil_bos = client.post(f"/admin/sahalar/{bos_id}/sil", follow_redirects=True)
    assert sil_bos.status_code == 200
    assert "kalıcı olarak silindi".encode() in sil_bos.data

    sil_dolu = client.post(f"/admin/sahalar/{dolu_id}/sil", follow_redirects=True)
    assert sil_dolu.status_code == 200
    assert "rezervasyon bulunduğu için silinemez".encode() in sil_dolu.data

    with app.app_context():
        assert db.session.get(Saha, bos_id) is None
        assert db.session.get(Saha, dolu_id) is not None
