from flask import Flask , render_template

app = Flask(__name__)

@app.route('/')
def index():
    return render_template("anasayfa.html")

@app.route("/hakkinda")
def hakkinda():
    return render_template("hakkinda.html")

if __name__ == '__main__':
    app.run(debug=True)
