from flask import Flask, render_template, request, redirect, url_for, session  # DEĞİŞTİ
from datetime import datetime, date
from urllib.parse import quote
import sqlite3
import os  # YENİ
import hmac
from flask_wtf.csrf import CSRFProtect
import time
import uuid
from PIL import Image, ImageOps

app = Flask(__name__)

# YENİ: Oturum bilgilerini imzalamak için gizli anahtar
app.secret_key = os.environ.get("GIZLI_ANAHTAR", "gelistirme-icin-gecici-anahtar")
# Oturum çerezlerinin güvenlik ayarları
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("CANLI") == "1"
# Yüklenen dosyalar en fazla 20 MB olabilir
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
# Bütün POST formlarını CSRF saldırılarına karşı koru
csrf = CSRFProtect(app)
# Yönetim paneli şifresi: Gerçek şifre bilgisayar/sunucu ayarlarında durur, ASLA koda yazılmaz.
PANEL_SIFRESI = os.environ.get("PANEL_SIFRESI", "deneme123")
# Canlı sitede test değerleriyle çalışmayı engelle
if os.environ.get("CANLI") == "1":
    if PANEL_SIFRESI == "deneme123" or app.secret_key == "gelistirme-icin-gecici-anahtar":
        raise RuntimeError("Canlı sitede gerçek PANEL_SIFRESI ve GIZLI_ANAHTAR ayarlanmalı!")
# İletişim bilgileri: Numara değişirse SADECE burayı değiştir
WHATSAPP_NUMARASI = "905445305598"       # WhatsApp linkleri için: 90 ile, 0 ve + olmadan
TELEFON_ARAMA = "+905445305598"          # "Ara" butonu için: + ile
TELEFON_GORUNEN = "0544 530 55 98"       # Sitede yazı olarak görünecek hali
# Sipariş özelliği: True yaparsan geri açılır
SIPARIS_ACIK = False
# Eve sipariş linkleri: değişirse SADECE burayı değiştir
YEMEKSEPETI_LINKI = "https://www.yemeksepeti.com/restaurant/zsgf/yildiz-unlu-mamulleri"
TRENDYOL_LINKI = "https://tgoyemek.com/restoranlar/108154"
# Yol tarifi linki (Google Haritalar)
HARITA_LINKI = "https://www.google.com/maps/search/?api=1&query=Y%C4%B1ld%C4%B1z%20Unlu%20Mam%C3%BClleri%20Bornova&query_place_id=ChIJy0NesNJ8uRQRkOkbK8ogLp0"
# Pasta Instagram hesabı
INSTAGRAM_LINKI = "https://www.instagram.com/yildizunlumamulleripatiseri/"
INSTAGRAM_KULLANICI = "yildizunlumamulleripatiseri"

@app.context_processor
def ortak_bilgiler():
    return {
        "whatsapp": WHATSAPP_NUMARASI,
        "telefon_arama": TELEFON_ARAMA,
        "telefon": TELEFON_GORUNEN,
        "siparis_acik": SIPARIS_ACIK,
        "yemeksepeti": YEMEKSEPETI_LINKI,
        "trendyol": TRENDYOL_LINKI,
        "harita": HARITA_LINKI,
        "instagram": INSTAGRAM_LINKI,
        "instagram_kullanici": INSTAGRAM_KULLANICI,
    }

# Menü kategorileri: soldaki kod veritabanında, sağdaki yazı sitede.
# Sitede bu sırayla görünür.
kategori_adlari = {
    "kahvalti": "Serpme kahvaltı",
    "pogaca": "Poğaça çeşitleri",
    "acma": "Açma çeşitleri",
    "boyoz": "Boyoz çeşitleri",
    "borek": "Börek çeşitleri",
    "izmir": "Gevrek ve kumru",
    "kurabiye": "Kurabiye çeşitleri",
    "tatli": "Pasta ve tatlılar",
    "icecek": "İçecek çeşitleri",
}

