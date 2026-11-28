# Canlı saldırı gösterimi — Windows için adım adım kurulum

Bu belge, kendi bilgisayarınızda (Windows) çalışan **tek bir sanal makineye** nmap ile port
taraması yapıp trafiği kaydetmeyi, akışlara çevirmeyi ve uygulamada göstermeyi anlatır.
Daha önce hiç sanal makine kurmamış biri için yazıldı; adımları sırayla izleyin.

> ⚠️ **Yalnızca kendi sanal makinenizi tarayın.** Okulun, evin, yurdun ağındaki başka
> bilgisayarları, sunucuları veya internetteki herhangi bir adresi taramak izinsiz erişim
> girişimi sayılabilir; hem etik hem hukuki sorundur. Bu belgedeki bütün komutlar yalnızca
> VirtualBox'un **host-only** (yalnızca ana makine) ağındaki kendi Ubuntu makinenize yöneliktir.
> Bu ağ dışarıya kapalıdır: tarama trafiği bilgisayarınızdan çıkmaz.

> ℹ️ **Dürüst uyarı — sonuç garanti değil.** Model CICIDS2017 veri setiyle, yani 2017'de bir
> laboratuvar ağında belirli işletim sistemleri ve araçlarla kaydedilmiş trafikle eğitildi.
> Sizin bilgisayarınız, sanal makineniz, nmap sürümünüz ve akış çıkarma aracınız farklıdır.
> Bu yüzden canlı taramada başarı test kümesindeki kadar yüksek olmayabilir; tarama akışları
> Benign veya başka bir sınıf olarak tahmin edilebilir. Bu bir program hatası değil,
> "dağılım kayması" denen bilinen bir sınırdır. Gösterimin amacı uçtan uca zinciri
> (kayıt → akış → model → alarm) canlı göstermektir; sonuç ne çıkarsa olduğu gibi anlatılır.
> Başarısız olursa ne söyleneceği en altta: **"Canlı demo başarısız olursa"**.
>
> **12. haftadaki deneme bu riski somutlaştırdı (§9):** CICIDS2017'nin TCP bayrak sütunları
> (`PSH Flag Count`, `ACK Flag Count` vb.) gerçek bayraklarla örtüşmüyor ve model PortScan
> kararında bu sütunlara dayanıyor. Bu yüzden kendi taramanızın **Benign çıkma olasılığı
> yüksek**. Sunumu buna göre hazırlayın: canlı kısım "zincir çalışıyor + dağılım kayması"
> anlatımıdır, port taraması uyarısı Sunum modundaki demo dosyasıyla gösterilir.

## Genel resim

```
Windows (ana makine)                         VirtualBox
┌──────────────────────────┐   host-only    ┌─────────────────────┐
│ nmap  ── tarama ──────────┼──────────────▶ │ Ubuntu (hedef)      │
│ Wireshark (kayıt .pcap)   │  192.168.56.x  │ ssh + web sunucusu  │
│ pcap_to_csv.py → CSV      │                └─────────────────────┘
│ Uygulama (baslat.bat)     │
└──────────────────────────┘
```

Toplam süre: ilk kez yapıyorsanız 1,5–2 saat (en uzunu Ubuntu kurulumu). Sunumdan **en az bir
gün önce** yapın.

---

## 1. Programları kurun (Windows)

### 1.1 VirtualBox
1. <https://www.virtualbox.org/wiki/Downloads> → **Windows hosts** bağlantısını indirin.
2. Kurulum dosyasını çalıştırın, her adımda **Next**. "Network interfaces" uyarısında
   **Yes** deyin (ağ bağlantınız birkaç saniye kopabilir, normaldir).
3. Kurulum "sanallaştırma kapalı" (VT-x / AMD-V) hatası verirse: bilgisayarı yeniden başlatıp
   BIOS/UEFI'ye girin ve *Intel Virtualization Technology* veya *SVM Mode* ayarını açın.

### 1.2 nmap
1. <https://nmap.org/download.html> → **Microsoft Windows binaries** altındaki
   `nmap-<sürüm>-setup.exe` dosyasını indirin.
