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
    