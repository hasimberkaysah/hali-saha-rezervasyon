from flask import Flask , render_template

app = Flask(__name__)

@app.route('/')
def index():
    return render_template("anasayfa.html")

@app.route("/hakkinda")
def hakkinda():
    return render_template("hakkinda.html")

@app.route("/sahalar")
def sahalari_listele():
    sahalar = [
        {"ad": "Büyük Açık Saha", "fiyat": 3200, "aciklama": "16 kişi rahat oynayabilmektedir."},
        {"ad": "Kapalı Saha", "fiyat": 3500, "aciklama": "14 kişi rahat oynayabilmektedir."},
        {"ad": "Küçük Açık Saha", "fiyat": 2800, "aciklama": "14 kişi rahat oynayabilmektedir."},
    ]
    return render_template("saha_listesi.html", sahalar=sahalar)

@app.route("/rezervasyon")
def rezervasyon():
    return render_template("rezervasyon.html")

@app.route("/rezervasyonlarim")
def rezervasyonlari_goruntule():
    return render_template("rezervasyonlarim.html")

if __name__ == '__main__':
    app.run(debug=True)
