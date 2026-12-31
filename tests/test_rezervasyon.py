import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from datetime import date, time

import pytest

from app import app
from models import Kullanici, Rezervasyon, Saha, db
from rezervasyon import SAATLER, dolu_saatler, saat_coz, tarih_coz


@pytest.fixture
def temiz_db():
    """Her testten önce boş tablolar oluşturur ve sonra siler"""
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield
        db.session.remove()
        db.drop_all()


def kullanici_ve_saha(saha_adi="Saha 1"):
    k = Kullanici(ad_soyad="Test", email=f"{saha_adi}@test.com", sifre_hash="x")
    s = Saha(ad=saha_adi, saatlik_fiyat=1000)
    db.session.add_all([k, s])
    db.session.commit()
    return k, s


def rezervasyon_ekle(k, s, tarih, saat=time(20, 0), durum="onaylandi"):
    r = Rezervasyon(kullanici_id=k.id, saha_id=s.id, tarih=tarih, saat=saat, durum=durum)
    db.session.add(r)
    db.session.commit()
    return r


def giris_yapmis_istemci(kullanici_id):
    istemci = app.test_client()
    with istemci.session_transaction() as oturum:
        oturum["kullanici_id"] = kullanici_id
        oturum["kullanici_ad"] = "Test"
        oturum["kullanici_rol"] = "kullanici"
    return istemci


@pytest.fixture
def hazir(temiz_db):
    """Giriş yapmış istemici , kullanıcı ve saha"""
    k, s = kullanici_ve_saha()
    return giris_yapmis_istemci(k.id), k, s


@pytest.mark.parametrize(
    "metin , beklenen",
    [
        ("2026-12-30", date(2026, 12, 30)),
        ("30-12-2026", None),
        ("abc", None),
        ("2026-13-45", None),
        ("", None),
        (None, None),
    ],
)
def test_tarih_coz(metin, beklenen):
    assert tarih_coz(metin) == beklenen


def test_saatler_araligi():
    assert SAATLER[0] == time(10, 0)
    assert SAATLER[-1] == time(23, 0)
    assert len(SAATLER) == 14


@pytest.mark.parametrize(
    "metin,beklenen",
    [
        ("10:00", time(10, 0)),
        ("23:00", time(23, 0)),
        ("20:00", time(20, 0)),
        ("09:00", None),
        ("03:00", None),
        ("00:00", None),
        ("20:30", None),
        ("25:61", None),
        ("abcd", None),
        ("", None),
        (None, None),
    ],
)
def test_saat_coz(metin, beklenen):
    assert saat_coz(metin) == beklenen


def test_dolu_saatler_bos_gun(temiz_db):
    _k, s = kullanici_ve_saha()
    assert dolu_saatler(s.id, date(2026, 12, 30)) == set()


def test_dolu_saatler_rezervasyon_varsa_doner(temiz_db):
    k, s = kullanici_ve_saha()
    tarih = date(2026, 12, 30)
    db.session.add(Rezervasyon(kullanici_id=k.id, saha_id=s.id, tarih=tarih, saat=time(20, 0)))
    db.session.commit()
    assert dolu_saatler(s.id, tarih) == {time(20, 0)}


def test_dolu_saatler_iptal_edilen_sayilmaz(temiz_db):
    k, s = kullanici_ve_saha()
    tarih = date(2026, 12, 30)
    db.session.add(
        Rezervasyon(kullanici_id=k.id, saha_id=s.id, tarih=tarih, saat=time(20, 0), durum="iptal")
    )
    db.session.commit()
    assert dolu_saatler(s.id, tarih) == set()


def test_dolu_saatler_baska_saatleri_etkilemez(temiz_db):
    k, s = kullanici_ve_saha()
    db.session.add(
        Rezervasyon(kullanici_id=k.id, saha_id=s.id, tarih=date(2026, 12, 30), saat=time(20, 0))
    )
    db.session.commit()
    assert dolu_saatler(s.id, date(2026, 12, 31)) == set()


