from flask import Flask, render_template

app = Flask(__name__)

urunler = [
    {"ad": "Poğaça", "fiyat": 40},
    {"ad": "Çay", "fiyat": 20},
    {"ad": "Simit", "fiyat": 25},
    {"ad": "Açma", "fiyat": 30},
    {"ad": "Börek", "fiyat": 60},
    {"ad": "Yaş pasta", "fiyat": None},
]

@app.route("/")
def amasayfa():
    return render_template("index.html", urunler=urunler)

@app.route("/iletisim")
def iletişim():
    return "<h1>İletişim</><p>Mevlana Mah. 1722. Sk. 25/A Bornova / İzmir</p>"

app.run(debug=True)