from flask import Blueprint,flash,render_template,request,url_for,redirect
from yetki import giris_gerekli
from datetime import date ,datetime,time
from models import Rezervasyon,Saha,db


rezervasyon_bp = Blueprint("rezervasyon",__name__)

SAATLER = [time(saat,0) for saat in range(10,24)] # 10 ile 24 arası rezervasyon olabilir ve her rezervasyon 1 saat

def tarih_coz(metin):
    try:
        return datetime.strptime(metin,"%D-%m-%Y").date()
    except (TypeError,ValueError):
        return None


@rezervasyon_bp.route("/rezervasyon/<int:saha_id>")
@giris_gerekli
def rezervasyon_yap(saha_id):
    saha = db.session.get(Saha,saha_id)
    if saha is None or not saha.aktif:
        flash("Aradığınız saha bulunumadı.","error")
        return redirect(url_for("sahalari_listele"))

    bugun = date.today()
    tarih = tarih_coz(request.args.get("tarih"))
    if tarih is not None and tarih < bugun: # Geçmiş tarihler seçilemez
        tarih = None

    saatler = []
    if tarih is not None:
        dolu_kayitlar = Rezervasyon.query.filter(
            Rezervasyon.saha_id == saha_id,
            Rezervasyon.tarih == tarih,
            Rezervasyon.durum != "iptal",
        ).all()

        dolu = {kayit.saat for kayit in dolu_kayitlar}
        for saat in SAATLER:
            saatler.append({"deger": saat.strftime("%H:%M"),"dolu":saat in dolu})

    return render_template("rezervasyon.html",
                           saha=saha,
                           tarih=tarih,
                           bugun=bugun.isoformat(),
                           saatler=saatler,
                           )