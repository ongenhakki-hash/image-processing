import argparse
import json
import os
import time

import cv2
import numpy as np

from arac_sayici import ArkaPlan, Bolge, CizgiSayaci, OnPlanBulucu, karanlik_yap, on_isle
from isik_kontrol import IsikKontrol
import simulasyon as sim

PANEL_EN = 380
YESIL_R, SARI_R, KIRMIZI_R = (60, 200, 60), (0, 210, 255), (50, 50, 230)
RENK = {"YESIL": YESIL_R, "SARI": SARI_R, "KIRMIZI": KIRMIZI_R}
BEYAZ, GRI = (240, 240, 240), (150, 150, 150)
TR = str.maketrans("ÇĞİÖŞÜçğıöşü", "CGIOSUcgiosu")


def yaz(img, metin, xy, olcek=0.55, renk=BEYAZ, kalin=1, golge=True):
    metin = str(metin).translate(TR)
    if golge:
        cv2.putText(img, metin, xy, cv2.FONT_HERSHEY_SIMPLEX, olcek, (0, 0, 0), kalin + 2, cv2.LINE_AA)
    cv2.putText(img, metin, xy, cv2.FONT_HERSHEY_SIMPLEX, olcek, renk, kalin, cv2.LINE_AA)


def isik_ciz(img, x, y, durum, olcek=1.0):
    r = int(7 * olcek)
    cv2.rectangle(img, (x - r - 4, y - r - 4), (x + r + 4, y + 5 * r + 4), (20, 20, 20), -1)
    for i, ad in enumerate(["KIRMIZI", "SARI", "YESIL"]):
        renk = RENK[ad] if durum == ad else (55, 55, 55)
        cv2.circle(img, (x, y + i * 2 * r), r, renk, -1)


def bolgeleri_ciz(kare, bolgeler, kontrol, kutu_goster=True, olcek=1.0):
    katman = kare.copy()
    for b in bolgeler:
        cv2.fillPoly(katman, [(b.noktalar * olcek).astype(np.int32)], RENK[kontrol.isik(b.ad)])
    cv2.addWeighted(katman, 0.18, kare, 0.82, 0, kare)
    for b in bolgeler:
        cv2.polylines(kare, [(b.noktalar * olcek).astype(np.int32)], True, RENK[kontrol.isik(b.ad)], 2)
        if kutu_goster:
            for kutu, n in b.kutular:
                x, y, w, h = [int(v * olcek) for v in kutu]
                cv2.rectangle(kare, (x, y), (x + w, y + h), (255, 255, 0), 2)
                if n > 1:
                    yaz(kare, f"x{n}", (x, y - 3), 0.4, (255, 255, 0))