# Her kategorinin kartında görünecek kısa cümle
KATEGORI_CUMLELERI = {
    "kahvalti": "Uzun, keyifli sofralar",
    "pogaca": "Sabah da gece de sıcacık",
    "acma": "Yumuşacık, kat kat",
    "boyoz": "İzmir'in vazgeçilmezi",
    "borek": "Çayın en iyi arkadaşı",
    "izmir": "Gevrek, kumru ve gevrek tost",
    "kurabiye": "Tuzlusu da tatlısı da vitrinde",
    "tatli": "Doğum günü, kutlama, özel gün pastaları",
    "icecek": "Demli çay her an hazır",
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
    {"ad": "Simit", "fiyat": None, "kategori": "firin"},
    {"ad": "Açma", "fiyat": None, "kategori": "firin"},
    {"ad": "Börek", "fiyat": None, "kategori": "borek"},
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

# ---------- GİRİŞ DENEME SINIRI ----------

DENEME_SINIRI = 5            # bu kadar yanlış denemeden sonra engelle
BEKLEME_SURESI = 15 * 60     # 15 dakika (saniye cinsinden)
basarisiz_girisler = {}      # her IP adresi için yanlış deneme zamanları


def ziyaretci_ip():
    return request.headers.get("X-Real-IP", request.remote_addr)


def girisi_engelli_mi(ip):
    simdi = time.time()
    son_denemeler = [t for t in basarisiz_girisler.get(ip, []) if simdi - t < BEKLEME_SURESI]
    basarisiz_girisler[ip] = son_denemeler
    return len(son_denemeler) >= DENEME_SINIRI


def basarisiz_giris_kaydet(ip):
    basarisiz_girisler.setdefault(ip, []).append(time.time())

def fiyati_oku(yazi):
    yazi = yazi.strip()
    if yazi == "":
        return None
    if yazi.isdigit():
        return int(yazi)
    return "hatali"

# ---------- VERİTABANI ----------
KLASOR = os.path.dirname(os.path.abspath(__file__))
VERITABANI = os.path.join(KLASOR, "firin.db")
FOTO_KLASORU = os.path.join(KLASOR, "static", "urunler")
os.makedirs(FOTO_KLASORU, exist_ok=True)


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

    # Eski veritabanlarına fotoğraf sütununu ekle (sadece bir kez çalışır)
    sutunlar = [s["name"] for s in baglanti.execute("PRAGMA table_info(urunler)")]
    if "foto" not in sutunlar:
        baglanti.execute("ALTER TABLE urunler ADD COLUMN foto TEXT")
    
    urun_sayisi = baglanti.execute("SELECT COUNT(*) FROM urunler").fetchone()[0]
    if urun_sayisi == 0:
        for urun in BASLANGIC_URUNLERI:
            baglanti.execute(
                "INSERT INTO urunler (ad, fiyat, kategori) VALUES (?, ?, ?)",
                (urun["ad"], urun["fiyat"], urun["kategori"]),
            )
                # Eski "Fırından" kategorisindeki ürünleri "Poğaça ve açma"ya taşı
            baglanti.execute("UPDATE urunler SET kategori = 'pogaca' WHERE kategori = 'firin'")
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

def tum_urunleri_getir():
    baglanti = veritabani_baglan()
    urunler = baglanti.execute("SELECT * FROM urunler ORDER BY id").fetchall()
    baglanti.close()
    return urunler


def urun_guncelle(urun_id, fiyat, aktif, kategori):
    baglanti = veritabani_baglan()
    baglanti.execute(
        "UPDATE urunler SET fiyat = ?, aktif = ?, kategori = ? WHERE id = ?",
        (fiyat, aktif, kategori, urun_id),
    )
    baglanti.commit()
    baglanti.close()


def urun_ekle(ad, fiyat, kategori):
    baglanti = veritabani_baglan()
    baglanti.execute(
        "INSERT INTO urunler (ad, fiyat, kategori) VALUES (?, ?, ?)",
        (ad, fiyat, kategori),
    )
    baglanti.commit()
    baglanti.close()

def urun_getir(urun_id):
    baglanti = veritabani_baglan()
    urun = baglanti.execute("SELECT * FROM urunler WHERE id = ?", (urun_id,)).fetchone()
    baglanti.close()
    return urun


def urun_fotosu_guncelle(urun_id, foto):
    baglanti = veritabani_baglan()
    baglanti.execute("UPDATE urunler SET foto = ? WHERE id = ?", (foto, urun_id))
    baglanti.commit()
    baglanti.close()


def fotografi_kaydet(dosya, urun_id):
    # Dosyayı resim olarak açmayı dene. Resim değilse None döner.
    try:
        resim = Image.open(dosya)
        resim = ImageOps.exif_transpose(resim)   # yan çekilmiş telefon fotoğrafını düzelt
        resim = resim.convert("RGB")
    except Exception:
        return None

    resim.thumbnail((900, 900))   # en fazla 900x900 piksel, oran bozulmaz
    dosya_adi = f"urun-{urun_id}-{uuid.uuid4().hex[:8]}.jpg"
    resim.save(os.path.join(FOTO_KLASORU, dosya_adi), "JPEG", quality=82)
    return dosya_adi

def menu_hazirla():
    # Her kategori için bir kart hazırlar. Kartın fotoğrafı,
    # o kategoride fotoğrafı olan ilk ürünün fotoğrafıdır.
    urunler = urunleri_getir()
    menu = []
    for kod, ad in kategori_adlari.items():
        foto = None
        for u in urunler:
            if u["kategori"] == kod and u["foto"]:
                foto = u["foto"]
                break
        kategori_urunleri = [{"ad": u["ad"], "fiyat": u["fiyat"]} for u in urunler if u["kategori"] == kod]
        menu.append({"kod": kod, "ad": ad, "cumle": KATEGORI_CUMLELERI.get(kod, ""), "foto": foto, "urunler": kategori_urunleri})
    return menu

# ---------- SAYFALAR ----------

@app.route("/")
def anasayfa():
    return render_template("index.html", menu=menu_hazirla())


@app.route("/iletisim")
def iletisim():
    return render_template("iletisim.html")


# DEĞİŞTİ: Artık siparişi kaydedip teşekkür sayfasına YÖNLENDİRİYOR
@app.route("/siparis", methods=["GET", "POST"])
def siparis():
    if not SIPARIS_ACIK:
        return redirect(url_for("anasayfa"))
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
    if not SIPARIS_ACIK:
        return redirect(url_for("anasayfa"))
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
        f"Telefon: {s['telefon']}\n"
        f"Teslim: Dükkandan alacağım"
    )
    if gosterilecek["not"]:
        mesaj += f"\nNot: {gosterilecek['not']}"

    whatsapp_linki = f"https://wa.me/{WHATSAPP_NUMARASI}?text=" + quote(mesaj)

    return render_template("tesekkur.html", siparis=gosterilecek, whatsapp_linki=whatsapp_linki)


