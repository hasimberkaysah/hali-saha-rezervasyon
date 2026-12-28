from datetime import datetime, timedelta, timezone

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from mail import kod_uret, mail_gonder
from models import Kullanici, db

auth_bp = Blueprint("auth", __name__)

SIFIRLAMA_SURESI_DAKIKA = 15


def _simdi_utc():
    """SQLite ile uyumlu (tzinfo olmayan) güncel UTC zamanını döndürür."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _kayit_formu_dogrula(form_verisi, sifre, sifre_tekrar):
    """Kayıt formundaki temel alanları ve şifre kurallarını doğrular."""
    ad_soyad = form_verisi["ad_soyad"]
    email = form_verisi["email"]

    if not ad_soyad or not email or not sifre or not sifre_tekrar:
        return "Lütfen zorunlu alanların tamamını doldurun."
    if "@" not in email or "." not in email.split("@")[-1]:
        return "Lütfen geçerli bir e-posta adresi girin."
    if len(sifre) < 6:
        return "Şifre en az 6 karakter olmalıdır."
    if sifre != sifre_tekrar:
        return "Girilen şifreler birbiriyle uyuşmuyor."
    return None


def _sifre_sifirlama_dogrula(kullanici, kod, yeni_sifre, yeni_sifre_tekrar):
    """Şifre sıfırlama kodu, süresi ve yeni şifre kurallarını doğrular."""
    if not kod or not yeni_sifre or not yeni_sifre_tekrar:
        return "Lütfen tüm alanları doldurun."
    if len(yeni_sifre) < 6:
        return "Yeni şifre en az 6 karakter olmalıdır."
    if yeni_sifre != yeni_sifre_tekrar:
        return "Yeni şifreler birbiriyle uyuşmuyor."
    if kullanici is None or kullanici.sifre_sifirlama_kodu != kod:
        return "E-posta adresi veya sıfırlama kodu hatalı."
    if kullanici.sifre_sifirlama_bitis is None or _simdi_utc() > kullanici.sifre_sifirlama_bitis:
        return "Sıfırlama kodunun süresi dolmuş. Lütfen yeni kod isteyin."
    return None


@auth_bp.route("/kayit", methods=["GET", "POST"])
def kayit():
    """Yeni kullanıcı kaydeder ve 6 haneli doğrulama kodu gönderir."""
    if session.get("kullanici_id"):
        return redirect(url_for("index"))

    if request.method == "POST":
        form_verisi = {
            "ad_soyad": request.form.get("ad_soyad", "").strip(),
            "email": request.form.get("email", "").strip().lower(),
            "telefon": request.form.get("telefon", "").strip(),
        }
        sifre = request.form.get("sifre", "")
        sifre_tekrar = request.form.get("sifre_tekrar", "")

        hata = _kayit_formu_dogrula(form_verisi, sifre, sifre_tekrar)
        if hata:
            flash(hata, "error")
            return render_template("kayit.html", form_verisi=form_verisi)

        if Kullanici.query.filter_by(email=form_verisi["email"]).first():
            flash("Bu e-posta adresi ile zaten bir hesap kayıtlı.", "error")
            return render_template("kayit.html", form_verisi=form_verisi)

        kod = kod_uret()
        yeni_kullanici = Kullanici(
            ad_soyad=form_verisi["ad_soyad"],
            email=form_verisi["email"],
            telefon=form_verisi["telefon"] or None,
            email_dogrulandi=False,
            dogrulama_kodu=kod,
        )
        yeni_kullanici.sifre_ayarla(sifre)

        db.session.add(yeni_kullanici)
        db.session.commit()

        mail_gonder(
            yeni_kullanici.email,
            "Halı Saha Rezervasyon - E-posta Doğrulama",
            f"Merhaba {yeni_kullanici.ad_soyad},\n\n"
            f"Hesabınızı doğrulamak için 6 haneli kodunuz: {kod}",
        )

        flash("Kayıt oluşturuldu. E-postanıza gönderilen 6 haneli kodu girin.", "success")
        return redirect(url_for("auth.dogrula", email=yeni_kullanici.email))

    return render_template("kayit.html", form_verisi={})


@auth_bp.route("/dogrula", methods=["GET", "POST"])
def dogrula():
    """Kayıt sonrası 6 haneli e-posta doğrulama kodunu kontrol eder."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        kod = request.form.get("kod", "").strip()

        if not email or not kod:
            flash("E-posta ve doğrulama kodu boş bırakılamaz.", "error")
            return render_template("dogrula.html", email=email)

        kullanici = Kullanici.query.filter_by(email=email).first()
        if kullanici is None or kullanici.dogrulama_kodu != kod:
            flash("E-posta adresi veya doğrulama kodu hatalı.", "error")
            return render_template("dogrula.html", email=email)

        kullanici.email_dogrulandi = True
        kullanici.dogrulama_kodu = None
        db.session.commit()

        flash("E-posta adresiniz doğrulandı. Şimdi giriş yapabilirsiniz.", "success")
        return redirect(url_for("auth.giris"))

    email = request.args.get("email", "").strip().lower()
    return render_template("dogrula.html", email=email)