def panel_ciz(yukseklik, kontrol, bolgeler, mod_bilgi, maske=None, istatistik=None):
    p = np.full((yukseklik, PANEL_EN, 3), 30, np.uint8)

    def py(*a, **k):
        yaz(*a, golge=False, **k)

    py(p, "AKILLI KAVSAK", (15, 35), 0.85, BEYAZ, 2)
    mod = "AKILLI (yogunluga gore)" if kontrol.akilli else "SABIT SURELI"
    py(p, "Mod: " + mod, (15, 65), 0.5, (0, 255, 255) if kontrol.akilli else GRI)
    py(p, mod_bilgi, (15, 88), 0.45, GRI)

    aktif = kontrol.yonler[kontrol.aktif]
    py(p, f"Aktif kol: {aktif}  [{kontrol.faz}]", (15, 120), 0.55, RENK.get(kontrol.faz, BEYAZ))
    if kontrol.faz == "YESIL" and getattr(kontrol, "beklemede", False):
        py(p, "Kalan: diger kollar bos (beklemede)", (15, 145), 0.5)
    else:
        py(p, f"Kalan: {kontrol.kalan():4.1f} sn   Plan: {kontrol.yesil_suresi:4.1f} sn",
            (15, 145), 0.5)

    y = 180
    for baslik, bx in [("KOL", 15), ("ARAC", 135), ("ISIK", 192), ("BEKLEME", 228), ("YESIL", 312)]:
        py(p, baslik, (bx, y), 0.42, GRI)
    for b in bolgeler:
        y += 30
        d = kontrol.isik(b.ad)
        cv2.circle(p, (22, y - 5), 6, RENK[d], -1)
        py(p, b.ad[:13], (35, y), 0.45)
        py(p, f"{b.adet:3d}", (132, y), 0.6, (255, 255, 0), 2)
        py(p, d[:3], (195, y), 0.5, RENK[d])
        py(p, f"{kontrol.kirmizi_sure[b.ad]:5.0f}s", (240, y), 0.5)
        py(p, f"{kontrol.yesil_suresi_hesapla(b.adet) if kontrol.akilli else kontrol.sabit_yesil:3.0f}s",
            (315, y), 0.5, GRI)
        cv2.rectangle(p, (35, y + 6), (35 + int(300 * min(1, b.doluluk)), y + 9), (255, 255, 0), -1)
    y += 40
    py(p, f"Yesil = {kontrol.min_yesil}s + arac x {kontrol.arac_basi}s  (max {kontrol.max_yesil}s)"
        if kontrol.akilli else f"Her kola sabit {kontrol.sabit_yesil}s yesil", (15, y), 0.42, GRI)
    if istatistik:
        for satir in istatistik:
            y += 24
            py(p, satir, (15, y), 0.5)
    if maske is not None:
        y += 15
        max_h = yukseklik - y - 34
        boy = min(PANEL_EN - 30, max_h)
        if boy > 60:
            hedef_h = boy if maske.shape[0] == maske.shape[1] else max(1, int(boy * maske.shape[0] / maske.shape[1]))
            kucuk = cv2.resize(maske, (boy, hedef_h))
            h = min(kucuk.shape[0], max_h)
            py(p, "On plan maskesi (arka plan cikarma):", (15, y + 5), 0.42, GRI)
            p[y + 12:y + 12 + h, 15:15 + kucuk.shape[1]] = cv2.cvtColor(kucuk[:h], cv2.COLOR_GRAY2BGR)
    py(p, "Q:cik P:dur M:mod +/-:hiz", (15, yukseklik - 12), 0.45, GRI)
    return p


