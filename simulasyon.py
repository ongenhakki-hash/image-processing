import random
import cv2
import numpy as np

BOYUT = 720
MERKEZ = BOYUT // 2
YOL_YARI = 70
SERIT = YOL_YARI // 2
ARAC_BOY, ARAC_EN = 38, 22
ARALIK = 14
HIZ = 130.0
IVME = 90.0
DUR_CIZGISI = MERKEZ - YOL_YARI - 6

YONLER = {
    "KUZEY": ((MERKEZ - SERIT, -ARAC_BOY), (0, 1)),
    "GUNEY": ((MERKEZ + SERIT, BOYUT + ARAC_BOY), (0, -1)),
    "BATI":  ((-ARAC_BOY, MERKEZ + SERIT), (1, 0)),
    "DOGU":  ((BOYUT + ARAC_BOY, MERKEZ - SERIT), (-1, 0)),
}
DUR_MESAFESI = ARAC_BOY + DUR_CIZGISI
CIKIS_MESAFESI = BOYUT + 3 * ARAC_BOY

RENKLER = [(40, 40, 200), (200, 80, 30), (30, 160, 220), (240, 240, 240),
           (25, 25, 25), (40, 140, 40), (150, 50, 150), (0, 200, 255)]


def bolgeler():
    u = 290
    a, b = MERKEZ - YOL_YARI, MERKEZ + YOL_YARI
    s1, s2 = DUR_CIZGISI - 2, DUR_CIZGISI - u
    return {
        "KUZEY": [(a + 2, s2), (MERKEZ - 2, s2), (MERKEZ - 2, s1), (a + 2, s1)],
        "GUNEY": [(MERKEZ + 2, BOYUT - s1), (b - 2, BOYUT - s1), (b - 2, BOYUT - s2), (MERKEZ + 2, BOYUT - s2)],
        "BATI":  [(s2, MERKEZ + 2), (s1, MERKEZ + 2), (s1, b - 2), (s2, b - 2)],
        "DOGU":  [(BOYUT - s1, a + 2), (BOYUT - s2, a + 2), (BOYUT - s2, MERKEZ - 2), (BOYUT - s1, MERKEZ - 2)],
    }


class Arac:
    def __init__(self, yon, gelis_zamani, renk):
        self.yon = yon
        self.s = 0.0
        self.gelis = gelis_zamani
        self.renk = renk
        self.gecti = False
        self.v = HIZ

    def konum(self):
        (x0, y0), (dx, dy) = YONLER[self.yon]
        return x0 + dx * self.s, y0 + dy * self.s


