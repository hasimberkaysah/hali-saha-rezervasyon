from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models import Kullanici, Rezervasyon, db
from yetki import giris_gerekli

profil_bp = Blueprint("profil", __name__)


def _aktif_kullanici():
    return db.session.get(Kullanici, session["kullanici_id"])


@profil_bp.route("/profil", methods=["GET", "POST"])
@giris_gerekli
def profil():
    kullanici = _aktif_kullanici()
    if kullanici is None:
        session.clear()
        flash("Kullanıcı hesabı bulunamadı, lütfen tekrar giriş yapın.", "error")
        return redirect(url_for("auth.giris"))

    if request.method == "POST":
        ad_soyad = request.form.get("ad_soyad", "").strip()
        email = request.form.get("email", "").strip().lower()
        telefon = request.form.get("telefon", "").strip()

        if not ad_soyad or not email:
            flash("Ad soyad ve e-posta alanları boş bırakılamaz.", "error")
            return redirect(url_for("profil.profil"))

        if "@" not in email or "." not in email.split("@")[-1]:
            flash("Lütfen geçerli bir e-posta adresi girin.", "error")
            return redirect(url_for("profil.profil"))

        baska_kullanici = Kullanici.query.filter(
            Kullanici.email == email,
            Kullanici.id != kullanici.id,
        ).first()
        if baska_kullanici:
            flash("Bu e-posta adresi başka bir hesap tarafından kullanılıyor.", "error")
            return redirect(url_for("profil.profil"))

        kullanici.ad_soyad = ad_soyad
        kullanici.email = email
        kullanici.telefon = telefon or None
        db.session.commit()

        session["kullanici_ad"] = kullanici.ad_soyad
        flash("Profil bilgileriniz güncellendi.", "success")
        return redirect(url_for("profil.profil"))

    toplam_rezervasyon = Rezervasyon.query.filter_by(kullanici_id=kullanici.id).count()
    aktif_rezervasyon = Rezervasyon.query.filter(
        Rezervasyon.kullanici_id == kullanici.id,
        Rezervasyon.durum != "iptal",
    ).count()

    return render_template(
        "profil.html",
        kullanici=kullanici,
        toplam_rezervasyon=toplam_rezervasyon,
        aktif_rezervasyon=aktif_rezervasyon,
    )


@profil_bp.route("/profil/sifre", methods=["POST"])
@giris_gerekli
def sifre_degistir():
    kullanici = _aktif_kullanici()
    if kullanici is None:
        session.clear()
        flash("Kullanıcı hesabı bulunamadı, lütfen tekrar giriş yapın.", "error")
        return redirect(url_for("auth.giris"))

    mevcut_sifre = request.form.get("mevcut_sifre", "")
    yeni_sifre = request.form.get("yeni_sifre", "")
    yeni_sifre_tekrar = request.form.get("yeni_sifre_tekrar", "")

    if not mevcut_sifre or not yeni_sifre or not yeni_sifre_tekrar:
        flash("Lütfen tüm şifre alanlarını doldurun.", "error")
        return redirect(url_for("profil.profil"))

    if not kullanici.sifre_kontrol(mevcut_sifre):
        flash("Mevcut şifreniz hatalı.", "error")
        return redirect(url_for("profil.profil"))

    if len(yeni_sifre) < 6:
        flash("Yeni şifre en az 6 karakter olmalıdır.", "error")
        return redirect(url_for("profil.profil"))

    if yeni_sifre != yeni_sifre_tekrar:
        flash("Yeni şifreler birbiriyle uyuşmuyor.", "error")
        return redirect(url_for("profil.profil"))

    kullanici.sifre_ayarla(yeni_sifre)
    db.session.commit()

    flash("Şifreniz başarıyla güncellendi.", "success")
    return redirect(url_for("profil.profil"))