def simulasyon_calistir(args, akilli, ekran=True, kaydet=None, sure=None, sessiz=False):
    if not ekran and sure is None:
        sure = 60.0
        if not sessiz:
            print("Bilgi: --ekransiz modda --sure verilmedigi icin 60 sn calistiriliyor.")
    oranlar = {"KUZEY": args.kuzey, "GUNEY": args.guney, "DOGU": args.dogu, "BATI": args.bati}
    kavsak = sim.Kavsak(oranlar, tohum=args.tohum)
    kontrol = IsikKontrol(list(sim.YONLER), akilli=akilli, sabit_yesil=args.sabit_sure)
    bolgeler = [Bolge(ad, n, arac_alani=sim.ARAC_BOY * sim.ARAC_EN) for ad, n in sim.bolgeler().items()]

    fps = 20.0
    dt = 1.0 / fps
    hiz = args.hiz
    arka = ArkaPlan(on_isle(kavsak.ciz(), args.hist))
    bulucu = OnPlanBulucu(arka, args.yontem, args.esik, args.hist)
    olcum_ms = 0.0
    yazici = None
    duraklat = False
    kare_no = 0
    try:
        while True:
            bas = time.time()
            if not duraklat:
                for _ in range(max(1, int(hiz))):
                    kare = kavsak.ciz()
                    t0 = cv2.getTickCount()
                    maske = bulucu.bul(kare)
                    sayim = {b.ad: b.say(maske) for b in bolgeler}
                    ms = (cv2.getTickCount() - t0) / cv2.getTickFrequency() * 1000
                    olcum_ms = 0.9 * olcum_ms + 0.1 * ms if olcum_ms else ms
                    kontrol.guncelle(dt, sayim)
                    kavsak.adim(dt, kontrol.isik)
                    kare_no += 1
            if sure and kavsak.zaman >= sure:
                break
            if not ekran and not kaydet:
                continue

            goster = kare.copy()
            bolgeleri_ciz(goster, bolgeler, kontrol)
            M, Y = sim.MERKEZ, sim.YOL_YARI
            konumlar = {"KUZEY": (M - Y - 30, M - Y - 75), "GUNEY": (M + Y + 30, M + Y + 20),
                        "BATI": (M - Y - 30, M + Y + 20), "DOGU": (M + Y + 30, M - Y - 75)}
            for b in bolgeler:
                x, y = konumlar[b.ad]
                isik_ciz(goster, x, y, kontrol.isik(b.ad))
            etiket = {"KUZEY": (M - Y - 5, 25), "GUNEY": (M + 5, sim.BOYUT - 15),
                      "BATI": (10, M + Y + 25), "DOGU": (sim.BOYUT - 160, M - Y - 10)}
            for b in bolgeler:
                yaz(goster, f"{b.ad}: {b.adet} arac", etiket[b.ad], 0.6, (255, 255, 0), 2)

            gecikme = kavsak.gecikmeler + kavsak.bekleyen_araclar()
            ist = [f"Sure: {kavsak.zaman:6.0f} sn",
                   f"Gecen arac: {sum(kavsak.gecen_sayisi.values())}",
                   f"Ort. bekleme: {np.mean(gecikme) if gecikme else 0:5.1f} sn / arac",
                   f"Islem: {olcum_ms:.1f} ms/kare ({1000 / max(olcum_ms, 0.01):.0f} FPS)",
                   f"Yontem: {bulucu.ad()}"]
            ekran_kare = np.hstack([goster, panel_ciz(sim.BOYUT, kontrol, bolgeler,
                                                      f"Simulasyon  x{hiz:g} hiz", maske, ist)])
            if kaydet:
                if yazici is None:
                    h, w = ekran_kare.shape[:2]
                    yazici = cv2.VideoWriter(kaydet, cv2.VideoWriter_fourcc(*"mp4v"), fps / max(1, int(hiz)), (w, h))
                yazici.write(ekran_kare)
            if ekran:
                cv2.imshow("Akilli Kavsak", ekran_kare)
                bekle = max(1, int(1000 * (dt - (time.time() - bas))))
                tus = cv2.waitKey(bekle) & 0xFF
                if tus in (ord("q"), 27):
                    break
                if tus == ord("p"):
                    duraklat = not duraklat
                if tus == ord("m"):
                    kontrol.mod_degistir()
                if tus in (ord("+"), ord("=")):
                    hiz = min(16, hiz * 2)
                if tus == ord("-"):
                    hiz = max(1, hiz / 2)
                if cv2.getWindowProperty("Akilli Kavsak", cv2.WND_PROP_VISIBLE) < 1:
                    break
    finally:
        if yazici:
            yazici.release()
        if ekran:
            cv2.destroyAllWindows()
    tum = kavsak.gecikmeler + kavsak.bekleyen_araclar()
    return {
        "gecen": sum(kavsak.gecen_sayisi.values()),
        "ort_bekleme": float(np.mean(tum)) if tum else 0.0,
        "max_bekleme": float(np.max(tum)) if tum else 0.0,
        "kuyrukta_kalan": len(kavsak.bekleyen_araclar()),
    }


