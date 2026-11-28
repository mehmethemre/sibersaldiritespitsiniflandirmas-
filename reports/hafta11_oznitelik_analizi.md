# 11. Hafta: Öznitelik Önem Analizi

Tarih: 28.11.2026. Ölçüm bilgisayarı: i5-12500H, 31,8 GB RAM, Windows 11, Python 3.11.9,
scikit-learn 1.9.1.

Bu dosyadaki bütün sayılar çalıştırılan koddan alındı. Kaynakları:
- `experiments/botnet_importance.py` → `reports/hafta11/onem_tablosu.csv` (permutation ve impurity önemi)
- `experiments/feature_report.py` → `reports/hafta11/uc_grup_medyanlar.csv`, `uc_grup_ozet.json`,
  `uc_grup_log.txt` ve iki grafik

Bu dosya `reports/hafta11_sonuclar.md` 1. bölümünün sade bir özeti. O bölümde ayrıca dört grubun
çeyrekleri, akış şablonu ve komşu analizi var. Buradaki tablo ise **Macro F1 sıralamasına** göre
yeniden düzenlendi.

## Yöntem: test kümesine dokunmadan

9. haftada alarm eşiğini seçerken kullanılan yöntem aynen uygulandı
(`experiments/alarm_threshold.py::validation_model`):
1. Eğitim kümesi ikiye ayrıldı: **alt-eğitim** (1.407.332 satır) ve **doğrulama** (351.833 satır).
2. Random Forest 9. haftanın ayarlarıyla yalnızca alt-eğitimde eğitildi. Ayarlar: 45 öznitelik,
   SMOTE 10.000, Botnet eşiği 0,30, tohum 42.
3. Bütün ölçümler doğrulama kümesinde yapıldı.

**Test kümesi kullanılmadı.**

`feature_report.py` modeli yeniden eğitti. Doğrulamadaki grup sayıları önceki çalıştırmayla birebir
aynı çıktı (TP 218, FP 128, FN 12, TN 297.790), yani aynı model ölçüldü. Permutation önemi bu yüzden
yeniden hesaplanmadı; `onem_tablosu.csv`'den okundu. Betik %5 örneklemle denendikten sonra tam
veriyle çalıştırıldı (2,26 dk).

## 1. Genel önem: hangi öznitelikler önemli?

Grafik: `reports/hafta11/onem_macro_f1_ilk15.png`

**İki ölçü kullanıldı:**
- **Permutation önemi:** Bir sütunun değerleri doğrulama kümesinde rastgele karıştırılır ve
  modelin Macro F1'inin ne kadar düştüğü ölçülür. Düşüş büyükse model o sütuna gerçekten
  güveniyor demektir. 5 tekrar yapıldı; tabloda ortalama ± standart sapma var. Karıştırılmamış
  Macro F1 0,9406.
- **Impurity önemi (`feature_importances_`):** RF'nin kendi hesabıdır. Bir sütunun ağaçlardaki
  bölmelerde sağladığı toplam saflık artışıdır. Eğitim verisinden hesaplanır (alt-eğitim, SMOTE sonrası).

| # | Öznitelik | Macro F1 düşüşü ± std | Impurity | Impurity sırası |
| --- | --- | --- | --- | --- |
| 1 | Fwd IAT Min | 0,1099 ± 0,0010 | 0,0182 | 18 |
| 2 | Init_Win_bytes_backward | 0,0166 ± 0,0014 | 0,0341 | 9 |
| 3 | PSH Flag Count | 0,0154 ± 0,0017 | 0,0077 | 25 |
| 4 | Init_Win_bytes_forward | 0,0145 ± 0,0011 | 0,0229 | 13 |
| 5 | URG Flag Count | 0,0083 ± 0,0002 | 0,0022 | 40 |
| 6 | Total Length of Bwd Packets | 0,0074 ± 0,0004 | 0,0810 | 4 |
| 7 | Flow Packets/s | 0,0073 ± 0,0006 | 0,0094 | 24 |
| 8 | Average Packet Size | 0,0053 ± 0,0004 | 0,0820 | 3 |
| 9 | Packet Length Variance | 0,0053 ± 0,0004 | 0,1197 | 2 |
| 10 | Total Length of Fwd Packets | 0,0041 ± 0,0004 | 0,0391 | 8 |
| 11 | ACK Flag Count | 0,0039 ± 0,0008 | 0,0055 | 33 |
| 12 | Bwd IAT Min | 0,0038 ± 0,0002 | 0,0048 | 36 |
| 13 | Fwd IAT Std | 0,0032 ± 0,0010 | 0,0417 | 7 |
| 14 | Bwd Packets/s | 0,0031 ± 0,0009 | 0,0194 | 17 |
| 15 | Fwd Packet Length Max | 0,0030 ± 0,0007 | 0,0228 | 14 |

