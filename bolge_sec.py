"""
BÖLGE (ŞERİT) ÇİZME ARACI
=========================
Kendi videon ya da kameran için hangi alanın "bir kavşak kolu / şerit" olduğunu
fareyle çizersin. Sonuç bolgeler.json dosyasına kaydedilir.

Kullanım:
  python bolge_sec.py videolar/benim_videom.mp4
  python bolge_sec.py 0            (0 = bilgisayarın kamerası)

Pencerede:
  Sol tık   : köşe noktası ekle (şeridin etrafını dolaşarak 4-6 nokta yeter)
  ENTER     : bölgeyi bitir -> komut penceresinde adını ve kaç araç sığdığını yaz
  C         : son eklenen bölgeye geçiş sayım çizgisi ekle (2 nokta seçip C'ye bas)
  Z         : son noktayı geri al
  S         : kaydet ve çık
  Q / ESC   : kaydetmeden çık
"""
import json
import os
import sys

import cv2
import numpy as np

if len(sys.argv) < 2:
    print(__doc__)
    sys.exit(1)

kaynak = sys.argv[1]
kamera_mi = kaynak.isdigit()
cap = cv2.VideoCapture(int(kaynak) if kamera_mi else kaynak)
if not cap.isOpened():
    print("HATA: acilamadi ->", kaynak)
    sys.exit(1)
if kamera_mi:
    for _ in range(10):
        cap.read()
else:
    toplam = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if toplam > 10:
        cap.set(cv2.CAP_PROP_POS_FRAMES, toplam // 3)
ok, kare = cap.read()
cap.release()
if not ok:
    print("HATA: kare okunamadi")
    sys.exit(1)

olcek = 720 / kare.shape[0] if kare.shape[0] < 500 else 1.0
goster = cv2.resize(kare, None, fx=olcek, fy=olcek)
anahtar = os.path.basename(kaynak)
dosya = "bolgeler.json"
if os.path.exists(dosya):
    with open(dosya, encoding="utf-8") as f:
        ayar = json.load(f)
else:
    ayar = {}
bolgeler = []
noktalar = []


def tikla(olay, x, y, *_):
    if olay == cv2.EVENT_LBUTTONDOWN:
        noktalar.append((int(x / olcek), int(y / olcek)))


cv2.namedWindow("Bolge sec")
cv2.setMouseCallback("Bolge sec", tikla)
print(__doc__)
while True:
    g = goster.copy()
    for b in bolgeler:
        p = (np.array(b["noktalar"]) * olcek).astype(np.int32)
        cv2.polylines(g, [p], True, (0, 255, 0), 2)
        cv2.putText(g, b["ad"], tuple(p.mean(axis=0).astype(int)), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (0, 255, 0), 2)
        if "cizgi" in b:
            c1, c2 = (np.array(b["cizgi"]) * olcek).astype(int)
            cv2.line(g, tuple(c1), tuple(c2), (255, 0, 255), 2)
    if noktalar:
        p = (np.array(noktalar) * olcek).astype(np.int32)
        cv2.polylines(g, [p], False, (0, 255, 255), 2)
        for q in p:
            cv2.circle(g, tuple(q), 4, (0, 0, 255), -1)
    cv2.putText(g, "Sol tik: nokta  ENTER: bitir  C: cizgi  Z: geri  S: kaydet  Q: cik", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
    cv2.imshow("Bolge sec", g)
    tus = cv2.waitKey(30) & 0xFF
    if tus in (13, 10) and len(noktalar) >= 3:
        ad = input("Bu bolgenin adi (or. KUZEY): ").strip() or f"KOL{len(bolgeler)+1}"
        try:
            sigar = float(input("Bu bolgeye arka arkaya kac arac sigar? (or. 5): ") or 5)
        except ValueError:
            sigar = 5
        alan = cv2.contourArea(np.array(noktalar, np.int32))
        bolgeler.append({"ad": ad.upper(), "noktalar": [list(n) for n in noktalar],
                         "arac_alani": round(alan / max(1, sigar))})
        print(f"  '{ad}' eklendi. (Istersen 2 nokta tiklayip C ile sayim cizgisi ekleyebilirsin.) Bitince S.")
        noktalar = []
    elif tus == ord("c") and len(noktalar) == 2 and bolgeler:
        bolgeler[-1]["cizgi"] = [list(n) for n in noktalar]
        print(f"  '{bolgeler[-1]['ad']}' icin gecis cizgisi eklendi.")
        noktalar = []
    elif tus == ord("z") and noktalar:
        noktalar.pop()
    elif tus == ord("s"):
        if bolgeler:
            ayar[anahtar] = {"bolgeler": bolgeler}
            with open(dosya, "w", encoding="utf-8") as f:
                json.dump(ayar, f, indent=2, ensure_ascii=False)
            print(f"Kaydedildi: {dosya}  ({anahtar} icin {len(bolgeler)} bolge)")
        break
    elif tus in (ord("q"), 27):
        break
cv2.destroyAllWindows()
