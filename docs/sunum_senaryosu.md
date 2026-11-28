# Final sunumu — 5 dakikalık canlı gösterim senaryosu

> Bu senaryodaki akış sayıları, uygulamanın şu anki modeliyle (12. hafta, 28.11.2026) demo
> dosyalarında **gerçekten** alınan sonuçlardır. Model yeniden eğitilirse sayılar değişebilir;
> sunumda ekranda ne görünüyorsa o okunur.

## Sunumdan önce (5 dakika önce, sahneye çıkmadan)

1. Proje klasöründe **`baslat.bat`** dosyasına çift tıklayın. Siyah pencere açılır ve tarayıcıda
   `http://localhost:8501` adresi kendiliğinden açılır. Siyah pencereyi **kapatmayın**; yalnızca
   küçültün.
2. Tarayıcıyı tam ekran yapın (F11). Yazı küçük görünürse Ctrl + `+` ile büyütün.
3. Kenar çubuğunda **Sunum modu** başlığının altında dört düğme görünmeli: *Normal trafik*,
   *DDoS saldırısı*, *Port taraması*, *Karma saldırılar*. Biri gri (tıklanamaz) ise `demo/`
   klasöründe o dosya eksiktir.
4. Bir kez *Normal trafik* düğmesine basıp uygulamanın çalıştığını görün. Bu prova
   analizi Geçmiş Analizler'de kalır; sorun değil.
5. Canlı saldırı gösterimi yapılacaksa (isteğe bağlı, §7): sanal makine açık, `tarama_akislar.csv`
   önceden hazırlanmış ve masaüstünde olsun.

## Akış (toplam ~5 dk)

| Süre | Kim / ne yapılır | Ekranda görülen | Ne anlatılır |
| --- | --- | --- | --- |
| 0:00–0:30 | Sayfa: **Analiz** (açılış ekranı) | "Nasıl kullanılır?" rehberi ve demo dosyaları tablosu | Problem: ağ trafiğinden saldırı türünü otomatik bulmak. Veri: CICIDS2017, altı sınıf. Demo dosyaları test kümesinden üretildi; model bu satırları eğitimde görmedi. |
| 0:30–1:15 | **Normal trafik** düğmesi | 3.000 akış; 2.997 Benign. 2 DoS/DDoS ve 1 Botnet akışı için gri/mavi **"İncelenmeli"** kartları; kırmızı alarm yok | Gerçek ağda modelin birkaç akışı yanlış sınıflaması beklenir. Bu yüzden alarm eşiği var: bir sınıftan en az 9 akış (büyük dosyada oran) yoksa alarm verilmez, ama gizlenmez de. "Alarm seviyeleri nasıl belirlenir?" kutusu açılıp tablo gösterilebilir. |
| 1:15–2:00 | **DDoS saldırısı** düğmesi | Kırmızı **KRİTİK SALDIRI: DoS/DDoS** kartı (2.393 akış), sınıf dağılımı grafiği | DoS/DDoS kritik sınıf; alarm `logs/security.log` dosyasına ve SQLite veritabanına yazılır. "Alarm özetini indir (CSV)" düğmesi gösterilebilir. |
| 2:00–2:45 | **Port taraması** düğmesi | Turuncu **"UYARI: Port taraması tespit edildi"** kartı (383 akış) | Port taraması saldırı hazırlığıdır, kendisi zarar vermez; bu yüzden kırmızı değil turuncu (WARNING). Dosyada gerçekte 391 tarama akışı var: aşağıdaki karşılaştırmada kaçan birkaç akış görülür. |
| 2:45–3:45 | **Karma saldırılar** düğmesi | 4 kırmızı KRİTİK kart (DoS/DDoS, Brute Force, Web Attack, Botnet) + turuncu PortScan kartı. Aşağıda **Gerçek etiketlerle karşılaştırma**: doğruluk, Macro F1, hata matrisi | Dosyada gerçek etiket olduğu için tahminler karşılaştırılabiliyor. Hata matrisinde en çok karışan çift **Botnet ↔ Benign**: Botnet en zayıf sınıfımız (bkz. Model Hakkında). Bunu saklamıyoruz. |
| 3:45–4:30 | **Canlı saldırı** (hazırsa, §7) *veya* sayfa: **Geçmiş Analizler** | Canlı: kendi sanal makinemize yapılan nmap taramasının sonucu. Yedek: az önceki dört analiz, alarmlar tablosu | Canlı: pcap → CICFlowMeter → CSV → uygulama zinciri. Geçmiş: her analiz ve alarm kalıcı olarak kaydedildi. |
| 4:30–5:00 | Sayfa: **Model Hakkında** | Test kümesi doğruluğu, Macro F1, tek kayıt gecikmesi, sınıf tablosu | Sayılar `reports/metrics.json`'dan okunuyor, elle yazılmadı. Kapanış: N1–N6 gereksinimlerinden hangileri sağlandı, Botnet F1 hedefin altında. |

## Konuşma ipuçları

- Her düğmeden sonra önce **kartın rengini**, sonra **sayıyı**, en son **grafiği** gösterin.
- Rakamları ekrandan okuyun; bu belgedeki sayılar model değişirse eskir.
- Soru gelirse: "Destination Port neden yok?" → Model portu ezberlemesin diye çıkarıldı;
  8. haftada port sütunuyla yapılan deney ezberi doğruladı.

## Bir şey ters giderse

| Sorun | Yapılacak |
| --- | --- |
| Tarayıcı açılmadı | Adres çubuğuna `localhost:8501` yazın. |
| `baslat.bat` "Model dosyaları bulunamadı" dedi | `artifacts/` klasörü eksik. Sunum bilgisayarına proje klasörünü `artifacts/` ile birlikte kopyalayın (modeli yeniden eğitmek CICIDS2017 verisini ve zaman ister). |
| Düğme gri | `demo/` klasöründe dosya eksik: `python scripts/make_demo_files.py` (veri gerekir) veya klasörü yeniden kopyalayın. |
| Uygulama dondu | Siyah pencerede Ctrl+C, `baslat.bat`'a yeniden çift tıklayın (~10 sn). |
| Hiçbiri olmadı | `docs/img/` klasöründeki ekran görüntüleriyle aynı akışı anlatın (02: karma kritik kartlar, 03: hata matrisi, 04: port taraması uyarısı). |

## 7. Canlı saldırı gösterimi (isteğe bağlı, ~45 sn)

Kurulum ve kayıt adımları: `docs/canli_demo_kurulum.md`. **Sunum sırasında tarama ve dönüştürme
yapmayın**; bunlar dakikalar sürebilir. Sunumdan önce kaydı alıp CSV'yi hazırlayın, sahnede
yalnızca yükleyin:

1. Analiz sayfasında dosya alanına `tarama_akislar.csv`'yi sürükleyin, **Analiz et**'e basın.
2. Ekranın üstünde mavi **"Python cicflowmeter çıktısı algılandı"** kutusu çıkar: sütun adları
   otomatik çevrildi.
3. Sonuç ne çıkarsa onu anlatın. **Benign çıkması olası**: CICIDS2017'nin bayrak sütunları
   gerçek TCP bayraklarıyla örtüşmüyor ve model taramayı bu sütunlardan tanıyor (kanıt:
   `docs/canli_demo_kurulum.md` §9). Yedek konuşma metni aynı belgenin §8 bölümünde; ardından
   **Port taraması** düğmesiyle turuncu kartı gösterin.
