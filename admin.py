from flask import Blueprint, flash, redirect, render_template, request, url_for

from models import Kullanici, Rezervasyon, Saha, db
from yetki import admin_gerekli

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _saha_formu_dogrula(form):
    """Saha ekleme ve düzenleme formundaki alanları doğrular."""
    ad = form.get("ad", "").strip()
    fiyat_metin = form.get("saatlik_fiyat", "").strip()
    aciklama = form.get("aciklama", "").strip()

    if not ad:
        return None, "Saha adı boş bırakılamaz."

    try:
        saatlik_fiyat = int(fiyat_metin)
    except ValueError:
        return None, "Saatlik fiyat geçerli bir tam sayı olmalıdır."

    if saatlik_fiyat <= 0:
        return None, "Saatlik fiyat sıfırdan büyük olmalıdır."

    return {
        "ad": ad,
        "saatlik_fiyat": saatlik_fiyat,
        "aciklama": aciklama or None,
    }, None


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


@admin_bp.get("/sahalar")
@admin_gerekli
def sahalar():
    """Admin saha yönetimi sayfasını listeler."""
    tum_sahalar = Saha.query.order_by(Saha.id.asc()).all()
    return render_template("admin_sahalar.html", sahalar=tum_sahalar, form_verisi={})


@admin_bp.post("/sahalar")
@admin_gerekli
def saha_ekle():
    """Yeni bir halı saha kaydı oluşturur."""
    veri, hata = _saha_formu_dogrula(request.form)
    if hata:
        flash(hata, "error")
        tum_sahalar = Saha.query.order_by(Saha.id.asc()).all()
        form_verisi = {
            "ad": request.form.get("ad", "").strip(),
            "saatlik_fiyat": request.form.get("saatlik_fiyat", "").strip(),
            "aciklama": request.form.get("aciklama", "").strip(),
        }
        return (
            render_template("admin_sahalar.html", sahalar=tum_sahalar, form_verisi=form_verisi),
            400,
        )

    yeni_saha = Saha(
        ad=veri["ad"],
        saatlik_fiyat=veri["saatlik_fiyat"],
        aciklama=veri["aciklama"],
        aktif=True,
    )
    db.session.add(yeni_saha)
    db.session.commit()
    flash("Yeni saha başarıyla eklendi.", "success")
    return redirect(url_for("admin.sahalar"))


@admin_bp.get("/sahalar/<int:saha_id>/duzenle")
@admin_gerekli
def saha_duzenle_form(saha_id):
    """Mevcut sahanın düzenleme formunu açar."""
    saha = db.session.get(Saha, saha_id)
    if saha is None:
        flash("Düzenlenecek saha bulunamadı.", "error")
        return redirect(url_for("admin.sahalar"))
    return render_template("admin_saha_duzenle.html", saha=saha)


@admin_bp.post("/sahalar/<int:saha_id>/duzenle")
@admin_gerekli
def saha_duzenle(saha_id):
    """Mevcut saha bilgilerini günceller."""
    saha = db.session.get(Saha, saha_id)
    if saha is None:
        flash("Düzenlenecek saha bulunamadı.", "error")
        return redirect(url_for("admin.sahalar"))

    veri, hata = _saha_formu_dogrula(request.form)
    if hata:
        flash(hata, "error")
        return render_template("admin_saha_duzenle.html", saha=saha), 400

    saha.ad = veri["ad"]
    saha.saatlik_fiyat = veri["saatlik_fiyat"]
    saha.aciklama = veri["aciklama"]
    db.session.commit()
    flash("Saha bilgileri güncellendi.", "success")
    return redirect(url_for("admin.sahalar"))


@admin_bp.post("/sahalar/<int:saha_id>/durum")
@admin_gerekli
def saha_durum_degistir(saha_id):
    """Sahanın aktif/pasif durumunu değiştirir."""
    saha = db.session.get(Saha, saha_id)
    if saha is None:
        flash("Saha bulunamadı.", "error")
        return redirect(url_for("admin.sahalar"))

    saha.aktif = not saha.aktif
    db.session.commit()
    mesaj = "Saha aktif edildi." if saha.aktif else "Saha pasife alındı."
    flash(mesaj, "success")
    return redirect(url_for("admin.sahalar"))


@admin_bp.post("/sahalar/<int:saha_id>/sil")
@admin_gerekli
def saha_sil(saha_id):
    """Rezervasyonu bulunmayan sahayı kalıcı olarak siler."""
    saha = db.session.get(Saha, saha_id)
    if saha is None:
        flash("Silinecek saha bulunamadı.", "error")
        return redirect(url_for("admin.sahalar"))

    if saha.rezervasyonlar:
        flash(
            "Bu sahaya ait rezervasyon bulunduğu için silinemez; pasife alabilirsiniz.",
            "error",
        )
        return redirect(url_for("admin.sahalar"))

    db.session.delete(saha)
    db.session.commit()
    flash("Saha kalıcı olarak silindi.", "success")
    return redirect(url_for("admin.sahalar"))
