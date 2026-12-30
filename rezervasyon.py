from datetime import date, datetime, time

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError

from models import Rezervasyon, Saha, db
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
    kayitlar = Rezervasyon.query.filter(
        Rezervasyon.saha_id == saha_id,
        Rezervasyon.tarih == tarih,
        Rezervasyon.durum != "iptal",
    ).all()
    return {kayit.saat for kayit in kayitlar}


@rezervasyon_bp.route("/rezervasyon/<int:saha_id>", methods=["GET", "POST"])
@giris_gerekli
def rezervasyon_yap(saha_id):
    saha = db.session.get(Saha, saha_id)
    if saha is None or not saha.aktif:
        flash("Aradığınız saha bulunamadı.", "error")
        return redirect(url_for("sahalari_listele"))

    bugun = date.today()

    if request.method == "POST":
        tarih = tarih_coz(request.form.get("tarih"))
        saat = saat_coz(request.form.get("saat"))

        if tarih is None or saat is None:
            flash("Lütfen geçerli bir tarih ve saat seçin.", "error")
            return redirect(url_for("rezervasyon.rezervasyon_yap", saha_id=saha.id))

        if tarih < bugun or (tarih == bugun and saat <= datetime.now().time()):
            flash("Geçmiş bir tarih veya saate rezervasyon yapılamaz.", "error")
            return redirect(url_for("rezervasyon.rezervasyon_yap", saha_id=saha.id))

        if saat in dolu_saatler(saha.id, tarih):
            flash("Seçtiğiniz saat dolu, lütfen başka bir saat seçin.", "error")
            return redirect(
                url_for("rezervasyon.rezervasyon_yap", saha_id=saha.id, tarih=tarih.isoformat())
            )

        yeni = Rezervasyon(
            kullanici_id=session["kullanici_id"],
            saha_id=saha.id,
            tarih=tarih,
            saat=saat,
        )
        db.session.add(yeni)

        try:
            db.session.commit()
        except IntegrityError:  # İki kişi aynı anda aynı saati almaya çalışırsa veritabanı engeller
            db.session.rollback()  # hata olan işlem geri döndü
            flash("Bu saat az önce başkası tarafından alındı.", "error")
            return redirect(
                url_for("rezervasyon.rezervasyon_yap", saha_id=saha.id, tarih=tarih.isoformat())
            )

        flash(
            f"Rezervasyonunuz oluşturuldu: {tarih.strftime('%d.%m.%Y')} {saat.strftime('%H:%M')}",
            "success",
        )
        return redirect(
            url_for("rezervasyon.rezervasyon_yap", saha_id=saha.id, tarih=tarih.isoformat())
        )

    tarih = tarih_coz(request.args.get("tarih"))
    if tarih is not None and tarih < bugun:
        tarih = None  # geçmiş tarih seçilemez

    saatler = []
    if tarih is not None:
        dolu = dolu_saatler(saha.id, tarih)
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
    kayitlar = (
        Rezervasyon.query.filter_by(kullanici_id=session["kullanici_id"])
        .order_by(Rezervasyon.tarih.desc(), Rezervasyon.saat.desc())
        .all()
    )
    return render_template("rezervasyonlarim.html", rezervasyonlar=kayitlar, bugun=date.today())


@rezervasyon_bp.route("/rezervasyon/<int:rezervasyon_id>/iptal", methods=["POST"])
@giris_gerekli
def rezervasyon_iptal(rezervasyon_id):
    kayit = db.session.get(Rezervasyon, rezervasyon_id)

    if kayit is None or kayit.kullanici_id != session["kullanici_id"]:
        flash("Rezervasyon bulunumadı.", "error")
        return redirect(url_for("rezervasyon.rezervasyonlarim"))

    if kayit == "iptal":
        flash("Bu rezervasyon iptal edilmiş.", "error")
        return redirect(url_for("rezervasyon.rezervasyonlarim"))

    if kayit.tarih < date.today():
        flash("Bu rezervasyonun tarihi geçtiği için iptal edilemez.", "error")
        return redirect(url_for("rezervasyon.rezervasyonlarim"))

    kayit.durum = "iptal"
    db.session.commit()
    flash("Rezervasyonunuz iptal edildi.", "success")
    return redirect(url_for("rezervasyon.rezervasyonlarim"))
