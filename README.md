# Akıllı Kavşak: Kamerayla Araç Sayan Trafik Işığı

Kavşaktaki kamera görüntüsünden her koldaki araçları **OpenCV** ile sayar ve trafik ışığı
sürelerini **araç yoğunluğuna göre** ayarlar. Boş yol için kimse kırmızıda beklemez,
kalabalık yol daha uzun yeşil alır.

- Yüz ya da plaka **işlenmez**. Sadece "burada araç var mı, kaç tane" bilgisi çıkarılır (KVKK uyumlu).
- Ek donanım gerekmez. Var olan bir kavşak kamerası ve sıradan bir bilgisayar yeter.
  Bu yüzden pahalı sistemleri alamayan küçük belediyeler için uygundur.

![simülasyon](ekran_goruntuleri/simulasyon.png)

---

## 1. Kurulum (Windows, sadece bir kez)

1. **Python'u kur:** <https://www.python.org/downloads/> adresinden "Download Python" butonuna bas.
   Kurulumun **ilk ekranında en alttaki "Add python.exe to PATH" kutusunu işaretle**, sonra "Install Now".
2. Bu klasörü (`akilli_kavsak`) bilgisayarında bir yere koy, örneğin Masaüstü.
3. Klasördeki **`1_KURULUM.bat`** dosyasına çift tıkla. OpenCV ve numpy kurulur (internet gerekir, 1-2 dk).
   Ekranda "Kurulum bitti" yazınca kapat.

> Windows "Bilgisayarınız korundu" uyarısı verirse: **Ek bilgi → Yine de çalıştır**.
> PyCharm / Terminal (Windows, macOS, Linux) üzerinden kurmak istersen: `pip install -r requirements.txt` *(101 Kurulum ve Çalışma Ortamı)*

## 2. Çalıştırma

**`2_BASLAT.bat`** dosyasına çift tıkla, bir menü açılır:

| Seçim | Ne yapar |
|---|---|
| **1** | 4 kollu kavşak simülasyonu, **akıllı** ışık. Ana demo budur. |
| **2** | Aynı kavşak, bugünkü gibi **sabit süreli** ışık (fark görülsün diye) |
| **3** | İkisini arka planda 10 dakikalık trafikle yarıştırır, sonucu yazar ve grafik açar |
| **4** | **Gerçek** trafik videosunda araç tespiti ve sayma (`videolar/otoyol.avi`) |
| **5** | Bilgisayarın kamerasıyla canlı deneme |
| **6** | Kendi videon ya da kameran için şeritleri fareyle çiz |
| **7** | Simülasyon, MOG2 arka plan çıkarma ile (zayıflığını görmek için) |
| **8 / 9** | Karartılmış "gece" videosu: histogram eşitleme kapalı / açık |

Pencere açıkken: **Q** kapat, **P** duraklat, **M** akıllı/sabit mod değiştir, **+ / -** simülasyonu hızlandır/yavaşlat.

Komut satırından da çalışır (klasörün içinde `cmd` veya PyCharm terminali açıp): `python kavsak.py`, `python kavsak.py --karsilastir` vb.

## 3. Ekranda ne görüyorsun?

- **Renkli şeritler:** Her kolun bekleme bölgesi. Rengi o kolun ışığıdır (yeşil, sarı, kırmızı).
- **Turkuaz kutular:** OpenCV'nin bulduğu araçlar. "KUZEY: 6 araç" yazısı sayımdır.
- **Sağ panel:** Hangi kolun yeşil olduğu, kalan süre, her kolda kaç araç olduğu, kaç saniyedir
  beklediği ve o kola önerilen yeşil süresi.
- **Ön plan maskesi:** Bilgisayarın "gördüğü" şey. Beyaz lekeler araçlardır.

## 4. Nasıl çalışıyor? (Geleceği Yazanlar OpenCV 101–501 konularıyla)

Video okuma/yazma (`cv2.VideoCapture`, `cv2.VideoWriter`) ve ekrandaki tüm geometrik çizimler
(`cv2.rectangle`, `cv2.circle`, `cv2.line`, `cv2.polylines`, `cv2.putText`) *201 Temel OpenCV İşlemleri*
kapsamındadır. Simülasyonda gerçek kamera etkisi vermek için kareye Gauss gürültüsü eklenir
*(401 Görüntüye Gürültü Ekleme)*.

