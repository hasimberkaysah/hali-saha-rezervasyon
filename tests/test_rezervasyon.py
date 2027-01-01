from datetime import date, time

import pytest

from app import app
from db import baglanti_al
from rezervasyon import SAATLER, dolu_saatler, saat_coz, tarih_coz


def kullanici_ve_saha(saha_adi="Saha 1"):
    """Bir kullanıcıve bir saha ekler , ikisinin idsini döndürür"""
    db = baglanti_al()
    k = db.execute(
        "INSERT INTO kullanicilar (ad_soyad , email , sifre_hash , email_dogrulandi) VALUES (?,?,?,1)",
        ("Test", f"{saha_adi}@test.com", "x"),
    ).lastrowid
    s = db.execute(
        "INSERT INTO sahalar (ad,saatlik_fiyat) VALUES (?,?)",
        (saha_adi, 1000),
    ).lastrowid
    db.commit()
    return k, s


def rezervasyon_ekle(k, s, tarih, saat="20:00", durum="onaylandi"):
    db = baglanti_al()
    rezervasyon_id = db.execute(
        "INSERT INTO rezervasyonlar (kullanici_id , saha_id , tarih , saat , durum) VALUES (?,?,?,?,?)",
        (k, s, tarih.isoformat(), saat, durum),
    ).lastrowid
    db.commit()
    return rezervasyon_id


def rezervasyon_sayisi():
    return baglanti_al().execute("SELECT COUNT(*) FROM rezervasyonlar").fetchone()[0]


def durum_oku(rezervasyon_id):
    satir = baglanti_al().execute("SELECT durum FROM rezervasyonlar WHERE id = ?", (rezervasyon_id,)).fetchone()
    return satir["durum"]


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
    return giris_yapmis_istemci(k), k, s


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
    k, s = kullanici_ve_saha()
    assert dolu_saatler(s, date(2026, 12, 30)) == set()


def test_dolu_saatler_rezervasyon_varsa_doner(temiz_db):
    k, s = kullanici_ve_saha()
    rezervasyon_ekle(k, s, date(2026, 12, 30))
    assert dolu_saatler(s, date(2026, 12, 30)) == {time(20, 0)}


def test_dolu_saatler_iptal_edilen_sayilmaz(temiz_db):
    k, s = kullanici_ve_saha()
    rezervasyon_ekle(k, s, date(2026, 12, 30), durum="iptal")
    assert dolu_saatler(s, date(2026, 12, 30)) == set()


def test_dolu_saatler_baska_tarihi_etkilemez(temiz_db):
    k, s = kullanici_ve_saha()
    rezervasyon_ekle(k, s, date(2026, 12, 30))
    assert dolu_saatler(s, date(2026, 12, 31)) == set()


def test_dolu_saatler_baska_sahayi_etkilemez(temiz_db):
    k, s1 = kullanici_ve_saha("Saha 1")
    s2 = baglanti_al().execute("INSERT INTO sahalar (ad,saatlik_fiyat) VALUES ('Saha 2' , 1000)").lastrowid
    baglanti_al().commit()
    rezervasyon_ekle(k, s1, date(2026, 12, 30))
    assert dolu_saatler(s2, date(2026, 12, 30)) == set()


def test_rezervasyon_sayfasi_acilir(hazir):
    istemci, k, s = hazir

    cevap = istemci.get(f"/rezervasyon/{s}")

    assert cevap.status_code == 200


def test_dolu_saat_sayfada_gorunur(hazir):
    istemci, k, s = hazir
    istemci.post(f"/rezervasyon/{s}", data={"tarih": "2045-12-12", "saat": "20:00"})

    cevap = istemci.get(f"/rezervasyon/{s}?tarih=2045-12-12")

    assert "dolu" in cevap.get_data(as_text=True)


def test_rezervasyon_yapilir(hazir):
    istemci, k, s = hazir
    istemci.post(f"/rezervasyon/{s}", data={"tarih": "2045-12-12", "saat": "20:00"})

    assert rezervasyon_sayisi() == 1


def test_gecmis_tarihe_rezervasyon_yapilmaz(hazir):
    istemci, k, s = hazir
    veri = {"tarih": "2006-05-06", "saat": "20:00"}

    istemci.post(f"/rezervasyon/{s}", data=veri)

    assert rezervasyon_sayisi() == 0


def test_ayni_saat_iki_kez_alinamaz(hazir):
    istemci, k, s = hazir
    veri = {"tarih": "2045-12-12", "saat": "20:00"}

    istemci.post(f"/rezervasyon/{s}", data=veri)
    istemci.post(f"/rezervasyon/{s}", data=veri)

    assert rezervasyon_sayisi() == 1


def test_gecersiz_saate_rezervasyon_yapilamaz(hazir):
    istemci, k, s = hazir
    veri = {"tarih": "2045-12-12", "saat": "05:00"}

    istemci.post(f"/rezervasyon/{s}", data=veri)

    assert rezervasyon_sayisi() == 0


def test_kendi_rezervasyonunu_iptal_eder(hazir):
    istemci, k, s = hazir
    rezervasyon_id = rezervasyon_ekle(k, s, date(2045, 12, 12))

    istemci.post(f"/rezervasyon/{rezervasyon_id}/iptal")

    assert durum_oku(rezervasyon_id) == "iptal"


def test_baskasinin_rezervasyonu_iptal_edilemez(hazir):
    istemci, k, s = hazir
    baska = (
        baglanti_al()
        .execute("INSERT INTO kullanicilar (ad_soyad , email , sifre_hash) VALUES ('deneme', 'deneme@test.com','x')")
        .lastrowid
    )
    baglanti_al().commit()
    rezervasyon_id = rezervasyon_ekle(baska, s, date(2045, 12, 12))

    istemci.post(f"/rezervasyon/{rezervasyon_id}/iptal")

    assert durum_oku(rezervasyon_id) == "onaylandi"


def test_gecmis_rezervasyon_iptal_edilemez(hazir):
    istemci, k, s = hazir
    rezervasyon_id = rezervasyon_ekle(k, s, date(2006, 5, 6))

    istemci.post(f"/rezervasyon/{rezervasyon_id}/iptal")

    assert durum_oku(rezervasyon_id) == "onaylandi"


def test_rezervasyonlarim_sadece_kendi_kayitlarini_gosterir(hazir):
    istemci, k, s = hazir
    baska = (
        baglanti_al()
        .execute("INSERT INTO kullanicilar (ad_soyad , email , sifre_hash) VALUES ('deneme' , 'deneme@test.com', 'x')")
        .lastrowid
    )
    baglanti_al().commit()
    rezervasyon_ekle(baska, s, date(2045, 12, 12), saat="21:00")
    rezervasyon_ekle(k, s, date(2045, 12, 12), saat="20:00")

    html = istemci.get("/rezervasyonlarim").get_data(as_text=True)

    assert "20:00" in html
    assert "21:00" not in html
