const sekmeler = document.querySelectorAll(".sekme");
const kartlar = document.querySelectorAll(".kart");

sekmeler.forEach(function (sekme) {
    sekme.addEventListener("click", function () {
        const secilen = sekme.dataset.kategori;

        sekmeler.forEach(function (s) {
            s.classList.remove("aktif");
        });

        kartlar.forEach(function (kart) {
            
            if (secilen === "hepsi" || kart.dataset.kategori === secilen) {
                kart.style.display = "";
            } else {
                kart.style.display = "none";
            }
        });
    });
});

const selam = document.getElementById("selam");

if (selam) {
    const saat = new Date().getHours();
    let yazi;

    if (saat < 5) {
        yazi = "İyi geceler, açığız";
    } else if (saat < 11) {
        yazi = "Günaydın, açığız";
    } else if (saat < 17) {
        yazi = "İyi günler, açığız";
    } else if (saat < 22) {
        yazi = "İyi akşamlar, açığız";
    } else {
        yazi = "İyi geceler, açığız";
    }

    selam.textContent = yazi;
}