@auth_bp.post("/dogrula/tekrar")
def dogrulama_tekrar_gonder():
    """Doğrulanmamış hesap için yeni 6 haneli doğrulama kodu üretip gönderir."""
    email = request.form.get("email", "").strip().lower()
    if not email:
        flash("Lütfen e-posta adresinizi girin.", "error")
        return redirect(url_for("auth.dogrula"))

    kullanici = Kullanici.query.filter_by(email=email).first()
    if kullanici is not None and not kullanici.email_dogrulandi:
        kod = kod_uret()
        kullanici.dogrulama_kodu = kod
        db.session.commit()
        mail_gonder(
            kullanici.email,
            "Halı Saha Rezervasyon - Yeni Doğrulama Kodu",
            f"Hesabınızı doğrulamak için yeni 6 haneli kodunuz: {kod}",
        )

    flash("Eğer doğrulanmamış bir hesabınız varsa yeni kod gönderildi.", "info")
    return redirect(url_for("auth.dogrula", email=email))


@auth_bp.route("/giris", methods=["GET", "POST"])
def giris():
    """Doğrulanmış kullanıcının oturum açmasını sağlar."""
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

        if not kullanici.email_dogrulandi:
            flash("Giriş yapmadan önce e-posta adresinizi doğrulamalısınız.", "error")
            return redirect(url_for("auth.dogrula", email=email))

        session["kullanici_id"] = kullanici.id
        session["kullanici_ad"] = kullanici.ad_soyad
        session["kullanici_rol"] = kullanici.rol

        flash(f"Hoş geldiniz, {kullanici.ad_soyad}!", "success")
        return redirect(url_for("index"))

    return render_template("giris.html", email="")


@auth_bp.route("/sifremi-unuttum", methods=["GET", "POST"])
def sifremi_unuttum():
    """Şifresini unutan kullanıcıya 15 dakika geçerli 6 haneli sıfırlama kodu gönderir."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if not email:
            flash("Lütfen e-posta adresinizi girin.", "error")
            return render_template("sifremi_unuttum.html", email=email)

        kullanici = Kullanici.query.filter_by(email=email).first()
        if kullanici is not None and kullanici.email_dogrulandi:
            kod = kod_uret()
            kullanici.sifre_sifirlama_kodu = kod
            kullanici.sifre_sifirlama_bitis = _simdi_utc() + timedelta(
                minutes=SIFIRLAMA_SURESI_DAKIKA
            )
            db.session.commit()

            mail_gonder(
                kullanici.email,
                "Halı Saha Rezervasyon - Şifre Sıfırlama Kodu",
                f"Şifrenizi sıfırlamak için 6 haneli kodunuz: {kod}\n"
                f"Bu kod {SIFIRLAMA_SURESI_DAKIKA} dakika geçerlidir.",
            )

        flash(
            "Eğer bu e-posta adresi sistemde kayıtlıysa şifre sıfırlama kodu gönderildi.",
            "info",
        )
        return redirect(url_for("auth.sifre_sifirla", email=email))

    return render_template("sifremi_unuttum.html", email="")


@auth_bp.route("/sifre-sifirla", methods=["GET", "POST"])
def sifre_sifirla():
    """6 haneli sıfırlama kodunu doğrulayıp yeni şifreyi kaydeder."""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        kod = request.form.get("kod", "").strip()
        yeni_sifre = request.form.get("yeni_sifre", "")
        yeni_sifre_tekrar = request.form.get("yeni_sifre_tekrar", "")

        kullanici = Kullanici.query.filter_by(email=email).first()
        hata = _sifre_sifirlama_dogrula(kullanici, kod, yeni_sifre, yeni_sifre_tekrar)
        if hata:
            flash(hata, "error")
            return render_template("sifre_sifirla.html", email=email)

        kullanici.sifre_ayarla(yeni_sifre)
        kullanici.sifre_sifirlama_kodu = None
        kullanici.sifre_sifirlama_bitis = None
        db.session.commit()

        flash("Şifreniz başarıyla sıfırlandı. Yeni şifrenizle giriş yapabilirsiniz.", "success")
        return redirect(url_for("auth.giris"))

    email = request.args.get("email", "").strip().lower()
    return render_template("sifre_sifirla.html", email=email)


@auth_bp.route("/cikis")
def cikis():
    """Kullanıcı oturumunu kapatır."""
    session.clear()
    flash("Oturumunuz kapatıldı.", "info")
    return redirect(url_for("auth.giris"))
