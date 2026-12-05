from flask import Flask, render_template

app = Flask(__name__)

kategori_adlari = {
    "firin": "Fırından",
    "borek": "Börek",
    "tatli": "Tatlı",
    "icecek": "İçecek",
}

urunler = [
    {"ad": "Poğaça", "fiyat": 40, "kategori": "firin"},
    {"ad": "Çay", "fiyat": 20, "kategori": "icecek"},
    {"ad": "Simit", "fiyat": 25, "kategori": "firin"},
    {"ad": "Açma", "fiyat": 30, "kategori": "firin"},
    {"ad": "Börek", "fiyat": 60, "kategori": "borek"},
    {"ad": "Yaş pasta", "fiyat": None, "kategori": "tatli"},
    {"ad": "Kurabiye", "fiyat": None, "kategori": "tatli"},
    {"ad": "Ekmek", "fiyat": None, "kategori": "firin"},


]

@app.route("/")
def anasayfa():
    return render_template("index.html", urunler=urunler, kategori_adlari=kategori_adlari)

@app.route("/iletisim")
def iletisim():
    return "<h1>İletişim</h1><p>Mevlana Mah. 1722. Sk. 25/A Bornova / İzmir</p>"

app.run(debug=True)