Her karede şu adımlar yapılır (`arac_sayici.py`):

1. **Gauss düzleştirme filtresi**: kamera gürültüsünü azaltır (`cv2.GaussianBlur`) *(301)*
2. **Arka plan çıkarma**: boş yolun görüntüsü ile o anki kare arasındaki fark (`cv2.absdiff`) *(301 Arka Plan Çıkarma)*.
   Boş yol görüntüsü, videodaki karelerin **medyanı** alınarak bulunur. Araçlar hep hareket
   ettiği için medyan "araçsız yol" olur.
3. **Eşikleme**: fark büyükse piksel beyaz (araç), değilse siyah (`cv2.threshold`) *(201 Eşikleme)*
4. **Morfolojik işlemler**: açma ile küçük noktalar silinir, kapama ile aracın içi doldurulur (`cv2.morphologyEx`) *(301)*
5. **İlgilenilen alan (ROI) ve görüntü konturları**: her kolun şerit maskesi çıkarılır (`cv2.bitwise_and`) ve her beyaz leke kontur olarak bulunur (`cv2.findContours`) *(301 İlgilenilen Alan & Görüntü Konturları)*
6. **Bölgeye göre sayma**: konturun alanı küçükse gürültüdür. Kuyrukta araçlar birbirine
   yapışırsa leke alanı tek araç alanına bölünerek kaç araç olduğu tahmin edilir.
7. **Arka planı güncelleme**: sadece araç olmayan pikseller yavaşça güncellenir (`cv2.accumulateWeighted`). Böylece güneş/bulut
   değişimine uyum sağlanır ama kırmızıda bekleyen araçlar arka plana karışıp kaybolmaz.

Ek ders teknikleri (seçenek olarak açılır):

- **Performans ölçütleri** *(201)*: `cv2.getTickCount` ve `cv2.getTickFrequency` ile kare başına işlem süresi (ms) ve FPS panelde yazar.
- **Hareketli nesnelerden arka plan çıkarma — MOG2** *(301)*: `--yontem mog2`.
  Kurması kolay ama kırmızıda uzun süre duran araçları "arka plan" sanıp unutuyor. Simülasyonda
  doğudaki 6 araçlık kuyruk 75 sn bekledikten sonra 0 araç sayıldı. Bu yüzden asıl yöntem olarak
  boş yol farkını kullanıyoruz. Sunumda iyi bir "neden bu yöntemi seçtik" örneği:
  `ekran_goruntuleri/mog2_karsilastirma.png`
- **Renk uzayı değiştirme ve histogram eşitleme** *(301)*: `--hist`. Görüntü `BGR → YCrCb` renk uzayına çevrilip parlaklık kanalına CLAHE histogram eşitleme uygulanarak karanlık görüntü aydınlatılır. Normal görüntüde 5 araç
  sayılan video karartılınca eşitleme olmadan 1, eşitlemeyle 4 araç sayıldı:
  `ekran_goruntuleri/gece_histogram.png`

Işık kararı (`isik_kontrol.py`):

- **Yeşil süresi = 6 sn + (araç sayısı × 2,5 sn)**, en fazla 40 sn
- Yeşil yanan kolda araç kalmadıysa yeşil **erken biter**
- Aracı olmayan kol **atlanır**
- Hiçbir kol 90 saniyeden uzun bekletilmez (adalet kuralı)
- Her yeşilden sonra 3 sn sarı + 2 sn tüm yönler kırmızı (güvenlik)

## 5. Sonuç (seçim 3: karşılaştırma)

Aynı rastgele trafikle (Kuzey yoğun, Batı az), 15 dakikalık simülasyon:

| | Sabit ışık (her kola 20 sn) | Akıllı ışık |
|---|---|---|
| Araç başına ortalama bekleme | 34,0 sn | **12,4 sn** |
| En uzun bekleme | 80,2 sn | **39,6 sn** |
| Geçen araç | 373 | **407** |
| Sonda kuyrukta kalan | 24 | **3** |