2. Kurun. Kurulum sırasında **Npcap** de kurulmak istenir: kabul edin (paket yakalama
   sürücüsüdür; nmap ve Wireshark ikisi de kullanır).
3. Kontrol: Başlat menüsünde "PowerShell" yazın, açın ve şunu çalıştırın:
   ```powershell
   nmap --version
   ```
   Sürüm bilgisi çıkmalı.

### 1.3 Wireshark
1. <https://www.wireshark.org/download.html> → **Windows x64 Installer**.
2. Kurun. Npcap zaten kuruluysa yeniden kurmasını istemezseniz işareti kaldırabilirsiniz.

### 1.4 Ubuntu kalıbı (ISO)
<https://ubuntu.com/download/server> adresinden **Ubuntu Server LTS** ISO dosyasını indirin
(~2,5 GB). Masaüstü sürümü de olur ama Server daha hafiftir; bu demo için grafik arayüz gerekmez.

---

## 2. Host-only ağı oluşturun

Host-only ağ, yalnızca sizin bilgisayarınız ile sanal makine arasında olan, dışarıya kapalı
bir sanal ağdır.

1. VirtualBox'ı açın → menüden **Dosya → Araçlar → Ağ Yöneticisi** (İngilizce: *File → Tools →
   Network Manager*).
2. **Host-only Networks** sekmesi. Listede `VirtualBox Host-Only Ethernet Adapter` zaten
   varsa yeni oluşturmayın. Yoksa **Oluştur** (*Create*).
3. Adaptörü seçin, ayarlarına bakın:
   - IPv4 adresi: `192.168.56.1`, maske `255.255.255.0`
   - **DHCP Server** sekmesi: *Enable Server* işaretli olsun (sanal makineye otomatik IP verir).

---

## 3. Ubuntu sanal makinesini kurun

1. VirtualBox → **Yeni** (*New*). Ad: `hedef-ubuntu`, ISO: indirdiğiniz Ubuntu dosyası.
   "Skip unattended installation" kutusunu **işaretleyin** (kurulumu kendiniz yapacaksınız).
2. Bellek **2048 MB**, işlemci **2**, disk **20 GB** yeterli. **Bitir**.
3. Makineyi seçin → **Ayarlar → Ağ**:
   - **Bağdaştırıcı 1:** Etkin, *Bağlı olduğu yer:* **NAT**. (Yalnızca kurulum sırasında
     internetten paket indirmek için; 4. adımda kapatacağız.)
   - **Bağdaştırıcı 2:** Etkin, *Bağlı olduğu yer:* **Yalnızca anamakine bağdaştırıcısı**
     (*Host-only Adapter*), ad: `VirtualBox Host-Only Ethernet Adapter`.
4. **Başlat**. Ubuntu kurulumunda varsayılanları kabul edin. Kullanıcı adı ve parola belirleyin
   (bunları bir yere yazın). "Install OpenSSH server" sorusunda **işaretleyin**.
5. Kurulum bitince yeniden başlatın, kullanıcı adı ve parolanızla giriş yapın.
6. Taramada "açık port" görünsün diye bir web sunucusu kurun (internet NAT üzerinden gelir):
   ```bash
   sudo apt update
   sudo apt install -y apache2 openssh-server
   ```

### 3.1 Sanal makinenin IP adresini bulun
Ubuntu'da:
```bash
ip -4 addr
```
`enp0s8` (ikinci bağdaştırıcı) altında `inet 192.168.56.101/24` gibi bir satır görürsünüz.
**Bu adres hedefinizdir**; aşağıda `192.168.56.101` yazan her yere kendi adresinizi koyun.
(`enp0s3` altındaki `10.0.2.15` NAT adresidir, onu kullanmayın.)

### 3.2 Bağlantıyı deneyin (Windows PowerShell'de)
```powershell
ping 192.168.56.101
```
"Yanıt alındı" (*Reply from*) satırları görmelisiniz. Tarayıcıda `http://192.168.56.101`
adresini açtığınızda Apache'nin "It works" sayfası çıkmalı.

---

## 4. Demodan önce internet bağlantısını kesin

