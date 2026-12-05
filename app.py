from flask import Flask, render_template, request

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
    return render_template("iletisim.html")


@app.route("/siparis", methods=["GET", "POST"])
def siparis():
    if request.method == "POST":
        yeni_siparis = {
            "ad": request.form["ad"],
            "telefon": request.form["telefon"],
            "urun": request.form["urun"],
            "kisi": request.form["kisi"],
            "tarih": request.form["tarih"],
            "not": request.form.get("not", ""),
        }
        print("YENİ SİPARİŞ:", yeni_siparis)
        return render_template("tesekkur.html", siparis=yeni_siparis)

    return render_template("siparis.html", kategori_adlari=kategori_adlari)

app.run(debug=True)