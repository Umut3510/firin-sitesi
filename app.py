from flask import Flask, render_template, request
from datetime import datetime
from urllib.parse import quote
import csv
import os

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

def siparisi_kaydet(siparis):
    dosya_var_mi = os.path.exists("siparisler.csv")
    with open("siparisler.csv", "a", newline="", encoding="utf-8-sig") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=list(siparis.keys()))
        if not dosya_var_mi:
            yazici.writeheader()
        yazici.writerow(siparis)

@app.route("/")
def anasayfa():
    return render_template("index.html", urunler=urunler, kategori_adlari=kategori_adlari)

@app.route("/iletisim")
def iletisim():
    return render_template("iletisim.html")


@app.route("/siparis", methods=["GET", "POST"])
def siparis():
    if request.method == "POST":
        yil, ay, gun = request.form["tarih"].split("-")

        yeni_siparis = {
            "zaman": datetime.now().strftime("%d.%m.%Y %H:%M"),
            "ad": request.form["ad"],
            "telefon": request.form["telefon"],
            "urun": request.form["urun"],
            "kisi": request.form["kisi"],
            "tarih": f"{gun}.{ay}.{yil}",
            "not": request.form.get("not", ""),
        }
        siparisi_kaydet(yeni_siparis)

        mesaj = (
            f"Merhaba, sipariş vermek istiyorum.\n"
            f"Sipariş: {yeni_siparis['urun']}\n"
            f"Kişi sayısı: {yeni_siparis['kisi']}\n"
            f"Teslim tarihi: {yeni_siparis['tarih']}\n"
            f"Ad: {yeni_siparis['ad']}\n"
            f"Telefon: {yeni_siparis['telefon']}"
        )
        if yeni_siparis["not"]:
            mesaj += f"\nNot: {yeni_siparis['not']}"

        whatsapp_linki = "https://wa.me/905363848327?text=" + quote(mesaj)

        return render_template("tesekkur.html", siparis=yeni_siparis, whatsapp_linki=whatsapp_linki)

    return render_template("siparis.html", kategori_adlari=kategori_adlari)

app.run(debug=True)