Impurity'ye göre ilk sıra **Bwd Packet Length Max**'tır (0,1260). Bu sütun permutation'da 22. sırada.
45 sütundan 8'inde permutation düşüşü 0 ya da negatif çıktı; bu sütunlar karıştırıldığında model
kötüleşmiyor.

**İki sıralama neden farklı?**
- **İlişkili ikizler:** Paket boyu sütunları birbirine çok benzer. Örnekler: Packet Length Variance,
  Average Packet Size, Bwd Packet Length Max, Total Length of Bwd Packets. Impurity, önemi bu
  ikizlerin arasında paylaştırır ve hepsini yüksek gösterir. Permutation'da tek bir ikiz
  karıştırılınca diğerleri onun işini görür, bu yüzden düşüş küçük kalır.
- **Farklı veri:** Impurity, SMOTE ile çoğaltılmış eğitim verisinden gelir. Permutation ise gerçek
  dağılımdaki doğrulama verisinden gelir.
- **Az bölme, çok etki:** Bayrak sütunları (PSH, URG) ve Init_Win_bytes az bölmede kullanılır. Bu
  yüzden impurity'leri düşük görünür. Ama kullanıldıkları bölmeler küçük sınıfları ayırıyor, Macro F1
  de küçük sınıflara duyarlı.

**Fwd IAT Min tek başına öne çıkıyor:** Karıştırılınca Macro F1 0,11 düşüyor; ikinci sıradaki
öznitelikte bu düşüş 0,017. Bu düşüşün hangi sınıflardan geldiği ayrıca ölçülmedi.

## 2. Botnet karışıklığı: üç grup

Gruplar (doğrulama kümesi):

| Grup | Tanım | Akış |
| --- | --- | --- |
| (a) TP | Doğru yakalanan Botnet | 218 |
| (b) FP | Botnet sanılan Benign (yanlış alarm) | 128 |
| (c) TN | Doğru tanınan Benign | 297.790 |

Macro F1 sıralamasındaki ilk 10 özniteliğin grup medyanları (`uc_grup_medyanlar.csv`):

| Öznitelik | (a) Botnet | (b) Yanlış alarm | (c) Benign | (b) kime yakın? |
| --- | --- | --- | --- | --- |
| Fwd IAT Min | 53 | 499.984 | 3 | (a) |
| Init_Win_bytes_backward | 237 | 0 | −1 | (c) |
| PSH Flag Count | 1 | 1 | 0 | **(a), aynı** |
| Init_Win_bytes_forward | 8.192 | 8.192 | 60 | **(a), aynı** |
| URG Flag Count | 0 | 0 | 0 | üçü aynı |
| Total Length of Bwd Packets | 134 | 18 | 172 | (a) |
| Flow Packets/s | 78,98 | 5,99 | 65,58 | (c) |
| Average Packet Size | 39,67 | 3 | 85 | (a) |
| Packet Length Variance | 4.698,69 | 10,29 | 1.240,33 | (c) |
| Total Length of Fwd Packets | 206 | 0 | 74 | (c) |

**"Kime yakın" nasıl ölçüldü:** Değerler çok farklı büyüklüklerde (0'dan 500.000'e), bu yüzden
karşılaştırma log ölçeğinde yapıldı. Ölçek `sign·log10(1+|x|)`, yani "kaç basamak fark var" sorusu.
(b)'nin medyanı hangi grubun medyanına bu ölçekte daha yakınsa o yazıldı. Sonuç:
- 5 öznitelikte (a)'ya yakın
- 4 öznitelikte (c)'ye yakın
- 1 öznitelikte üçü eşit

### (b) grubu (a)'ya mı (c)'ye mi benziyor?

**Kısa cevap:** İkisine de tam benzemiyor. Yanlış alarm veren Benign akışlar ayrı bir küçük küme
oluşturuyor. Bu küme, modelin Botnet'i tanırken en çok baktığı "bağlantı imzası" sütunlarında
Botnet ile aynı. Boyut ve hız sütunlarında ise iki gruptan da farklı.

