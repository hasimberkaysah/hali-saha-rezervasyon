from flask import Blueprint
from yetki import giris_gerekli


rezervasyon_bp = Blueprint("rezervasyon",__name__)

@rezervasyon_bp.route("/rezervasyon/<int:saha_id>")
@giris_gerekli
def rezervasyon_yap(saha_id):
    return f"Saha {saha_id} için rezervasyon sayfası"
