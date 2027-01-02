from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from db import baglanti_al
from yetki import admin_gerekli

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _tarih_bicimle(metin):
    """ISO tarih metnini GG.AA.YYYY biçimine çevirir."""
    if not metin:
        return "-"
    try:
        return datetime.fromisoformat(metin).strftime("%d.%m.%Y")
    except ValueError:
        return metin[:10]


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
    db = baglanti_al()
    ozet = {
        "kullanici_sayisi": db.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0],
        "saha_sayisi": db.execute("SELECT COUNT(*) FROM sahalar").fetchone()[0],
        "aktif_saha_sayisi": db.execute("SELECT COUNT(*) FROM sahalar WHERE aktif = 1").fetchone()[0],
        "toplam_rezervasyon": db.execute("SELECT COUNT(*) FROM rezervasyonlar").fetchone()[0],
        "aktif_rezervasyon": db.execute("SELECT COUNT(*) FROM rezervasyonlar WHERE durum != 'iptal'").fetchone()[0],
    }

    rezervasyon_satirlari = db.execute(
        "SELECT r.id, r.tarih, r.saat, r.durum, k.ad_soyad AS kullanici_ad, s.ad AS saha_ad "
        "FROM rezervasyonlar r "
        "JOIN kullanicilar k ON r.kullanici_id = k.id "
        "JOIN sahalar s ON r.saha_id = s.id "
        "ORDER BY r.tarih DESC, r.saat DESC"
    ).fetchall()
    rezervasyonlar = [
        {
            "id": r["id"],
            "kullanici_ad": r["kullanici_ad"],
            "saha_ad": r["saha_ad"],
            "tarih": _tarih_bicimle(r["tarih"]),
            "saat": r["saat"][:5],
            "durum": r["durum"],
        }
        for r in rezervasyon_satirlari
    ]

    kullanici_satirlari = db.execute("SELECT * FROM kullanicilar ORDER BY id DESC").fetchall()
    kullanicilar = [
        {
            "id": k["id"],
            "ad_soyad": k["ad_soyad"],
            "email": k["email"],
            "telefon": k["telefon"],
            "rol": k["rol"],
            "kayit_tarihi": _tarih_bicimle(k["olusturma_tarihi"]),
        }
        for k in kullanici_satirlari
    ]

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
    db = baglanti_al()
    rezervasyon = db.execute("SELECT id, durum FROM rezervasyonlar WHERE id = ?", (rezervasyon_id,)).fetchone()
    if rezervasyon is None:
        flash("Rezervasyon bulunamadı.", "error")
        return redirect(url_for("admin.panel"))

    if rezervasyon["durum"] == "iptal":
        flash("Bu rezervasyon zaten iptal edilmiş.", "info")
        return redirect(url_for("admin.panel"))

    db.execute("UPDATE rezervasyonlar SET durum = 'iptal' WHERE id = ?", (rezervasyon_id,))
    db.commit()
    flash("Rezervasyon iptal edildi.", "success")
    return redirect(url_for("admin.panel"))


@admin_bp.post("/kullanici/<int:kullanici_id>/rol")
@admin_gerekli
def kullanici_rol_degistir(kullanici_id):
    """Seçilen kullanıcının rolünü üye ve yönetici arasında değiştirir."""
    if kullanici_id == session["kullanici_id"]:
        flash("Kendi yönetici rolünüzü değiştiremezsiniz.", "error")
        return redirect(url_for("admin.panel"))

    db = baglanti_al()
    kullanici = db.execute("SELECT id, rol FROM kullanicilar WHERE id = ?", (kullanici_id,)).fetchone()
    if kullanici is None:
        flash("Kullanıcı bulunamadı.", "error")
        return redirect(url_for("admin.panel"))

    yeni_rol = "kullanici" if kullanici["rol"] == "admin" else "admin"
    db.execute("UPDATE kullanicilar SET rol = ? WHERE id = ?", (yeni_rol, kullanici_id))
    db.commit()
    mesaj = "Kullanıcı yönetici yapıldı." if yeni_rol == "admin" else "Kullanıcı üye yapıldı."
    flash(mesaj, "success")
    return redirect(url_for("admin.panel"))


@admin_bp.get("/sahalar")
@admin_gerekli
def sahalar():
    """Admin saha yönetimi sayfasını listeler."""
    tum_sahalar = baglanti_al().execute("SELECT * FROM sahalar ORDER BY id ASC").fetchall()
    return render_template("admin_sahalar.html", sahalar=tum_sahalar, form_verisi={})


