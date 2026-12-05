from flask import Flask, render_template, request, redirect, url_for, session  # DEĞİŞTİ
from datetime import datetime, date
from urllib.parse import quote
import sqlite3
import os  # YENİ

app = Flask(__name__)

# YENİ: Oturum bilgilerini imzalamak için gizli anahtar
app.secret_key = os.environ.get("GIZLI_ANAHTAR", "gelistirme-icin-gecici-anahtar")
# Yönetim paneli şifresi: Gerçek şifre bilgisayar/sunucu ayarlarında durur, ASLA koda yazılmaz.
PANEL_SIFRESI = os.environ.get("PANEL_SIFRESI", "deneme123")

# WhatsApp numarası: ülke kodu (90) ile, başında 0 ve + olmadan
WHATSAPP_NUMARASI = "905363848327"

kategori_adlari = {
    "firin": "Fırından",
    "borek": "Börek",
    "tatli": "Tatlı",
    "icecek": "İçecek",
}
# Sipariş durumları: soldaki kod veritabanında, sağdaki yazı ekranda
DURUMLAR = {
    "yeni": "Yeni",
    "hazirlaniyor": "Hazırlanıyor",
    "hazir": "Hazır",
    "teslim": "Teslim edildi",
    "iptal": "İptal",
}

# Veritabanı ilk kurulduğunda eklenecek ürünler.
# DİKKAT: Ürünler veritabanına eklendikten sonra bu listeyi değiştirmek siteyi DEĞİŞTİRMEZ.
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


# ---------- YARDIMCI ----------

# YENİ
def tarih_turkce(iso_tarih):
    yil, ay, gun = iso_tarih.split("-")
    return f"{gun}.{ay}.{yil}"

def yonetici_mi():
    return session.get("yonetici") is True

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


# DEĞİŞTİ: Artık kaydedilen siparişin numarasını geri veriyor
def siparisi_kaydet(siparis):
    baglanti = veritabani_baglan()
    imlec = baglanti.execute(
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
    yeni_id = imlec.lastrowid
    baglanti.commit()
    baglanti.close()
    return yeni_id


# YENİ: Tek bir siparişi numarasıyla getirir
def siparis_getir(siparis_id):
    baglanti = veritabani_baglan()
    siparis = baglanti.execute(
        "SELECT * FROM siparisler WHERE id = ?", (siparis_id,)
    ).fetchone()
    baglanti.close()
    return siparis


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

def siparis_durumu_degistir(siparis_id, yeni_durum):
    baglanti = veritabani_baglan()
    baglanti.execute(
        "UPDATE siparisler SET durum = ? WHERE id = ?",
        (yeni_durum, siparis_id),
    )
    baglanti.commit()
    baglanti.close()


# ---------- SAYFALAR ----------

@app.route("/")
def anasayfa():
    return render_template("index.html", urunler=urunleri_getir(), kategori_adlari=kategori_adlari)


@app.route("/iletisim")
def iletisim():
    return render_template("iletisim.html")


# DEĞİŞTİ: Artık siparişi kaydedip teşekkür sayfasına YÖNLENDİRİYOR
@app.route("/siparis", methods=["GET", "POST"])
def siparis():
    bugun = date.today().isoformat()

    if request.method == "POST":
        if request.form["tarih"] < bugun:
            return render_template("siparis.html", bugun=bugun, hata="Geçmiş bir tarih seçilemez. Lütfen bugün ya da sonrası için bir tarih seçin.")

        yeni_siparis = {
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "ad": request.form["ad"],
            "telefon": request.form["telefon"],
            "urun": request.form["urun"],
            "kisi": request.form["kisi"],
            "teslim_tarihi": request.form["tarih"],
            "not": request.form.get("not", ""),
        }
        yeni_id = siparisi_kaydet(yeni_siparis)

        session["son_siparis"] = yeni_id
        return redirect(url_for("tesekkur"))

    return render_template("siparis.html", bugun=bugun)


# YENİ: Teşekkür sayfası artık kendi adresinde
@app.route("/tesekkur")
def tesekkur():
    siparis_id = session.get("son_siparis")
    if siparis_id is None:
        return redirect(url_for("siparis"))

    s = siparis_getir(siparis_id)
    if s is None:
        return redirect(url_for("siparis"))

    gosterilecek = {
        "ad": s["ad"],
        "urun": s["urun"],
        "kisi": s["kisi"],
        "tarih": tarih_turkce(s["teslim_tarihi"]),
        "not": s["notu"],
    }

    mesaj = (
        f"Merhaba, sipariş vermek istiyorum.\n"
        f"Sipariş: {gosterilecek['urun']}\n"
        f"Kişi sayısı: {gosterilecek['kisi']}\n"
        f"Teslim tarihi: {gosterilecek['tarih']}\n"
        f"Ad: {gosterilecek['ad']}\n"
        f"Telefon: {s['telefon']}"
    )
    if gosterilecek["not"]:
        mesaj += f"\nNot: {gosterilecek['not']}"

    whatsapp_linki = f"https://wa.me/{WHATSAPP_NUMARASI}?text=" + quote(mesaj)

    return render_template("tesekkur.html", siparis=gosterilecek, whatsapp_linki=whatsapp_linki)


# ---------- YÖNETİM PANELİ ----------

@app.route("/giris", methods=["GET", "POST"])
def giris():
    if request.method == "POST":
        if request.form["sifre"] == PANEL_SIFRESI:
            session["yonetici"] = True
            return redirect(url_for("panel"))
        return render_template("giris.html", hata="Şifre yanlış.")

    return render_template("giris.html")


@app.route("/cikis")
def cikis():
    session.pop("yonetici", None)
    return redirect(url_for("anasayfa"))


@app.route("/panel")
def panel():
    if not yonetici_mi():
        return redirect(url_for("giris"))
    return render_template("panel.html", siparisler=siparisleri_getir(), durumlar=DURUMLAR)

@app.route("/panel/siparis/<int:siparis_id>/durum", methods=["POST"])
def durum_degistir(siparis_id):
    if not yonetici_mi():
        return redirect(url_for("giris"))

    yeni_durum = request.form["durum"]
    if yeni_durum in DURUMLAR:
        siparis_durumu_degistir(siparis_id, yeni_durum)

    return redirect(url_for("panel"))

# ---------- BAŞLAT ----------

veritabani_kur()
app.run(debug=True)