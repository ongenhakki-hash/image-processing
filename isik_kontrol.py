YESIL, SARI, KIRMIZI = "YESIL", "SARI", "TUM KIRMIZI"


class IsikKontrol:
    def __init__(self, yonler, akilli=True,
                 min_yesil=6, max_yesil=40, arac_basi=2.5,
                 sabit_yesil=20, sari=3, tum_kirmizi=2, max_bekleme=90):
        self.yonler = list(yonler)
        self.akilli = akilli
        self.min_yesil, self.max_yesil, self.arac_basi = min_yesil, max_yesil, arac_basi
        self.sabit_yesil, self.sari, self.tum_kirmizi = sabit_yesil, sari, tum_kirmizi
        self.max_bekleme = max_bekleme

        self.aktif = 0
        self.faz = YESIL
        self.faz_gecen = 0.0
        self.yesil_suresi = min_yesil if akilli else sabit_yesil
        self.beklemede = False
        self.kirmizi_sure = {y: 0.0 for y in self.yonler}
        self.son_sayim = {y: 0 for y in self.yonler}

    def mod_degistir(self):
        self.akilli = not self.akilli
        self.beklemede = False
        if self.faz == YESIL:
            aktif_yon = self.yonler[self.aktif]
            self.yesil_suresi = (self.yesil_suresi_hesapla(self.son_sayim.get(aktif_yon, 0))
                                 if self.akilli else self.sabit_yesil)

    def yesil_suresi_hesapla(self, adet):
        sure = self.min_yesil + adet * self.arac_basi
        return max(self.min_yesil, min(self.max_yesil, sure))

    def isik(self, yon):
        i = self.yonler.index(yon)
        if i == self.aktif and self.faz in (YESIL, SARI):
            return self.faz
        return "KIRMIZI"

    def kalan(self):
        if self.faz == YESIL:
            return max(0.0, self.yesil_suresi - self.faz_gecen)
        if self.faz == SARI:
            return max(0.0, self.sari - self.faz_gecen)
        return max(0.0, self.tum_kirmizi - self.faz_gecen)

    def _sonraki_kol(self):
        n = len(self.yonler)
        if not self.akilli:
            return (self.aktif + 1) % n
        bekleyenler = [i for i, y in enumerate(self.yonler)
                       if i != self.aktif and self.son_sayim[y] > 0
                       and self.kirmizi_sure[y] >= self.max_bekleme]
        if bekleyenler:
            return max(bekleyenler, key=lambda i: self.kirmizi_sure[self.yonler[i]])
        for adim in range(1, n + 1):
            i = (self.aktif + adim) % n
            if self.son_sayim[self.yonler[i]] > 0:
                return i
        return self.aktif

    def guncelle(self, dt, sayimlar):
        self.son_sayim = dict(sayimlar)
        self.faz_gecen += dt
        for i, y in enumerate(self.yonler):
            if self.isik(y) == "KIRMIZI":
                self.kirmizi_sure[y] += dt
            else:
                self.kirmizi_sure[y] = 0.0

        aktif_yon = self.yonler[self.aktif]
        if self.faz == YESIL:
            if self.akilli:
                self.yesil_suresi = max(self.yesil_suresi,
                                        min(self.yesil_suresi_hesapla(sayimlar[aktif_yon]),
                                            self.max_yesil))
                bos = sayimlar[aktif_yon] == 0 and self.faz_gecen >= self.min_yesil
                baskasi_bekliyor = any(sayimlar[y] > 0 for y in self.yonler if y != aktif_yon)
                if bos and baskasi_bekliyor:
                    self._faza_gec(SARI)
                    return
            if self.faz_gecen >= self.yesil_suresi:
                if self.akilli and self._sonraki_kol() == self.aktif:
                    self.yesil_suresi = self.faz_gecen + 1
                    self.beklemede = True
                    return
                self._faza_gec(SARI)
        elif self.faz == SARI and self.faz_gecen >= self.sari:
            self._faza_gec(KIRMIZI)
        elif self.faz == KIRMIZI and self.faz_gecen >= self.tum_kirmizi:
            self.aktif = self._sonraki_kol()
            yeni = self.yonler[self.aktif]
            self.yesil_suresi = (self.yesil_suresi_hesapla(sayimlar[yeni])
                                 if self.akilli else self.sabit_yesil)
            self._faza_gec(YESIL)

    def _faza_gec(self, faz):
        self.faz = faz
        self.faz_gecen = 0.0
        self.beklemede = False
