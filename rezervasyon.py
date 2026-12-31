import sqlite3
from db import baglanti_al
from datetime import date, datetime, time

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from yetki import giris_gerekli

rezervasyon_bp = Blueprint("rezervasyon", __name__)

SAATLER = [time(saat, 0) for saat in range(10, 24)]  # 10-23 arası her rezervasyon 1 saat


def tarih_coz(metin):
    try:
        return datetime.strptime(metin, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def saat_coz(metin):
    try:
        saat = datetime.strptime(metin, "%H:%M").time()
    except (TypeError, ValueError):
        return None
    return saat if saat in SAATLER else None


def dolu_saatler(saha_id, tarih):
    satirlar = baglanti_al().execute("SELECT saat FROM rezervasyonlar WHERE saha_id = ? AND tarih = ? AND durum != 'iptal' " ,(saha_id , tarih.isoformat()),
                                     ).fetchall()
    return {datetime.strptime(satir["saat"],"%H:%M").time() for satir in satirlar}


@rezervasyon_bp.route("/rezervasyon/<int:saha_id>", methods=["GET", "POST"])
@giris_gerekli
def rezervasyon_yap(saha_id):
    db = baglanti_al()
    saha = db.execute("SELECT * FROM sahalar WHERE id = ? ",(saha_id,)).fetchone()
    if saha is None or not saha["aktif"]:
        flash("Aradığınız saha bulunamadı.", "error")
        return redirect(url_for("sahalari_listele"))

    bugun = date.today()

    if request.method == "POST":
        tarih = tarih_coz(request.form.get("tarih"))
        saat = saat_coz(request.form.get("saat"))

        if tarih is None or saat is None:
            flash("Lütfen geçerli bir tarih ve saat seçin.", "error")
            return redirect(url_for("rezervasyon.rezervasyon_yap", saha_id=saha["id"]))

        if tarih < bugun or (tarih == bugun and saat <= datetime.now().time()):
            flash("Geçmiş bir tarih veya saate rezervasyon yapılamaz.", "error")
            return redirect(url_for("rezervasyon.rezervasyon_yap", saha_id=saha["id"]))

        if saat in dolu_saatler(saha["id"], tarih):
            flash("Seçtiğiniz saat dolu, lütfen başka bir saat seçin.", "error")
            return redirect(url_for("rezervasyon.rezervasyon_yap", saha_id=saha["id"], tarih=tarih.isoformat()))


        try:
            db.execute("INSERT INTO rezervasyonlar (kullanici_id , saha_id , tarih , saat ) VALUES (?,?,?,?)",
                       (session["kullanici_id"], saha["id"], tarih.isoformat(),saat.strftime("%H:%M")),)
            db.commit()
        except sqlite3.IntegrityError:  # İki kişi aynı anda aynı saati almaya çalışırsa veritabanı engeller
            db.rollback() # hata olan işlem geri döndü
            flash("Bu saat az önce başkası tarafından alındı.", "error")
            return redirect(url_for("rezervasyon.rezervasyon_yap", saha_id=saha["id"], tarih=tarih.isoformat()))
            
        flash(f"Rezervasyonunuz oluşturuldu: {tarih.strftime('%d.%m.%Y')} {saat.strftime('%H:%M')}", "success")
        return redirect(url_for("rezervasyon.rezervasyon_yap", saha_id=saha["id"], tarih=tarih.isoformat()))

    tarih = tarih_coz(request.args.get("tarih"))
    if tarih is not None and tarih < bugun:
        tarih = None  # geçmiş tarih seçilemez

    saatler = []
    if tarih is not None:
        dolu = dolu_saatler(saha["id"], tarih)
        simdi = datetime.now().time()
        for saat in SAATLER:
            if saat in dolu:
                durum = "dolu"
            elif tarih == bugun and saat <= simdi:
                durum = "gecmis"
            else:
                durum = "bos"
            saatler.append({"deger": saat.strftime("%H:%M"), "durum": durum})

    return render_template(
        "rezervasyon.html",
        saha=saha,
        tarih=tarih,
        bugun=bugun.isoformat(),
        saatler=saatler,
    )

@rezervasyon_bp.route("/rezervasyonlarim")
@giris_gerekli
def rezervasyonlarim():
    satirlar = baglanti_al().execute(
        """
        SELECT r.id , r.tarih , r.saat , r.durum , s.ad AS saha_ad FROM rezervasyonlar r
        JOIN sahalar s ON s.id = r.saha_id WHERE r.kullanici_id = ? ORDER BY r.tarih DESC , r.saat DESC

        """ ,
        (session["kullanici_id"],),
    ).fetchall()


    # Şablon tarih ve saat nesneleriyle çalıştığı için yazıları geri çeviriyoruz
    kayitlar = [
        {
            "id": satir["id"],
            "saha":{"ad": satir["saha_ad"]},
            "tarih":date.fromisoformat(satir["tarih"]),
            "saat":datetime.strptime(satir["saat"] , "%H:%M").time(),
            "durum": satir["durum"],
        }
        for satir in satirlar
    ]


    return render_template("rezervasyonlarim.html", rezervasyonlar = kayitlar, bugun = date.today())

@rezervasyon_bp.route("/rezervasyon/<int:rezervasyon_id>/iptal", methods = ["POST"])
@giris_gerekli
def rezervasyon_iptal(rezervasyon_id):
    db = baglanti_al()
    kayit = db.execute("SELECT * FROM rezervasyonlar WHERE id = ?",(rezervasyon_id,)).fetchone()

    if kayit is None or kayit["kullanici_id"]!= session["kullanici_id"]:
        flash("Rezervasyon bulunumadı.","error")
        return redirect(url_for("rezervasyon.rezervasyonlarim"))

    if kayit["durum"] == "iptal":
        flash("Bu rezervasyon iptal edilmiş.","error")
        return redirect(url_for("rezervasyon.rezervasyonlarim"))

    if date.fromisoformat(kayit["tarih"]) < date.today():
        flash("Bu rezervasyonun tarihi geçtiği için iptal edilemez.","error")
        return redirect(url_for("rezervasyon.rezervasyonlarim"))

    db.execute("UPDATE rezervasyonlar SET durum = 'iptal' WHERE id = ?", (rezervasyon_id,))
    db.commit()
    flash("Rezervasyonunuz iptal edildi.","success")
    return redirect(url_for("rezervasyon.rezervasyonlarim"))