Sanal makineyi kapatın (`sudo poweroff`) → **Ayarlar → Ağ → Bağdaştırıcı 1** → *Kablo
bağlı* işaretini kaldırın (veya bağdaştırıcıyı devre dışı bırakın). Böylece sanal makinenin
yalnızca host-only ağı kalır. Makineyi yeniden başlatın ve 3.2'deki ping'i tekrarlayın.

---

## 5. Trafiği kaydedin ve taramayı yapın

### 5.1 Wireshark'ta doğru arayüzü seçin
1. Wireshark'ı açın. Açılış ekranında ağ arayüzleri listelenir.
2. Adı **"VirtualBox Host-Only Network"** olanı seçin (bazı bilgisayarlarda `Ethernet 2` gibi
   görünür; emin değilseniz PowerShell'de `ipconfig` çalıştırın: IPv4 adresi `192.168.56.1`
   olan bağdaştırıcının adı odur). Arayüzün yanındaki küçük grafik, 3.2'deki ping sırasında
   hareket etmeli.
3. Üstteki *Capture filter* kutusuna şunu yazın (yalnızca hedefle olan trafik kaydedilsin):
   ```
   host 192.168.56.101
   ```
4. Mavi köpekbalığı yüzgecine (**Start**) basın. Kayıt başladı.

### 5.2 Önce biraz normal trafik üretin (1–2 dakika)
Sonuçta yalnızca tarama değil, normal akışlar da görünsün diye:
- Tarayıcıda `http://192.168.56.101` sayfasını birkaç kez yenileyin.
- PowerShell'de `ssh kullaniciadi@192.168.56.101` ile bağlanıp `ls`, `exit`.

### 5.3 Port taraması
PowerShell'i **yönetici olarak** açın (Başlat → PowerShell'e sağ tık → *Yönetici olarak
çalıştır*; SYN taraması için gerekir) ve sırayla:
```powershell
nmap -sS 192.168.56.101
```
```powershell
nmap -sT -p 1-1000 192.168.56.101
```
Her biri birkaç saniye sürer ve `22/tcp open ssh`, `80/tcp open http` gibi satırlar gösterir.
(CICIDS2017'deki port taramaları da nmap'in bu tür çeşitleriyle yapılmıştı.)

### 5.4 Kaydı durdurun ve kaydedin
1. Wireshark'ta kırmızı kare (**Stop**).
2. **Dosya → Farklı Kaydet** (*File → Save As*). Kayıt türü: **Wireshark/tcpdump/... - pcap**
   (`.pcapng` de çalışır). Dosya adı: `tarama.pcap`. Proje klasörüne kaydedin.

---

## 6. pcap'i CSV'ye çevirin

### 6.1 Tek seferlik kurulum
Proje klasöründe PowerShell açın:
```powershell
.venv\Scripts\Activate.ps1
```
```powershell
pip install scapy==2.8.0
```
```powershell
pip install cicflowmeter==0.2.0 --no-deps
```
`--no-deps` önemlidir: cicflowmeter paketi numpy'ı 2'nin altına düşürmek ister; bu, projenin
pandas sürümünü bozar (12. haftada denendi). Gerekli diğer paketler (scipy, requests) projede
zaten kurulu.

### 6.2 Dönüştürme
```powershell
python scripts\pcap_to_csv.py tarama.pcap tarama_akislar.csv
```
Sonunda `N akış yazıldı: tarama_akislar.csv` yazar. Büyük bir kayıtta birkaç dakika sürebilir.

> `cicflowmeter -f tarama.pcap -c cikti.csv` komutunu **kullanmayın**: Windows'ta
> "tcpdump is not available" hatası verir, düzeltilse bile güncel scapy ile boş CSV üretir.
> `scripts/pcap_to_csv.py` bu iki sorunu aşar ve üç hesap farkını düzeltir (§9).

---

## 7. Uygulamaya yükleyin

1. `baslat.bat`'a çift tıklayın.
2. **Analiz** sayfasında `tarama_akislar.csv`'yi dosya alanına sürükleyin → **Analiz et**.
3. Sonucun en üstünde mavi kutu: **"Python cicflowmeter çıktısı algılandı: sütun adları modelin
   CICIDS2017 adlarına otomatik çevrildi"**. Sütun adlarını elle değiştirmeniz gerekmez.
