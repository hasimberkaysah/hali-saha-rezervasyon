from datetime import UTC, datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from db import baglanti_al
from mail import kod_uret, mail_gonder

auth_bp = Blueprint("auth", __name__)

SIFIRLAMA_SURESI_DAKIKA = 15


def _simdi_utc():
    """SQLite ile uyumlu güncel UTC zamanını döndürür."""
    return datetime.now(UTC).replace(tzinfo=None)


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
    if kullanici is None or kullanici["sifre_sifirlama_kodu"] != kod:
        return "E-posta adresi veya sıfırlama kodu hatalı."
    bitis_metin = kullanici["sifre_sifirlama_bitis"]
    if not bitis_metin or _simdi_utc() > datetime.fromisoformat(bitis_metin):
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

        db = baglanti_al()
        mevcut = db.execute("SELECT id FROM kullanicilar WHERE email = ?", (form_verisi["email"],)).fetchone()
        if mevcut:
            flash("Bu e-posta adresi ile zaten bir hesap kayıtlı.", "error")
            return render_template("kayit.html", form_verisi=form_verisi)

        kod = kod_uret()
        sifre_hash = generate_password_hash(sifre)
        db.execute(
            "INSERT INTO kullanicilar (ad_soyad, email, telefon, sifre_hash, email_dogrulandi, dogrulama_kodu) "
            "VALUES (?, ?, ?, ?, 0, ?)",
            (
                form_verisi["ad_soyad"],
                form_verisi["email"],
                form_verisi["telefon"] or None,
                sifre_hash,
                kod,
            ),
        )
        db.commit()

        mail_gonder(
            form_verisi["email"],
            "Halı Saha Rezervasyon - E-posta Doğrulama",
            f"Merhaba {form_verisi['ad_soyad']},\n\nHesabınızı doğrulamak için 6 haneli kodunuz: {kod}",
        )

        flash("Kayıt oluşturuldu. E-postanıza gönderilen 6 haneli kodu girin.", "success")
        return redirect(url_for("auth.dogrula", email=form_verisi["email"]))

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

        db = baglanti_al()
        kullanici = db.execute("SELECT id, dogrulama_kodu FROM kullanicilar WHERE email = ?", (email,)).fetchone()
        if kullanici is None or kullanici["dogrulama_kodu"] != kod:
            flash("E-posta adresi veya doğrulama kodu hatalı.", "error")
            return render_template("dogrula.html", email=email)

        db.execute(
            "UPDATE kullanicilar SET email_dogrulandi = 1, dogrulama_kodu = NULL WHERE id = ?",
            (kullanici["id"],),
        )
        db.commit()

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

    db = baglanti_al()
    kullanici = db.execute("SELECT id, email, email_dogrulandi FROM kullanicilar WHERE email = ?", (email,)).fetchone()
    if kullanici is not None and not kullanici["email_dogrulandi"]:
        kod = kod_uret()
        db.execute("UPDATE kullanicilar SET dogrulama_kodu = ? WHERE id = ?", (kod, kullanici["id"]))
        db.commit()
        mail_gonder(
            kullanici["email"],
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

        db = baglanti_al()
        kullanici = db.execute("SELECT * FROM kullanicilar WHERE email = ?", (email,)).fetchone()
        if not kullanici or not check_password_hash(kullanici["sifre_hash"], sifre):
            flash("E-posta adresi veya şifre hatalı.", "error")
            return render_template("giris.html", email=email)

        if not kullanici["email_dogrulandi"]:
            flash("Giriş yapmadan önce e-posta adresinizi doğrulamalısınız.", "error")
            return redirect(url_for("auth.dogrula", email=email))

        session["kullanici_id"] = kullanici["id"]
        session["kullanici_ad"] = kullanici["ad_soyad"]
        session["kullanici_rol"] = kullanici["rol"]

        flash(f"Hoş geldiniz, {kullanici['ad_soyad']}!", "success")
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

        db = baglanti_al()
        kullanici = db.execute("SELECT id, email, email_dogrulandi FROM kullanicilar WHERE email = ?", (email,)).fetchone()
        if kullanici is not None and kullanici["email_dogrulandi"]:
            kod = kod_uret()
            bitis = (_simdi_utc() + timedelta(minutes=SIFIRLAMA_SURESI_DAKIKA)).isoformat()
            db.execute(
                "UPDATE kullanicilar SET sifre_sifirlama_kodu = ?, sifre_sifirlama_bitis = ? WHERE id = ?",
                (kod, bitis, kullanici["id"]),
            )
            db.commit()

            mail_gonder(
                kullanici["email"],
                "Halı Saha Rezervasyon - Şifre Sıfırlama Kodu",
                f"Şifrenizi sıfırlamak için 6 haneli kodunuz: {kod}\nBu kod {SIFIRLAMA_SURESI_DAKIKA} dakika geçerlidir.",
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

        db = baglanti_al()
        kullanici = db.execute("SELECT * FROM kullanicilar WHERE email = ?", (email,)).fetchone()
        hata = _sifre_sifirlama_dogrula(kullanici, kod, yeni_sifre, yeni_sifre_tekrar)
        if hata:
            flash(hata, "error")
            return render_template("sifre_sifirla.html", email=email)

        yeni_hash = generate_password_hash(yeni_sifre)
        db.execute(
            "UPDATE kullanicilar SET sifre_hash = ?, sifre_sifirlama_kodu = NULL, sifre_sifirlama_bitis = NULL WHERE id = ?",
            (yeni_hash, kullanici["id"]),
        )
        db.commit()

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
