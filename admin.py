from flask import Blueprint, flash, redirect, render_template, url_for

from models import Kullanici, Rezervasyon, Saha, db
from yetki import admin_gerekli

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.get("/")
@admin_gerekli
def panel():
    """Admin ana panelini özet istatistikler, rezervasyonlar ve kullanıcılarla gösterir."""
    ozet = {
        "kullanici_sayisi": Kullanici.query.count(),
        "saha_sayisi": Saha.query.count(),
        "aktif_saha_sayisi": Saha.query.filter_by(aktif=True).count(),
        "toplam_rezervasyon": Rezervasyon.query.count(),
        "aktif_rezervasyon": Rezervasyon.query.filter(Rezervasyon.durum != "iptal").count(),
    }
    rezervasyonlar = Rezervasyon.query.order_by(
        Rezervasyon.tarih.desc(), Rezervasyon.saat.desc()
    ).all()
    kullanicilar = Kullanici.query.order_by(Kullanici.id.desc()).all()

    return render_template(
        "admin_panel.html",
        ozet=ozet,
        rezervasyonlar=rezervasyonlar,
        kullanicilar=kullanicilar,
    )


@admin_bp.post("/rezervasyon/<int:rezervasyon_id>/iptal")
@admin_gerekli
def rezervasyon_iptal(rezervasyon_id):
    """Admin yetkisiyle seçilen rezervasyonu iptal eder."""
    rezervasyon = db.session.get(Rezervasyon, rezervasyon_id)
    if rezervasyon is None:
        flash("Rezervasyon bulunamadı.", "error")
        return redirect(url_for("admin.panel"))

    if rezervasyon.durum == "iptal":
        flash("Bu rezervasyon zaten iptal edilmiş.", "info")
        return redirect(url_for("admin.panel"))

    rezervasyon.durum = "iptal"
    db.session.commit()
    flash("Rezervasyon iptal edildi.", "success")
    return redirect(url_for("admin.panel"))