4. İyi durumda taramaya ait akışlar **PortScan** olur ve eşiği geçerse turuncu **"UYARI: Port
   taraması tespit edildi"** kartı çıkar. Ancak §9'daki bayrak farkı yüzünden **Benign çıkması
   daha olası**. Sonuç ne olursa ekran görüntüsüyle kaydedin.
5. Eksik sütun varsa uygulama hangi sütunların bulunamadığını açıkça yazar ve analiz yapmaz.
   Bu durumda CSV'yi `scripts\pcap_to_csv.py` ile yeniden üretin.

Java CICFlowMeter ile üretilmiş CSV'ler de otomatik tanınır (adlar kaynak koddan doğrulandı,
program çalıştırılarak denenmedi).

---

## 8. Canlı demo başarısız olursa (sunumda söylenecekler)

Önce önlem: **sahnede tarama yapmayın.** Kaydı ve CSV'yi önceden hazırlayın; sahnede yalnızca
CSV'yi yükleyin. İyi giden bir denemenin ekran görüntüsünü de saklayın.

**Durum A — PortScan yerine Benign (veya başka sınıf) çıktı.** Söylenecek:

> "Gördüğünüz gibi zincir uçtan uca çalışıyor: kendi sanal makinemize yaptığımız taramayı
> kaydettik, akışlara çevirdik ve model her akışı sınıflandırdı. Ancak tarama akışlarını port
> taraması olarak tanımadı. Bunun nedeni, modelin 2017'de başka bir laboratuvar ağında
> kaydedilmiş trafikle eğitilmiş olması: bizim ağımızda gecikmeler, pencere boyutları ve
> paket yapıları farklı. Somut bir örnek bulduk: CICIDS2017'deki tarama akışlarında 'SYN
> bayrağı sayısı' 0, 'PSH bayrağı sayısı' 1 yazıyor; oysa her taramada SYN vardır, PSH yoktur.
> Veri setini üreten aracın bayrakları farklı hesapladığı anlaşılıyor ve model port taramasını
> büyük ölçüde bu sütunlardan tanımayı öğrenmiş. Bizim aracımız bayrakları doğru hesapladığı
> için model taramayı tanımıyor. Buna dağılım kayması deniyor. Test kümesindeki %99'un üzerindeki doğruluk aynı veri setinden
> ölçüldü; gerçek bir ağda kullanmak için o ağın trafiğiyle yeniden eğitim veya ince ayar
> gerekir. Bu, projenin ileriye dönük çalışma önerisi."

Ardından **Port taraması** demo düğmesine basıp test kümesinden gelen gerçek CICIDS2017 tarama
akışlarıyla turuncu kartı gösterin.

**Durum B — Teknik sorun (sanal makine açılmadı, dosya yok, uygulama hata verdi).** Söylenecek:

> "Canlı kurulumda bir sorun yaşadık; önceden hazırladığımız sonucu gösteriyorum."

Önceden kaydedilmiş ekran görüntüsünü veya hazır CSV'yi gösterin; yoksa doğrudan Sunum
modundaki **Port taraması** düğmesine geçin. Sunumun geri kalanı canlı demoya bağlı değildir.

---

## 9. Doğrulama: neler denendi, neler denenmedi (12. hafta)

Bu bölüm teknik rapor içindir.

