import os
from flask import Flask, render_template , request , redirect , url_for , session , flash
from datetime import date , datetime
from models import db , Saha
from auth import auth_bp 
from rezervasyon import rezervasyon_bp
from profil import profil_bp


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "hali-saha-gizli-anahtar")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", "sqlite:///hali_saha.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
app.register_blueprint(auth_bp)
app.register_blueprint(rezervasyon_bp)
app.register_blueprint(profil_bp)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    return render_template("anasayfa.html")

@app.route("/hakkinda")
def hakkinda():
    return render_template("hakkinda.html")

@app.route("/sahalar")
def sahalari_listele():
    sahalar = Saha.query.filter_by(aktif=True).all()
    return render_template("saha_listesi.html", sahalar=sahalar)

@app.route("/rezervasyonlarim")
def rezervasyonlari_goruntule():
    return render_template("rezervasyonlarim.html")

if __name__ == '__main__':
    app.run(debug=True)