def karsilastir(args):
    sure = args.sure or 600
    print(f"\n{sure} saniyelik (simulasyon zamani) trafik iki yontemle calistiriliyor...")
    print(f"Gelis oranlari (arac/dk): KUZEY {args.kuzey*60:.0f}, GUNEY {args.guney*60:.0f}, "
          f"DOGU {args.dogu*60:.0f}, BATI {args.bati*60:.0f}\n")
    s = simulasyon_calistir(args, akilli=False, ekran=False, sure=sure)
    print("  SABIT  bitti.")
    a = simulasyon_calistir(args, akilli=True, ekran=False, sure=sure)
    print("  AKILLI bitti.\n")
    satirlar = [
        ("Ortalama bekleme (sn/arac)", s["ort_bekleme"], a["ort_bekleme"]),
        ("En uzun bekleme (sn)", s["max_bekleme"], a["max_bekleme"]),
        ("Gecen arac sayisi", s["gecen"], a["gecen"]),
        ("Sonda kuyrukta kalan", s["kuyrukta_kalan"], a["kuyrukta_kalan"]),
    ]
    print(f"{'':30s}{'SABIT':>10s}{'AKILLI':>10s}")
    for ad, x, y in satirlar:
        print(f"{ad:30s}{x:10.1f}{y:10.1f}")
    if s["ort_bekleme"] > 0:
        kazanc = 100 * (s["ort_bekleme"] - a["ort_bekleme"]) / s["ort_bekleme"]
        print(f"\n==> Akilli isik ortalama beklemeyi %{kazanc:.0f} azaltti.")
    g = np.full((420, 640, 3), 255, np.uint8)
    yaz(g, "Arac basina ortalama bekleme (sn)", (20, 35), 0.7, (30, 30, 30), 2)
    enb = max(s["ort_bekleme"], a["ort_bekleme"], 1)
    for i, (ad, v, r) in enumerate([("SABIT", s["ort_bekleme"], (80, 80, 200)),
                                    ("AKILLI", a["ort_bekleme"], (60, 170, 60))]):
        x = 140 + i * 220
        h = int(300 * v / enb)
        cv2.rectangle(g, (x, 380 - h), (x + 140, 380), r, -1)
        yaz(g, f"{v:.1f} sn", (x + 25, 370 - h), 0.8, (30, 30, 30), 2)
        yaz(g, ad, (x + 35, 405), 0.7, (30, 30, 30), 2)
    cv2.imwrite("karsilastirma.png", g)
    print("Grafik kaydedildi: karsilastirma.png")