# ---------- YÖNETİM PANELİ ----------

@app.route("/giris", methods=["GET", "POST"])
def giris():
    if request.method == "POST":
        ip = ziyaretci_ip()

        if girisi_engelli_mi(ip):
            return render_template("giris.html", hata="Çok fazla yanlış deneme yapıldı. Lütfen 15 dakika sonra tekrar deneyin.")

        if hmac.compare_digest(request.form["sifre"].encode("utf-8"), PANEL_SIFRESI.encode("utf-8")):
            basarisiz_girisler.pop(ip, None)
            session["yonetici"] = True
            return redirect(url_for("panel"))

        basarisiz_giris_kaydet(ip)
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

@app.route("/panel/urunler")
def panel_urunler():
    if not yonetici_mi():
        return redirect(url_for("giris"))
    mesaj = session.pop("panel_mesaj", None)
    return render_template(
        "panel_urunler.html",
        urunler=tum_urunleri_getir(),
        kategori_adlari=kategori_adlari,
        mesaj=mesaj,
    )


@app.route("/panel/urun/<int:urun_id>", methods=["POST"])
def urun_kaydet(urun_id):
    if not yonetici_mi():
        return redirect(url_for("giris"))

    fiyat = fiyati_oku(request.form["fiyat"])
    if fiyat == "hatali":
        session["panel_mesaj"] = "Fiyat sadece rakamlardan oluşmalı. Değişiklik kaydedilmedi."
        return redirect(url_for("panel_urunler"))

    kategori = request.form.get("kategori")
    if kategori not in kategori_adlari:
        session["panel_mesaj"] = "Geçersiz kategori. Değişiklik kaydedilmedi."
        return redirect(url_for("panel_urunler"))

    aktif = 1 if "aktif" in request.form else 0
    urun_guncelle(urun_id, fiyat, aktif, kategori)
    session["panel_mesaj"] = "Ürün güncellendi."
    return redirect(url_for("panel_urunler"))


