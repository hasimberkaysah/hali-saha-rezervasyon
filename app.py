import os

from flask import Flask, render_template
from db import baglanti_al , uygulamaya_bagla
from admin import admin_bp
from auth import auth_bp
from profil import profil_bp
from rezervasyon import rezervasyon_bp

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "hali-saha-gizli-anahtar")
<<<<<<< HEAD
=======
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///hali_saha.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
>>>>>>> origin/main

os.makedirs(app.instance_path, exist_ok=True)
app.config["DATABASE"] = os.environ.get("DATABASE" , os.path.join(app.instance_path,"hali_saha.db"))
uygulamaya_bagla(app)

app.register_blueprint(auth_bp)
app.register_blueprint(rezervasyon_bp)
app.register_blueprint(profil_bp)
app.register_blueprint(admin_bp)



@app.route("/")
def index():
    return render_template("anasayfa.html")


@app.route("/hakkinda")
def hakkinda():
    return render_template("hakkinda.html")


@app.route("/sahalar")
def sahalari_listele():
    sahalar = baglanti_al().execute("SELECT * FROM sahalar WHERE aktif = 1").fetchall()
    return render_template("saha_listesi.html", sahalar=sahalar)


if __name__ == "__main__":
    app.run(debug=True)