**Ortalama bekleme %64 azaldı.** Grafik: `ekran_goruntuleri/karsilastirma.png`.
(Bunu kendin üretmek için: `python kavsak.py --karsilastir --sure 900`)

![karşılaştırma](ekran_goruntuleri/karsilastirma.png)

## 6. Gerçek video ve kendi kameran

![gerçek video](ekran_goruntuleri/gercek_video.png)

- Seçim 4, gerçek bir yol videosunda iki şeridi ayrı ayrı sayar. Mor çizgiyi geçen araçları da sayar.
- **Kendi videon için:** videoyu `videolar` klasörüne koy, menüde **6**'yı seç ve yolu yaz
  (`videolar/videom.mp4`). Açılan pencerede her şeridin etrafına tıklayarak nokta koy,
  **ENTER**'a bas, siyah komut penceresine şeridin adını (KUZEY gibi) ve o alana kaç araç
  sığdığını yaz. (İstersen ardından 2 nokta tıklayıp **C** tuşuyla mor geçiş sayım çizgisi de ekleyebilirsin.)
  Bütün şeritler bitince **S** ile kaydet. Sonra:
  `python kavsak.py --video videolar/videom.mp4`
- **4 ayrı kamera/video** (her kol için bir tane):
  `python kavsak.py --video kuzey.mp4 --video guney.mp4 --video dogu.mp4 --video bati.mp4`
- **Canlı kamera (USB / laptop kamerası):** `python kavsak.py --kamera 0` (menüde 5).
  Program ilk 3 saniyede boş yolu öğrenir, o sırada kamerayı oynatma. Şeritleri çizmek için
  önce `python bolge_sec.py 0`. Kamera bulunamazsa `--kamera 1` dene.
- Kamera yolu **yukarıdan ve sabit** görmeli. Kamera sallanırsa arka plan çıkarma bozulur.
- Gece görüntüsü karanlıksa `--hist` ekle.

## 7. Ayarlar

`python kavsak.py --help` hepsini listeler. En işe yarayanlar:

- `--kuzey 0.3 --bati 0.01`: simülasyonda saniyede gelen araç sayısı (trafiği değiştir)
- `--sabit-sure 30`: sabit modda yeşil süresi
- `--esik 40`: gölgeleri araç sanıyorsa büyüt, araçları kaçırıyorsa küçült
- `--hist`: histogram eşitleme (gece)   `--yontem mog2`: MOG2 ile dene
- `--kaydet demo.mp4`: ekranı videoya kaydet (sunum için)

## 8. Sınırlamalar ve Gelecek Adımlar (dürüst olalım)

- 4 kollu kavşak bölümü **simülasyondur**: kavşağa gerçek kamera takamadığımız için tepeden bakan
  kameranın göreceği görüntüyü üretiyoruz. Ama ışık kontrolü araçların konumunu **bilmez**, sadece
  görüntüden OpenCV ile sayar. Gerçek kamerada da aynı kod çalışır.
- Arka plan çıkarma; gece, yağmur, güçlü gölge ve kamera titremesinde hata yapabilir. Bir sonraki adım
  olarak eğitim serisinin devamındaki **HOG ile Yaya Tespiti** *(401)* kullanılarak yaya geçidi önceliği ve
  **DNN / SSD Yöntemleriyle Gerçek Zamanlı Nesne Tanıma** *(501)* ile araç/ambulans türü ayrımı eklenebilir.
- Simülasyonda araçlar sadece düz gider, dönüş yoktur.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `kavsak.py` | Ana program: ekran, menü seçenekleri, karşılaştırma |
| `arac_sayici.py` | Görüntü işleme: arka plan çıkarma, kontur, sayma |
| `isik_kontrol.py` | Trafik ışığı karar mantığı (akıllı ve sabit) |
| `simulasyon.py` | 4 kollu kavşak simülasyonu (kamera görüntüsü üretir) |
| `bolge_sec.py` | Kendi videon için şeritleri fareyle çizme aracı |
| `bolgeler.json` | Videolardaki şerit bölgeleri |
| `videolar/otoyol.avi` | Örnek trafik videosu ([andrewssobral/simple_vehicle_counting](https://github.com/andrewssobral/simple_vehicle_counting) deposundan) |