1. **Bağlantı imzası Botnet ile aynı.** `Init_Win_bytes_forward` (TCP'nin ilk pencere boyu) (a)'da
   ve (b)'de aynı: medyan 8.192. Normal trafikte medyan 60. `PSH Flag Count` da (a)'da ve (b)'de 1,
   normal trafikte 0. Botnet F1 permutation sıralamasında Init_Win_bytes_forward 1., PSH Flag
   Count 19. sırada (`onem_tablosu.csv`). Yani model Botnet için en güvendiği ipucunda "Botnet" görüyor.
2. **Boyut ve hız ikisine de benzemiyor.** Yanlış alarm akışları çok küçük:
   - ileri yönde yük 0 bayt, geri yönde 18 bayt;
   - ortalama paket boyu 3, paket boyu varyansı 10;
   - saniyede 6 paket.

   Gerçek Botnet ve normal trafik bu sütunlarda birbirine daha yakın (ör. varyans 4.699 ve 1.240).
   Bu sütunlarda "(c)'ye yakın" çıkması, (b)'nin normal trafiğe benzediği anlamına gelmiyor. İki
   gruptan da uzak, sadece (c)'ye biraz daha az uzak.
3. **Zaman aralığı ayrı bir iz.** `Fwd IAT Min` (ileri yöndeki iki paket arasındaki en kısa süre,
   mikrosaniye) yanlış alarmlarda yaklaşık 0,5 saniyede (499.984) toplanıyor. Dağılım grafiğinde
   gerçek Botnet akışlarının bir kısmının da tam bu değerde olduğu görülüyor. Bu, 11. hafta
   sonuçlarındaki bulguyla tutarlı: yanlış alarmların %86,7'si tek bir kısa akış şablonu, ve bu
   şablon eğitimde hem Benign'de (1.077) hem Botnet'te (315) var (`hafta11_sonuclar.md`, 1.4).

Dağılım grafiği (`reports/hafta11/uc_grup_dagilim.png`) en önemli üç özniteliği gösteriyor:
Fwd IAT Min, Init_Win_bytes_backward ve PSH Flag Count. Her grup kendi içinde normalize edildi;
Benign çok kalabalık olduğu için böyle yapmasak küçük gruplar görünmezdi. Grafikte gözle görülenler:
- **Fwd IAT Min:** (b) neredeyse tamamen tek bir çubukta (≈0,5 sn). (a)'nın bir kısmı da orada.
- **Init_Win_bytes_backward:** (b) 0'da yoğunlaşıyor. (a)'nın büyük kısmı 237 civarında, (c) çoğunlukla −1'de.
- **PSH Flag Count:** (a) ve (b) neredeyse tamamen 1'de. (c)'nin çoğu 0'da.

## Bir öğrenciye anlatır gibi

Modelimize "bu akış Botnet mi?" diye sorduğumuzda en çok birkaç küçük ipucuna bakıyor:
- bağlantı açılırken gönderilen pencere boyu (8.192),
- PSH bayrağının olup olmaması,
- paketler arasındaki en kısa bekleme süresi.

Botnet trafiğinde bu ipuçları sık görülüyor. Sorun şu: normal trafikte de aynı ipuçlarını taşıyan,
neredeyse boş, kısa bir bağlantı türü var. Bu bağlantılar yaklaşık yarım saniye arayla gelen ve
içinde hemen hiç veri olmayan akışlar. Model bu akışları görünce "bunu daha önce Botnet'te de
gördüm" diyor ve alarm veriyor.

Yani yanlış alarmlar rastgele hatalar değil. Belirli bir akış tipinin hem saldırıda hem normal
trafikte bulunmasından kaynaklanıyorlar. Akışın kendi içindeki sayılara bakarak bu ikisini ayırmak
zor. Hangi adrese gittiği ya da ne sıklıkla tekrarlandığı gibi akışlar arası bilgi elimizde yok.

Bir ek gözlem: "En önemli öznitelik" sorusunun cevabı yönteme göre değişiyor. Modelin kendi önem
listesi (impurity) paket boyu sütunlarını öne çıkarıyor. Gerçekten karıştırıp başarının ne kadar
düştüğüne bakınca (permutation) zaman ve bağlantı sütunları öne geçiyor. Sunumda permutation
sonucunu kullanmak daha doğru, çünkü modelin doğrulama verisinde gerçekte neye güvendiğini ölçüyor.

## Sınırlar

- **Model farkı:** Analiz alt-eğitim modeliyle yapıldı. Uygulamadaki model tüm eğitim kümesiyle
  eğitildi; sıralamalar benzer olmalı ama birebir aynı olmayabilir.
- **Medyan:** Medyan her grubun tipik değerini gösterir, dağılımın tamamını göstermez. Çeyrekler
  için `gruplar_ceyrekler.csv`'ye bakılabilir; orada Botnet F1 sıralamasındaki öznitelikler var.
- **"Kime yakın":** Tek sütunluk ve log ölçeğine bağlı bir ölçü. Sütunlar arası ilişkiyi hesaba
  katmaz. Çok boyutlu benzerlik için `hafta11_sonuclar.md` 1.3'teki komşu analizine bakılabilir.
- **Fwd IAT Min'in sınıf katkısı:** Macro F1 düşüşünün hangi sınıflardan geldiği ölçülmedi.
