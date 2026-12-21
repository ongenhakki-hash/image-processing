import cv2
import numpy as np


class ArkaPlan:

    def __init__(self, ilk_kare, ogrenme_hizi=0.002):
        self.ort = ilk_kare.astype(np.float32)
        self.ogrenme_hizi = ogrenme_hizi

    @staticmethod
    def videodan_hesapla(video_yolu, ornek_sayisi=40, hist=False, karart=False):
        cap = cv2.VideoCapture(video_yolu)
        toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        kareler = []
        if toplam > 0:
            for i in np.linspace(0, toplam - 1, ornek_sayisi).astype(int):
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
                ok, kare = cap.read()
                if ok:
                    if karart:
                        kare = karanlik_yap(kare)
                    kareler.append(on_isle(kare, hist))
        cap.release()
        if not kareler:
            return None
        return ArkaPlan(np.median(np.array(kareler), axis=0).astype(np.uint8))

    def goruntu(self):
        return cv2.convertScaleAbs(self.ort)

    def guncelle(self, kare, on_plan_maskesi):
        bos_yerler = cv2.bitwise_not(on_plan_maskesi)
        cv2.accumulateWeighted(kare, self.ort, self.ogrenme_hizi, mask=bos_yerler)
        cv2.accumulateWeighted(kare, self.ort, self.ogrenme_hizi / 10, mask=on_plan_maskesi)

    @staticmethod
    def kameradan_hesapla(cap, kare_sayisi=60, hist=False, karart=False):
        kareler = []
        for _ in range(kare_sayisi):
            ok, kare = cap.read()
            if not ok:
                break
            if karart:
                kare = karanlik_yap(kare)
            kareler.append(on_isle(kare, hist))
        if not kareler:
            return None
        return ArkaPlan(np.median(np.array(kareler), axis=0).astype(np.uint8), ogrenme_hizi=0.005)


def karanlik_yap(kare):
    return cv2.convertScaleAbs(kare, alpha=0.3, beta=0)


_CLAHE = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))


def histogram_esitle(kare):
    ycrcb = cv2.cvtColor(kare, cv2.COLOR_BGR2YCrCb)
    y, cr, cb = cv2.split(ycrcb)
    y = _CLAHE.apply(y)
    return cv2.cvtColor(cv2.merge([y, cr, cb]), cv2.COLOR_YCrCb2BGR)


def on_isle(kare, hist=False):
    if hist:
        kare = histogram_esitle(kare)
    return cv2.GaussianBlur(kare, (5, 5), 0)


def on_plan_maskesi(kare, arka_plan, esik=30):
    b, g, r = cv2.split(cv2.absdiff(kare, arka_plan))
    fark = cv2.max(cv2.max(b, g), r)
    _, maske = cv2.threshold(fark, esik, 255, cv2.THRESH_BINARY)
    cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, cekirdek)
    maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, cekirdek, iterations=2)
    return maske


class OnPlanBulucu:

    def __init__(self, arka_plan, yontem="fark", esik=30, hist=False):
        self.arka = arka_plan
        self.yontem = yontem
        self.esik = esik
        self.hist = hist
        if yontem == "mog2":
            self.mog2 = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=25,
                                                           detectShadows=True)
            self.mog2.apply(arka_plan.goruntu(), learningRate=1.0)

    def bul(self, kare):
        islenmis = on_isle(kare, self.hist)
        if self.yontem == "mog2":
            maske = self.mog2.apply(islenmis)
            _, maske = cv2.threshold(maske, 200, 255, cv2.THRESH_BINARY)
            cekirdek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            maske = cv2.morphologyEx(maske, cv2.MORPH_OPEN, cekirdek)
            maske = cv2.morphologyEx(maske, cv2.MORPH_CLOSE, cekirdek, iterations=2)
        else:
            maske = on_plan_maskesi(islenmis, self.arka.goruntu(), self.esik)
            self.arka.guncelle(islenmis, maske)
        return maske

    def ad(self):
        a = "MOG2" if self.yontem == "mog2" else "Arka plan farki"
        return a + (" + Hist. esitleme" if self.hist else "")


class Bolge:

    def __init__(self, ad, noktalar, arac_alani=1500, min_alan=None):
        self.ad = ad
        self.noktalar = np.array(noktalar, dtype=np.int32)
        self.arac_alani = float(arac_alani)
        self.min_alan = min_alan if min_alan else self.arac_alani * 0.25
        self._maske = None
        self.adet = 0
        self.doluluk = 0.0
        self.kutular = []

    def _bolge_maskesi(self, sekil):
        if self._maske is None or self._maske.shape != sekil:
            self._maske = np.zeros(sekil, np.uint8)
            cv2.fillPoly(self._maske, [self.noktalar], 255)
            self._alan = max(1, cv2.countNonZero(self._maske))
        return self._maske

    def say(self, maske):
        b_maske = self._bolge_maskesi(maske.shape)
        icerde = cv2.bitwise_and(maske, b_maske)
        konturlar, _ = cv2.findContours(icerde, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        adet, kutular = 0, []
        for k in konturlar:
            alan = cv2.contourArea(k)
            if alan < self.min_alan:
                continue
            tahmini = max(1, int(round(alan / self.arac_alani)))
            adet += tahmini
            kutular.append((cv2.boundingRect(k), tahmini))
        self.adet = adet
        self.kutular = kutular
        self.doluluk = cv2.countNonZero(icerde) / self._alan
        return adet


class CizgiSayaci:

    def __init__(self, p1, p2, max_mesafe=40):
        self.p1 = np.array(p1, float)
        self.p2 = np.array(p2, float)
        self.max_mesafe = max_mesafe
        self.izler = {}
        self.sonraki_id = 0
        self.gecen = 0

    def _taraf(self, p):
        d = self.p2 - self.p1
        return np.sign(d[0] * (p[1] - self.p1[1]) - d[1] * (p[0] - self.p1[0]))

    def guncelle(self, kutular):
        merkezler = [np.array([x + w / 2, y + h / 2]) for (x, y, w, h), _ in kutular]
        yeni_izler = {}
        kullanilan = set()
        for iz_id, eski in self.izler.items():
            en_iyi, en_iyi_d = None, self.max_mesafe
            for i, m in enumerate(merkezler):
                if i in kullanilan:
                    continue
                d = np.linalg.norm(m - eski)
                if d < en_iyi_d:
                    en_iyi, en_iyi_d = i, d
            if en_iyi is not None:
                kullanilan.add(en_iyi)
                yeni = merkezler[en_iyi]
                if self._taraf(eski) != self._taraf(yeni) and self._taraf(yeni) != 0:
                    self.gecen += 1
                yeni_izler[iz_id] = yeni
        for i, m in enumerate(merkezler):
            if i not in kullanilan:
                yeni_izler[self.sonraki_id] = m
                self.sonraki_id += 1
        self.izler = yeni_izler
        return self.gecen