@admin_bp.post("/sahalar")
@admin_gerekli
def saha_ekle():
    """Yeni bir halı saha kaydı oluşturur."""
    db = baglanti_al()
    veri, hata = _saha_formu_dogrula(request.form)
    if hata:
        flash(hata, "error")
        tum_sahalar = db.execute("SELECT * FROM sahalar ORDER BY id ASC").fetchall()
        form_verisi = {
            "ad": request.form.get("ad", "").strip(),
            "saatlik_fiyat": request.form.get("saatlik_fiyat", "").strip(),
            "aciklama": request.form.get("aciklama", "").strip(),
        }
        return (
            render_template("admin_sahalar.html", sahalar=tum_sahalar, form_verisi=form_verisi),
            400,
        )

    db.execute(
        "INSERT INTO sahalar (ad, saatlik_fiyat, aciklama, aktif) VALUES (?, ?, ?, 1)",
        (veri["ad"], veri["saatlik_fiyat"], veri["aciklama"]),
    )
    db.commit()
    flash("Yeni saha başarıyla eklendi.", "success")
    return redirect(url_for("admin.sahalar"))


@admin_bp.get("/sahalar/<int:saha_id>/duzenle")
@admin_gerekli
def saha_duzenle_form(saha_id):
    """Mevcut sahanın düzenleme formunu açar."""
    saha = baglanti_al().execute("SELECT * FROM sahalar WHERE id = ?", (saha_id,)).fetchone()
    if saha is None:
        flash("Düzenlenecek saha bulunamadı.", "error")
        return redirect(url_for("admin.sahalar"))
    return render_template("admin_saha_duzenle.html", saha=saha)


@admin_bp.post("/sahalar/<int:saha_id>/duzenle")
@admin_gerekli
def saha_duzenle(saha_id):
    """Mevcut saha bilgilerini günceller."""
    db = baglanti_al()
    saha = db.execute("SELECT * FROM sahalar WHERE id = ?", (saha_id,)).fetchone()
    if saha is None:
        flash("Düzenlenecek saha bulunamadı.", "error")
        return redirect(url_for("admin.sahalar"))

    veri, hata = _saha_formu_dogrula(request.form)
    if hata:
        flash(hata, "error")
        return render_template("admin_saha_duzenle.html", saha=saha), 400

    db.execute(
        "UPDATE sahalar SET ad = ?, saatlik_fiyat = ?, aciklama = ? WHERE id = ?",
        (veri["ad"], veri["saatlik_fiyat"], veri["aciklama"], saha_id),
    )
    db.commit()
    flash("Saha bilgileri güncellendi.", "success")
    return redirect(url_for("admin.sahalar"))


@admin_bp.post("/sahalar/<int:saha_id>/durum")
@admin_gerekli
def saha_durum_degistir(saha_id):
    """Sahanın aktif/pasif durumunu değiştirir."""
    db = baglanti_al()
    saha = db.execute("SELECT id, aktif FROM sahalar WHERE id = ?", (saha_id,)).fetchone()
    if saha is None:
        flash("Saha bulunamadı.", "error")
        return redirect(url_for("admin.sahalar"))

    yeni_durum = 0 if saha["aktif"] else 1
    db.execute("UPDATE sahalar SET aktif = ? WHERE id = ?", (yeni_durum, saha_id))
    db.commit()
    mesaj = "Saha aktif edildi." if yeni_durum else "Saha pasife alındı."
    flash(mesaj, "success")
    return redirect(url_for("admin.sahalar"))


@admin_bp.post("/sahalar/<int:saha_id>/sil")
@admin_gerekli
def saha_sil(saha_id):
    """Rezervasyonu bulunmayan sahayı kalıcı olarak siler."""
    db = baglanti_al()
    saha = db.execute("SELECT id FROM sahalar WHERE id = ?", (saha_id,)).fetchone()
    if saha is None:
        flash("Silinecek saha bulunamadı.", "error")
        return redirect(url_for("admin.sahalar"))

    rezervasyon_sayisi = db.execute("SELECT COUNT(*) FROM rezervasyonlar WHERE saha_id = ?", (saha_id,)).fetchone()[0]
    if rezervasyon_sayisi > 0:
        flash(
            "Bu sahaya ait rezervasyon bulunduğu için silinemez; pasife alabilirsiniz.",
            "error",
        )
        return redirect(url_for("admin.sahalar"))

    db.execute("DELETE FROM sahalar WHERE id = ?", (saha_id,))
    db.commit()
    flash("Saha kalıcı olarak silindi.", "success")
    return redirect(url_for("admin.sahalar"))