def video_calistir(args):
    kaynaklar = [int(args.kamera)] if args.kamera is not None else args.video
    ayar = {}
    if os.path.exists(args.bolgeler):
        with open(args.bolgeler, encoding="utf-8") as f:
            ayar = json.load(f)

    akislar = []
    tum_bolgeler = []
    for k in kaynaklar:
        cap = cv2.VideoCapture(k)
        if not cap.isOpened():
            print(f"HATA: '{k}' acilamadi. Dosya yolu dogru mu?")
            for a in akislar:
                a["cap"].release()
            return
        ok, ilk = cap.read()
        if not ok:
            print(f"HATA: '{k}' kare okunamadi.")
            cap.release()
            for a in akislar:
                a["cap"].release()
            return
        anahtar = os.path.basename(str(k))
        tanim = ayar.get(anahtar)
        h, w = ilk.shape[:2]
        if tanim is None:
            print(f"UYARI: '{anahtar}' icin {args.bolgeler} icinde bolge yok; tum goruntu tek bolge sayiliyor.")
            print("       Kendi seritlerini cizmek icin:  python bolge_sec.py " + str(k))
            tanim = {"bolgeler": [{"ad": f"KOL{len(tum_bolgeler)+1}",
                                   "noktalar": [[0, 0], [w, 0], [w, h], [0, h]],
                                   "arac_alani": w * h / 40}]}
        bolgeler, cizgiler = [], []
        mevcut = [x.ad for x in tum_bolgeler]
        for b in tanim["bolgeler"]:
            ad = b["ad"]
            if ad in mevcut or ad in [x.ad for x in bolgeler]:
                ad = f"{ad} {len(akislar) + 1}"
            bol = Bolge(ad, b["noktalar"], b.get("arac_alani", 1500), b.get("min_alan"))
            bolgeler.append(bol)
            cizgiler.append(CizgiSayaci(*b["cizgi"]) if "cizgi" in b else None)
        tum_bolgeler += bolgeler
        arka = None
        if isinstance(k, str):
            arka = ArkaPlan.videodan_hesapla(k, hist=args.hist, karart=args.karanlik)
        if arka is None:
            print("Kamera: arka plan ogreniliyor (3 sn), lutfen kamerayi oynatmayin...")
            arka = ArkaPlan.kameradan_hesapla(cap, hist=args.hist, karart=args.karanlik)
        if arka is None:
            print(f"HATA: '{k}' icin arka plan olusturulamadi.")
            cap.release()
            for a in akislar:
                a["cap"].release()
            return
        bulucu = OnPlanBulucu(arka, args.yontem, args.esik, args.hist)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        akislar.append(dict(cap=cap, kaynak=k, bolgeler=bolgeler, cizgiler=cizgiler,
                            bulucu=bulucu, fps=fps if fps < 200 else 25, son=ilk, maske=None))

    kontrol = IsikKontrol([b.ad for b in tum_bolgeler], akilli=not args.sabit,
                          sabit_yesil=args.sabit_sure)
    dt = 1.0 / akislar[0]["fps"]
    yazici, duraklat, gecen_zaman, olcum_ms = None, False, 0.0, 0.0
    hucre_h = 720 if len(akislar) == 1 else 360
    try:
        while True:
            bas = time.time()
            if not duraklat:
                bitti = False
                for a in akislar:
                    ok, kare = a["cap"].read()
                    if not ok:
                        if isinstance(a["kaynak"], int) or (args.ekransiz and not args.sure):
                            bitti = True
                            break
                        a["cap"].set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ok, kare = a["cap"].read()
                        if not ok:
                            bitti = True
                            break
                    if args.karanlik:
                        kare = karanlik_yap(kare)
                    t0 = cv2.getTickCount()
                    maske = a["bulucu"].bul(kare)
                    for b, c in zip(a["bolgeler"], a["cizgiler"]):
                        b.say(maske)
                        if c:
                            c.guncelle(b.kutular)
                    ms = (cv2.getTickCount() - t0) / cv2.getTickFrequency() * 1000
                    olcum_ms = 0.9 * olcum_ms + 0.1 * ms if olcum_ms else ms
                    a["son"], a["maske"] = kare, maske
                if bitti:
                    break
                kontrol.guncelle(dt, {b.ad: b.adet for b in tum_bolgeler})
                gecen_zaman += dt
                if args.sure and gecen_zaman >= args.sure:
                    break

            hucreler = []
            for a in akislar:
                olcek = hucre_h / a["son"].shape[0]
                g = cv2.resize(a["son"], (int(a["son"].shape[1] * olcek), hucre_h))
                bolgeleri_ciz(g, a["bolgeler"], kontrol, olcek=olcek)
                for b, c in zip(a["bolgeler"], a["cizgiler"]):
                    if c:
                        cv2.line(g, tuple((c.p1 * olcek).astype(int)), tuple((c.p2 * olcek).astype(int)),
                                 (255, 0, 255), 2)
                    mx, my = (b.noktalar.mean(axis=0) * olcek).astype(int)
                    yaz(g, f"{b.ad}: {b.adet} arac", (int(mx) - 80, int(my) + 8), 0.7, (255, 255, 0), 2)
                hucreler.append(g)
            if len(hucreler) == 1:
                sol = hucreler[0]
            else:
                gen = max(h.shape[1] for h in hucreler)
                hucreler = [cv2.copyMakeBorder(h, 0, 0, 0, gen - h.shape[1], cv2.BORDER_CONSTANT)
                            for h in hucreler]
                while len(hucreler) < 4:
                    hucreler.append(np.zeros_like(hucreler[0]))
                sol = np.vstack([np.hstack(hucreler[:2]), np.hstack(hucreler[2:4])])
            ist = [f"Islem: {olcum_ms:.1f} ms/kare ({1000 / max(olcum_ms, 0.01):.0f} FPS)",
                   f"Yontem: {akislar[0]['bulucu'].ad()}"]
            for a in akislar:
                for b, c in zip(a["bolgeler"], a["cizgiler"]):
                    if c:
                        ist.append(f"{b.ad}: cizgiden gecen {c.gecen}")
            ekran_kare = np.hstack([sol, panel_ciz(sol.shape[0], kontrol, tum_bolgeler,
                                                   "Gercek goruntu", akislar[0]["maske"], ist)])
            if args.kaydet:
                if yazici is None:
                    h, w = ekran_kare.shape[:2]
                    yazici = cv2.VideoWriter(args.kaydet, cv2.VideoWriter_fourcc(*"mp4v"), 1 / dt, (w, h))
                yazici.write(ekran_kare)
            if not args.ekransiz:
                cv2.imshow("Akilli Kavsak", ekran_kare)
                tus = cv2.waitKey(max(1, int(1000 * (dt - (time.time() - bas))))) & 0xFF
                if tus in (ord("q"), 27):
                    break
                if tus == ord("p"):
                    duraklat = not duraklat
                if tus == ord("m"):
                    kontrol.mod_degistir()
                if cv2.getWindowProperty("Akilli Kavsak", cv2.WND_PROP_VISIBLE) < 1:
                    break
    finally:
        if yazici:
            yazici.release()
        for a in akislar:
            a["cap"].release()
        if not args.ekransiz:
            cv2.destroyAllWindows()


