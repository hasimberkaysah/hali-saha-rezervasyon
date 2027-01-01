from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from db import baglanti_al
from yetki import giris_gerekli

profil_bp = Blueprint("profil", __name__)


def _aktif_kullanici():
    """Oturumdaki kullanıcıyı veritabanından getirir."""
    return baglanti_al().execute("SELECT * FROM kullanicilar WHERE id = ?", (session["kullanici_id"],)).fetchone()


def _tarih_bicimle(metin):
    """Veritabanındaki tarih metnini GG.AA.YYYY biçimine çevirir."""
    if not metin:
        return "-"
    try:
        return datetime.fromisoformat(metin).strftime("%d.%m.%Y")
    except ValueError:
        return metin[:10]


@profil_bp.route("/profil", methods=["GET", "POST"])
@giris_gerekli
def profil():
    """Kullanıcının profil bilgilerini görüntüler ve günceller."""
    kullanici = _aktif_kullanici()
    if kullanici is None:
        session.clear()
        flash("Kullanıcı hesabı bulunamadı, lütfen tekrar giriş yapın.", "error")
        return redirect(url_for("auth.giris"))

    db = baglanti_al()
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

        baska_kullanici = db.execute(
            "SELECT id FROM kullanicilar WHERE email = ? AND id != ?",
            (email, kullanici["id"]),
        ).fetchone()
        if baska_kullanici:
            flash("Bu e-posta adresi başka bir hesap tarafından kullanılıyor.", "error")
            return redirect(url_for("profil.profil"))

        db.execute(
            "UPDATE kullanicilar SET ad_soyad = ?, email = ?, telefon = ? WHERE id = ?",
            (ad_soyad, email, telefon or None, kullanici["id"]),
        )
        db.commit()

        session["kullanici_ad"] = ad_soyad
        flash("Profil bilgileriniz güncellendi.", "success")
        return redirect(url_for("profil.profil"))

    toplam_rezervasyon = db.execute("SELECT COUNT(*) FROM rezervasyonlar WHERE kullanici_id = ?", (kullanici["id"],)).fetchone()[
        0
    ]
    aktif_rezervasyon = db.execute(
        "SELECT COUNT(*) FROM rezervasyonlar WHERE kullanici_id = ? AND durum != 'iptal'",
        (kullanici["id"],),
    ).fetchone()[0]

    return render_template(
        "profil.html",
        kullanici=kullanici,
        uyelik_tarihi=_tarih_bicimle(kullanici["olusturma_tarihi"]),
        toplam_rezervasyon=toplam_rezervasyon,
        aktif_rezervasyon=aktif_rezervasyon,
    )


@profil_bp.route("/profil/sifre", methods=["POST"])
@giris_gerekli
def sifre_degistir():
    """Mevcut şifreyi doğrulayarak kullanıcının şifresini günceller."""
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

    if not check_password_hash(kullanici["sifre_hash"], mevcut_sifre):
        flash("Mevcut şifreniz hatalı.", "error")
        return redirect(url_for("profil.profil"))

    if len(yeni_sifre) < 6:
        flash("Yeni şifre en az 6 karakter olmalıdır.", "error")
        return redirect(url_for("profil.profil"))

    if yeni_sifre != yeni_sifre_tekrar:
        flash("Yeni şifreler birbiriyle uyuşmuyor.", "error")
        return redirect(url_for("profil.profil"))

    db = baglanti_al()
    db.execute(
        "UPDATE kullanicilar SET sifre_hash = ? WHERE id = ?",
        (generate_password_hash(yeni_sifre), kullanici["id"]),
    )
    db.commit()

    flash("Şifreniz başarıyla güncellendi.", "success")
    return redirect(url_for("profil.profil"))