class Kavsak:
    def __init__(self, gelis_oranlari, tohum=1):
        self.oran = gelis_oranlari
        self.rnd = random.Random(tohum)
        self.araclar = {y: [] for y in YONLER}
        self.bekleyen_giris = {y: [] for y in YONLER}
        self.zaman = 0.0
        self.sonraki_gelis = {y: self._sonraki(y) for y in YONLER}
        self.gecikmeler = []
        self.gecen_sayisi = {y: 0 for y in YONLER}
        self.zemin = self._zemin_ciz()
        nr = np.random.RandomState(tohum)
        self._gurultu = [nr.normal(0, 4, (BOYUT, BOYUT, 3)).astype(np.int16) for _ in range(6)]
        self._kare_no = 0

    def _sonraki(self, y):
        o = self.oran.get(y, 0)
        return self.zaman + (self.rnd.expovariate(o) if o > 0 else 1e9)

    def _zemin_ciz(self):
        z = np.full((BOYUT, BOYUT, 3), (70, 120, 80), np.uint8)
        a, b = MERKEZ - YOL_YARI, MERKEZ + YOL_YARI
        cv2.rectangle(z, (a, 0), (b, BOYUT), (85, 85, 85), -1)
        cv2.rectangle(z, (0, a), (BOYUT, b), (85, 85, 85), -1)
        for t in range(0, BOYUT, 40):
            if not (a - 10 < t < b + 10):
                cv2.line(z, (MERKEZ, t), (MERKEZ, t + 20), (200, 200, 200), 2)
                cv2.line(z, (t, MERKEZ), (t + 20, MERKEZ), (200, 200, 200), 2)
        d = DUR_CIZGISI
        cv2.line(z, (a, d), (MERKEZ, d), (255, 255, 255), 4)
        cv2.line(z, (MERKEZ, BOYUT - d), (b, BOYUT - d), (255, 255, 255), 4)
        cv2.line(z, (d, MERKEZ), (d, b), (255, 255, 255), 4)
        cv2.line(z, (BOYUT - d, a), (BOYUT - d, MERKEZ), (255, 255, 255), 4)
        return z

    def adim(self, dt, isik_fonk):
        self.zaman += dt
        for y in YONLER:
            while self.zaman >= self.sonraki_gelis[y]:
                self.bekleyen_giris[y].append(self.sonraki_gelis[y])
                self.sonraki_gelis[y] = self._sonraki(y)
            liste = self.araclar[y]
            if self.bekleyen_giris[y] and (not liste or liste[-1].s > ARAC_BOY + ARALIK):
                gelis = self.bekleyen_giris[y].pop(0)
                liste.append(Arac(y, gelis, self.rnd.choice(RENKLER)))

            yesil = isik_fonk(y) == "YESIL"
            onceki = None
            for arac in liste:
                hedef = arac.s + min(HIZ, arac.v + IVME * dt) * dt
                if not arac.gecti and not yesil:
                    hedef = min(hedef, DUR_MESAFESI)
                if onceki is not None:
                    hedef = min(hedef, onceki.s - ARAC_BOY - ARALIK)
                yeni = max(arac.s, hedef)
                arac.v = (yeni - arac.s) / dt
                arac.s = yeni
                if not arac.gecti and arac.s > DUR_MESAFESI + 1:
                    arac.gecti = True
                    serbest = DUR_MESAFESI / HIZ
                    self.gecikmeler.append(max(0.0, self.zaman - arac.gelis - serbest))
                    self.gecen_sayisi[y] += 1
                onceki = arac
            self.araclar[y] = [a for a in liste if a.s < CIKIS_MESAFESI]

    def bekleyen_araclar(self):
        serbest = DUR_MESAFESI / HIZ
        sonuc = []
        for y in YONLER:
            for a in self.araclar[y]:
                if not a.gecti:
                    sonuc.append(max(0.0, self.zaman - a.gelis - serbest))
            sonuc += [max(0.0, self.zaman - g - serbest) for g in self.bekleyen_giris[y]]
        return sonuc

    def ciz(self, gurultu=True):
        kare = self.zemin.copy()
        for y, liste in self.araclar.items():
            (_, _), (dx, dy) = YONLER[y]
            for a in liste:
                x, yy = a.konum()
                arka_x, arka_y = x - dx * ARAC_BOY, yy - dy * ARAC_BOY
                yan_x, yan_y = abs(dy) * ARAC_EN / 2, abs(dx) * ARAC_EN / 2
                p1 = (int(min(x, arka_x) - yan_x), int(min(yy, arka_y) - yan_y))
                p2 = (int(max(x, arka_x) + yan_x), int(max(yy, arka_y) + yan_y))
                cv2.rectangle(kare, p1, p2, a.renk, -1)
                cx, cy = x - dx * 12, yy - dy * 12
                cv2.circle(kare, (int(cx), int(cy)), 6, (40, 30, 20), -1)
        if gurultu:
            self._kare_no += 1
            n = self._gurultu[self._kare_no % len(self._gurultu)]
            parlaklik = int(6 * np.sin(self.zaman / 7.0))
            kare = np.clip(kare.astype(np.int16) + n + parlaklik, 0, 255).astype(np.uint8)
        return kare
