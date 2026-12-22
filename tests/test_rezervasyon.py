import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from datetime import date,time
from app import app
from models import db,Kullanici,Rezervasyon,Saha
from  rezervasyon import tarih_coz,SAATLER,saat_coz,dolu_saatler

@pytest.fixture
def temiz_db():
    """Her testten önce boş tablolar oluşturur ve sonra siler"""
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield
        db.session.remove()
        db.drop_all()

def kullanici_ve_saha(saha_adi = "Saha 1"):
    k = Kullanici(ad_soyad = "Test" , email = f"{saha_adi}@test.com" , sifre_hash="x")
    s = Saha(ad = saha_adi , saatlik_fiyat = 1000)
    db.session.add_all([k,s])
    db.session.commit()
    return k,s




def test_tarih_coz_gecerli_tarih():
    assert tarih_coz("2026-12-21") == date(2026,12,21)

def test_tarih_coz_gecersiz_tarih():
    assert tarih_coz("abcd") is None
    assert tarih_coz("21-12-2026") is None
    assert tarih_coz("2026-13-45") is None

def test_tarih_coz_bos():
    assert tarih_coz("") is None

def test_tarih_coz_none():
    assert tarih_coz(None) is None

def test_saatler_araligi():
    assert SAATLER[0] == time(10,0)
    assert SAATLER[-1] == time(23,0)
    assert len(SAATLER) == 14

def test_saat_coz_gecerli_saat():
    assert saat_coz("20:00") == time(20,0)

def test_saat_coz_gecersiz_saat():
    assert saat_coz("abcd") is None
    assert saat_coz("25:62") is None
    assert saat_coz("59:23") is None

def test_saat_coz_bos():
    assert saat_coz("") is None

def test_saat_coz_none():
    assert saat_coz(None) is None

def test_saat_coz_calisma_saati_disinda():
    assert saat_coz("03:00") is None
    assert saat_coz("09:00") is None

def test_saat_coz_tam_saat_degil():
    assert saat_coz("20:30") is None

def test_saat_coz_sinir_saatleri():
    assert saat_coz("23:00") == time(23,0)
    assert saat_coz("10:00") == time(10,0)
    assert saat_coz("00:00") is None 



def test_dolu_saatler_bos_gun(temiz_db):
    k , s = kullanici_ve_saha()
    assert dolu_saatler(s.id,date(2026,12,30)) == set()

def test_dolu_saatler_rezervasyon_varsa_doner(temiz_db):
    k , s = kullanici_ve_saha()
    tarih = date(2026,12,30)
    db.session.add(Rezervasyon(kullanici_id = k.id , saha_id = s.id , tarih = tarih , saat = time(20,0)))
    db.session.commit()
    assert dolu_saatler(s.id , tarih) == {time(20,0)}

def test_dolu_saatler_iptal_edilen_sayilmaz(temiz_db):
    k , s = kullanici_ve_saha()
    tarih = date(2026,12,30)
    db.session.add(Rezervasyon(kullanici_id = k.id , saha_id = s.id , tarih = tarih , saat = time(20,0) , durum = "iptal"))
    db.session.commit()
    assert dolu_saatler(s.id , tarih) == set()

def test_dolu_saatler_baska_saatleri_etkilemez(temiz_db):
    k , s = kullanici_ve_saha()
    db.session.add(Rezervasyon(kullanici_id = k.id , saha_id = s.id , tarih = date(2026,12,30) , saat = time(20,0)))
    db.session.commit()
    assert dolu_saatler(s.id , date(2026,12,31)) == set()

def test_dolu_saatler_baska_sahayi_etkilemez(temiz_db):
    k , s1 = kullanici_ve_saha("Saha 1")
    s2 = Saha(ad = "Saha 2" , saatlik_fiyat = 1000)
    db.session.add(s2)
    db.session.commit()
    tarih = date(2026,12,30)
    db.session.add(Rezervasyon(kullanici_id = k.id , saha_id = s1.id , tarih = tarih , saat = time(20,0) ))
    db.session.commit()
    assert dolu_saatler(s2.id , tarih ) == set()

