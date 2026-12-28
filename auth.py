from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models import Kullanici, db

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/kayit", methods=["GET", "POST"])
def kayit():
    if session.get("kullanici_id"):
        return redirect(url_for("index"))

    if request.method == "POST":
        ad_soyad = request.form.get("ad_soyad", "").strip()
        email = request.form.get("email", "").strip().lower()
        telefon = request.form.get("telefon", "").strip()
        sifre = request.form.get("sifre", "")
        sifre_tekrar = request.form.get("sifre_tekrar", "")

        form_verisi = {
            "ad_soyad": ad_soyad,
            "email": email,
            "telefon": telefon,
        }

        if not ad_soyad or not email or not sifre or not sifre_tekrar:
            flash("Lütfen zorunlu alanların tamamını doldurun.", "error")
            return render_template("kayit.html", form_verisi=form_verisi)

        if "@" not in email or "." not in email.split("@")[-1]:
            flash("Lütfen geçerli bir e-posta adresi girin.", "error")
            return render_template("kayit.html", form_verisi=form_verisi)

        if len(sifre) < 6:
            flash("Şifre en az 6 karakter olmalıdır.", "error")
            return render_template("kayit.html", form_verisi=form_verisi)

        if sifre != sifre_tekrar:
            flash("Girilen şifreler birbiriyle uyuşmuyor.", "error")
            return render_template("kayit.html", form_verisi=form_verisi)

        mevcut_kullanici = Kullanici.query.filter_by(email=email).first()
        if mevcut_kullanici:
            flash("Bu e-posta adresi ile zaten bir hesap kayıtlı.", "error")
            return render_template("kayit.html", form_verisi=form_verisi)

        yeni_kullanici = Kullanici(
            ad_soyad=ad_soyad,
            email=email,
            telefon=telefon or None,
        )
        yeni_kullanici.sifre_ayarla(sifre)

        db.session.add(yeni_kullanici)
        db.session.commit()

        flash("Kayıt işlemi tamamlandı. Şimdi giriş yapabilirsiniz.", "success")
        return redirect(url_for("auth.giris"))

    return render_template("kayit.html", form_verisi={})


@auth_bp.route("/giris", methods=["GET", "POST"])
def giris():
    if session.get("kullanici_id"):
        return redirect(url_for("index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        sifre = request.form.get("sifre", "")

        if not email or not sifre:
            flash("E-posta ve şifre alanları boş bırakılamaz.", "error")
            return render_template("giris.html", email=email)

        kullanici = Kullanici.query.filter_by(email=email).first()
        if not kullanici or not kullanici.sifre_kontrol(sifre):
            flash("E-posta adresi veya şifre hatalı.", "error")
            return render_template("giris.html", email=email)

        session["kullanici_id"] = kullanici.id
        session["kullanici_ad"] = kullanici.ad_soyad
        session["kullanici_rol"] = kullanici.rol

        flash(f"Hoş geldiniz, {kullanici.ad_soyad}!", "success")
        return redirect(url_for("index"))

    return render_template("giris.html", email="")


@auth_bp.route("/cikis")
def cikis():
    session.clear()
    flash("Oturumunuz kapatıldı.", "info")
    return redirect(url_for("auth.giris"))
