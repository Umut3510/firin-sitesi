from flask import Flask, render_template, request
from datetime import datetime, date
from urllib.parse import quote
import sqlite3

app = Flask(__name__)

# WhatsApp numarası: ülke kodu (90) ile, başında 0 ve + olmadan
WHATSAPP_NUMARASI = "905363848327"

kategori_adlari = {
    "firin": "Fırından",
    "borek": "Börek",
    "tatli": "Tatlı",
    "icecek": "İçecek",
}

# ÖRNEK VERİ: Abiden gerçek ürünler ve fiyatlar gelince güncellenecek.
# Kesin olanlar: Poğaça 40 TL, Çay 20 TL
BASLANGIC_URUNLERI = [
    {"ad": "Poğaça", "fiyat": 40, "kategori": "firin"},
    {"ad": "Çay", "fiyat": 20, "kategori": "icecek"},
    {"ad": "Simit", "fiyat": 25, "kategori": "firin"},
    {"ad": "Açma", "fiyat": 30, "kategori": "firin"},
    {"ad": "Börek", "fiyat": 60, "kategori": "borek"},
    {"ad": "Yaş pasta", "fiyat": None, "kategori": "tatli"},
    {"ad": "Kurabiye", "fiyat": None, "kategori": "tatli"},
    {"ad": "Ekmek", "fiyat": None, "kategori": "firin"},
]


# ---------- VERİTABANI ----------

VERITABANI = "firin.db"


def veritabani_baglan():
    baglanti = sqlite3.connect(VERITABANI)
    baglanti.row_factory = sqlite3.Row
    return baglanti


def veritabani_kur():
    baglanti = veritabani_baglan()

    baglanti.execute("""
        CREATE TABLE IF NOT EXISTS siparisler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            zaman TEXT NOT NULL,
            ad TEXT NOT NULL,
            telefon TEXT NOT NULL,
            urun TEXT NOT NULL,
            kisi INTEGER NOT NULL,
            teslim_tarihi TEXT NOT NULL,
            notu TEXT,
            durum TEXT NOT NULL DEFAULT 'yeni'
        )
    """)

    baglanti.execute("""
        CREATE TABLE IF NOT EXISTS urunler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL,
            fiyat INTEGER,
            kategori TEXT NOT NULL,
            aktif INTEGER NOT NULL DEFAULT 1
        )
    """)

    urun_sayisi = baglanti.execute("SELECT COUNT(*) FROM urunler").fetchone()[0]
    if urun_sayisi == 0:
        for urun in BASLANGIC_URUNLERI:
            baglanti.execute(
                "INSERT INTO urunler (ad, fiyat, kategori) VALUES (?, ?, ?)",
                (urun["ad"], urun["fiyat"], urun["kategori"]),
            )

    baglanti.commit()
    baglanti.close()


def siparisi_kaydet(siparis):
    baglanti = veritabani_baglan()
    baglanti.execute(
        """
        INSERT INTO siparisler (zaman, ad, telefon, urun, kisi, teslim_tarihi, notu)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            siparis["zaman"],
            siparis["ad"],
            siparis["telefon"],
            siparis["urun"],
            siparis["kisi"],
            siparis["teslim_tarihi"],
            siparis["not"],
        ),
    )
    baglanti.commit()
    baglanti.close()


def siparisleri_getir():
    baglanti = veritabani_baglan()
    siparisler = baglanti.execute(
        "SELECT * FROM siparisler ORDER BY id DESC"
    ).fetchall()
    baglanti.close()
    return siparisler

def urunleri_getir():
    baglanti = veritabani_baglan()
    urunler = baglanti.execute(
        "SELECT * FROM urunler WHERE aktif = 1 ORDER BY id"
    ).fetchall()
    baglanti.close()
    return urunler


# ---------- SAYFALAR ----------

@app.route("/")
def anasayfa():
    return render_template("index.html", urunler=urunleri_getir(), kategori_adlari=kategori_adlari)


@app.route("/iletisim")
def iletisim():
    return render_template("iletisim.html")


@app.route("/siparis", methods=["GET", "POST"])
def siparis():
    bugun = date.today().isoformat()


    if request.method == "POST":
        if request.form["tarih"] < bugun:
            return render_template("siparis.html", bugun=bugun, hata="Geçmiş bir tarih seçilemez. Lütfen bugün ya da sonrası için bir tarih seçin.")
        yil, ay, gun = request.form["tarih"].split("-")

        yeni_siparis = {
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "ad": request.form["ad"],
            "telefon": request.form["telefon"],
            "urun": request.form["urun"],
            "kisi": request.form["kisi"],
            "tarih": f"{gun}.{ay}.{yil}",
            "teslim_tarihi": request.form["tarih"],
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

        whatsapp_linki = f"https://wa.me/{WHATSAPP_NUMARASI}?text=" + quote(mesaj)

        return render_template("tesekkur.html", siparis=yeni_siparis, whatsapp_linki=whatsapp_linki)

    return render_template("siparis.html", bugun=bugun)


@app.route("/siparisler")
def siparis_listesi():
    return render_template("siparisler.html", siparisler=siparisleri_getir())


# ---------- BAŞLAT ----------

veritabani_kur()
app.run(debug=True)