def main():
    ap = argparse.ArgumentParser(description="Akilli Kavsak - goruntu isleme ile dinamik trafik isigi")
    ap.add_argument("--sabit", action="store_true", help="sabit sureli isik (karsilastirma icin)")
    ap.add_argument("--karsilastir", action="store_true", help="sabit vs akilli bekleme kiyasi")
    ap.add_argument("--video", action="append", help="trafik videosu (4 kola kadar tekrar verilebilir)")
    ap.add_argument("--kamera", help="kamera numarasi, genelde 0")
    ap.add_argument("--bolgeler", default="bolgeler.json", help="serit bolgeleri dosyasi")
    ap.add_argument("--esik", type=int, default=30, help="arka plan farki esigi")
    ap.add_argument("--yontem", choices=["fark", "mog2"], default="fark",
                    help="arka plan cikarma yontemi: fark (varsayilan) ya da mog2")
    ap.add_argument("--hist", action="store_true",
                    help="histogram esitleme (gece / karanlik goruntu icin)")
    ap.add_argument("--karanlik", action="store_true",
                    help="videoyu yapay olarak karartir (gece denemesi icin)")
    ap.add_argument("--sabit-sure", type=float, default=20, help="sabit modda yesil suresi (sn)")
    ap.add_argument("--kuzey", type=float, default=0.22, help="kuzeyden saniyede gelen arac")
    ap.add_argument("--guney", type=float, default=0.15)
    ap.add_argument("--dogu", type=float, default=0.06)
    ap.add_argument("--bati", type=float, default=0.03)
    ap.add_argument("--tohum", type=int, default=7, help="rastgelelik tohumu (ayni trafik icin)")
    ap.add_argument("--hiz", type=float, default=1, help="simulasyon hizi carpani")
    ap.add_argument("--sure", type=float, help="kac saniye calissin")
    ap.add_argument("--kaydet", help="ekran goruntusunu mp4 olarak kaydet")
    ap.add_argument("--ekransiz", action="store_true", help="pencere acma (sadece kaydet)")
    args = ap.parse_args()

    if args.karsilastir:
        karsilastir(args)
    elif args.video or args.kamera is not None:
        video_calistir(args)
    else:
        sonuc = simulasyon_calistir(args, akilli=not args.sabit, ekran=not args.ekransiz,
                                    kaydet=args.kaydet, sure=args.sure)
        print("Sonuc:", {k: round(v, 1) for k, v in sonuc.items()})


if __name__ == "__main__":
    main()