@app.route("/panel/urun/yeni", methods=["POST"])
def yeni_urun():
    if not yonetici_mi():
        return redirect(url_for("giris"))

    ad = request.form["ad"].strip()
    kategori = request.form["kategori"]
    fiyat = fiyati_oku(request.form["fiyat"])

    if ad == "" or kategori not in kategori_adlari or fiyat == "hatali":
        session["panel_mesaj"] = "Ürün eklenemedi. Adı, kategoriyi ve fiyatı kontrol edin."
        return redirect(url_for("panel_urunler"))

    urun_ekle(ad, fiyat, kategori)
    session["panel_mesaj"] = f"{ad} eklendi."
    return redirect(url_for("panel_urunler"))

@app.route("/panel/urun/<int:urun_id>/foto", methods=["POST"])
def urun_foto_yukle(urun_id):
    if not yonetici_mi():
        return redirect(url_for("giris"))

    urun = urun_getir(urun_id)
    dosya = request.files.get("foto")
    if urun is None or dosya is None or dosya.filename == "":
        session["panel_mesaj"] = "Lütfen bir fotoğraf seçin."
        return redirect(url_for("panel_urunler"))

    yeni_ad = fotografi_kaydet(dosya, urun_id)
    if yeni_ad is None:
        session["panel_mesaj"] = "Bu dosya açılamadı. Lütfen JPG ya da PNG bir fotoğraf seçin."
        return redirect(url_for("panel_urunler"))

    # Eski fotoğraf varsa sil, sunucuda yer kaplamasın
    if urun["foto"]:
        eski = os.path.join(FOTO_KLASORU, urun["foto"])
        if os.path.exists(eski):
            os.remove(eski)

    urun_fotosu_guncelle(urun_id, yeni_ad)
    session["panel_mesaj"] = f"{urun['ad']} fotoğrafı yüklendi."
    return redirect(url_for("panel_urunler"))

@app.route("/panel/urun/<int:urun_id>/foto/sil", methods=["POST"])
def urun_foto_sil(urun_id):
    if not yonetici_mi():
        return redirect(url_for("giris"))

    urun = urun_getir(urun_id)
    if urun is not None and urun["foto"]:
        dosya_yolu = os.path.join(FOTO_KLASORU, urun["foto"])
        if os.path.exists(dosya_yolu):
            os.remove(dosya_yolu)
        urun_fotosu_guncelle(urun_id, None)
        session["panel_mesaj"] = f"{urun['ad']} fotoğrafı kaldırıldı."

    return redirect(url_for("panel_urunler"))

@app.errorhandler(413)
def dosya_cok_buyuk(hata):
    session["panel_mesaj"] = "Fotoğraf çok büyük. En fazla 20 MB olabilir."
    return redirect(url_for("panel_urunler"))
# ---------- BAŞLAT ----------

veritabani_kur()


if __name__ == "__main__":
    app.run(debug=True)