def test_dolu_saatler_baska_sahayi_etkilemez(temiz_db):
    k, s1 = kullanici_ve_saha("Saha 1")
    s2 = Saha(ad="Saha 2", saatlik_fiyat=1000)
    db.session.add(s2)
    db.session.commit()
    tarih = date(2026, 12, 30)
    db.session.add(Rezervasyon(kullanici_id=k.id, saha_id=s1.id, tarih=tarih, saat=time(20, 0)))
    db.session.commit()
    assert dolu_saatler(s2.id, tarih) == set()


def test_rezervasyon_sayfasi_acilir(hazir):
    istemci, _k, s = hazir

    cevap = istemci.get(f"/rezervasyon/{s.id}")

    assert cevap.status_code == 200


def test_dolu_saat_sayfada_gorunur(hazir):
    istemci, _k, s = hazir
    istemci.post(f"/rezervasyon/{s.id}", data={"tarih": "2045-12-12", "saat": "20:00"})

    cevap = istemci.get(f"/rezervasyon/{s.id}?tarih=2045-12-12")
    assert "dolu" in cevap.get_data(as_text=True)


def test_rezervasyon_yapilir(hazir):
    istemci, _k, s = hazir
    istemci.post(f"/rezervasyon/{s.id}", data={"tarih": "2045-12-12", "saat": "20:00"})

    assert Rezervasyon.query.count() == 1


def test_gecmis_tarihe_rezervasyon_yapilmaz(hazir):
    istemci, _k, s = hazir
    veri = {"tarih": "2006-05-06", "saat": "20:00"}

    istemci.post(f"/rezervasyon/{s.id}", data=veri)

    assert Rezervasyon.query.count() == 0


def test_ayni_saat_iki_kez_alinamaz(hazir):
    istemci, _k, s = hazir
    veri = {"tarih": "2045-12-12", "saat": "20:00"}

    istemci.post(f"/rezervasyon/{s.id}", data=veri)
    istemci.post(f"/rezervasyon/{s.id}", data=veri)

    assert Rezervasyon.query.count() == 1


def test_gecersiz_saate_rezervasyon_yapilamaz(hazir):
    istemci, _k, s = hazir
    veri = {"tarih": "2045-12-12", "saat": "05:00"}

    istemci.post(f"/rezervasyon/{s.id}", data=veri)

    assert Rezervasyon.query.count() == 0


def test_kendi_rezervasyonunu_iptal_eder(hazir):
    istemci, k, s = hazir
    r = rezervasyon_ekle(k, s, date(2045, 12, 12))

    istemci.post(f"/rezervasyon/{r.id}/iptal")

    assert db.session.get(Rezervasyon, r.id).durum == "iptal"


def test_baskasinin_rezervasyonu_iptal_edilemez(hazir):
    istemci, _k, s = hazir

    deneme_kullanici = Kullanici(ad_soyad="deneme", email="deneme@test.com", sifre_hash="x")
    db.session.add(deneme_kullanici)
    db.session.commit()
    r = rezervasyon_ekle(deneme_kullanici, s, date(2045, 12, 12))

    istemci.post(f"/rezervasyon/{r.id}/iptal")

    assert db.session.get(Rezervasyon, r.id).durum == "onaylandi"


def test_gecmis_rezervasyon_iptal_edilemez(hazir):
    istemci, k, s = hazir
    r = rezervasyon_ekle(k, s, date(2006, 5, 6))

    istemci.post(f"/rezervasyon/{r.id}/iptal")

    assert db.session.get(Rezervasyon, r.id).durum == "onaylandi"


def test_rezervasyonlarim_sadece_kendi_kayitlarini_gosterir(hazir):
    istemci, k, s = hazir

    deneme_kullanici = Kullanici(ad_soyad="deneme", email="deneme@test.com", sifre_hash="x")
    db.session.add(deneme_kullanici)
    db.session.commit()
    rezervasyon_ekle(deneme_kullanici, s, date(2045, 12, 12), saat=time(21, 0))
    rezervasyon_ekle(k, s, date(2045, 12, 12), saat=time(20, 0))

    html = istemci.get("/rezervasyonlarim").get_data(as_text=True)

    assert "20:00" in html
    assert "21:00" not in html