**Python `cicflowmeter` 0.2.0 (denendi).** Süreleri bilinen akışlardan oluşan sentetik bir
pcap (scapy ile; 0,8 sn'lik bir TCP oturumu ve SYN → RST tarama akışları) üretildi ve çevrildi:
- Sütun adları: tabloda (`src/flow_columns.py`) verilen 45 adın hepsi çıktıda var.
- Birim: `flow_duration` 0,8 sn'lik oturumda 800000 → **mikrosaniye**. Kaynak kodda süre, IAT,
  Active ve Idle hesapları `1e6 ×` saniye; CICIDS2017 ile aynı birim, çeviri gerekmez.
- Bulunan üç hesap farkı (CICIDS2017 PortScan satırlarıyla karşılaştırıldı) ve
  `scripts/pcap_to_csv.py` içindeki düzeltmesi:
  1. Paket uzunlukları: paket tüm çerçeveyi (Ethernet + IP + TCP başlıkları) sayıyor.
     CICIDS2017 yalnızca yükü sayar: PortScan satırlarında `Total Length of Fwd Packets` ve
     `Min Packet Length` medyanı 0, `Total Length of Bwd Packets` medyanı 6 (60 bayta
     tamamlanan RST çerçevesinin Ethernet dolgusu). Düzeltme: TCP/UDP yükü (dolgu dahil).
  2. `Flow Bytes/s`: aynı nedenle yük baytından hesaplanır.
  3. Tek aralıklı (iki paketlik) akışta IAT max/min/ortalama 0 yazılıyordu; CICIDS2017'de bu
     değer o aralıktır (PortScan'de `Flow IAT Max` = `Flow Duration`). Düzeltildi.
- Ayrıca: `cicflowmeter -f` komutu Windows'ta tcpdump istiyor ve scapy 2.6+ ile boş CSV
  üretiyor (paketin eski oturum API'sine bağlı); sarmalayıcı paketleri kendisi okur.
- Testler: `tests/test_flow_columns.py` (sentetik pcap → birim, yük uzunluğu, IAT).

**Java CICFlowMeter (çalıştırılmadı).** Başlık adları ahlashkari/CICFlowMeter deposunun
`FlowFeature.java` dosyasından okundu. 11. haftadaki plan tablosundaki "tahmini Java adları"
aslında CSE-CIC-IDS2018 CSV'lerinin kısaltmalarıydı; güncel Java kodu uzun adlar yazıyor
(ör. `Total Length of Fwd Packet`, `Packet Length Max`, `FWD Init Win Bytes`). İki küme de
dönüştürücüde; 2018 kısaltmaları **doğrulanmadı**.

**Kalan, düzeltilmemiş farklar.**
- `Init_Win_bytes_backward`: geri yönde hiç paket yoksa Python 0, CICIDS2017 −1 yazar.
- Akış zaman aşımı: Python paketi 240 sn boşlukta veya 90–120 sn sürede akışı kapatır;
  CICIDS2017'de 120 sn. Kısa demo kaydında etkisi küçük.
- `Fwd Header Length`: iki araçta da TCP başlığı olarak varsayıldı; Java çıktısıyla
  karşılaştırılmadı.
- Sentetik tarama akışları (20 SYN → RST/ACK) gerçek modelle **Benign** tahmin edildi;
  RTT (30 µs–1 ms), SYN pencere boyutu (1024 / 29200) ve 6 baytlık dolgu değiştirildiğinde de
  16 kombinasyonun hepsi Benign kaldı.
- Neden: sentetik akış, CICIDS2017'deki 157.448 iki paketlik (1 ileri + 1 geri) PortScan
  akışının medyanına sütun sütun yaklaştırıldı. Süre, hız, başlık uzunluğu eşitlenince tahmin
  Benign kaldı; `PSH Flag Count` 1 yapılınca PortScan (güven 0,51), ardından `ACK Flag Count`
  0 yapılınca PortScan (1,00) oldu.
- **CICIDS2017 bayrak sütunları gerçek bayraklarla örtüşmüyor** (PortScan CSV'si,
  `data/raw/Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv`):
  - İki paketlik PortScan akışlarında ortalama `SYN Flag Count` 0, `RST Flag Count` 0,
    `PSH Flag Count` 1, `ACK Flag Count` 0. Gerçekte her akışta SYN ve RST/ACK vardır, PSH yoktur.
  - En az 5+5 paketlik Benign akışlarda `FIN Flag Count` ortalaması 0,000, `PSH Flag Count`
    0,954. Değerler hep 0–1 aralığında; sayaç gibi davranmıyor.
  - Sonuç: 2017'deki akış çıkarma aracı bayrakları farklı (muhtemelen hatalı) yazmış. Python
    cicflowmeter ve güncel Java sürümü gerçek bayrakları sayar. Bu fark dönüştürücüde
    **taklit edilmedi**: eşleme kesin çözülemedi ve tahmini bir yama normal akışları da
    PortScan gösterebilirdi. Bu, canlı demoda tarama akışlarının Benign çıkmasının en olası
    nedenidir ve teknik raporda "sınırlar" bölümüne yazılmalıdır.
