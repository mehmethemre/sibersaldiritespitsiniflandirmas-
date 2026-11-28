"""pcap -> akış CSV'si (Python cicflowmeter paketiyle), Windows'ta tcpdump olmadan.

Kullanım:  python scripts/pcap_to_csv.py tarama.pcap tarama_akislar.csv

Neden ayrı betik?
* `cicflowmeter -f dosya.pcap -c cikti.csv` komutu dosyayı okurken BPF filtresi
  ("ip and (tcp or udp)") uygular; scapy bunu tcpdump programıyla yapar. Windows'ta tcpdump
  olmadığı için komut "tcpdump is not available" hatasıyla durur (12. haftada denendi).
* Ayrıca cicflowmeter 0.2.0 akışları scapy'nin eski oturum API'siyle (on_packet_received,
  toPacketList) toplar; scapy 2.6+ bu yöntemleri çağırmadığı için komut boş CSV üretir.
* Burada paketler PcapReader ile okunur, IP + TCP/UDP süzmesi Python'da yapılır ve her paket
  paketin kendi FlowSession sınıfına verilir. Öznitelik hesabı cicflowmeter'ın kodudur,
  değişmez; yalnızca paket okuma ve CSV yazma burada yapılır.

Çıkan CSV doğrudan uygulamaya yüklenebilir: sütun adları uygulamada otomatik olarak modelin
CICIDS2017 adlarına çevrilir (src/flow_columns.py).
"""
import argparse
import sys
from pathlib import Path


def _payload_len(packet):
    """TCP/UDP yükünün bayt sayısı (Ethernet dolgusu dahil; Java CICFlowMeter da öyle sayar)."""
    from scapy.layers.inet import TCP, UDP
    layer = packet.getlayer(TCP) or packet.getlayer(UDP)
    return len(layer.payload) if layer is not None else 0


def _statistics(values):
    """Tek değerli listede de max/min/ortalama = o değer (paketin sürümü 0 yazar)."""
    import numpy as np
    v = [float(x) for x in values]
    if not v:
        return {"total": 0, "max": 0, "min": 0, "mean": 0, "std": 0}
    return {"total": sum(v), "max": max(v), "min": min(v), "mean": float(np.mean(v)),
            "std": float(np.std(v))}


def patch_cicids2017():
    """cicflowmeter 0.2.0'ın üç hesabını CICIDS2017 (Java CICFlowMeter) tanımına çeker.

    12. haftada sentetik pcap ve CICIDS2017 PortScan satırlarıyla karşılaştırılarak bulundu
    (docs/canli_demo_kurulum.md, "Doğrulama"):
    1) Paket uzunlukları: paket tüm çerçeveyi (Ethernet+IP+TCP) sayıyor; CICIDS2017 yalnızca
       yükü sayar (PortScan'de Total Length of Fwd Packets medyanı 0).
    2) Flow Bytes/s: aynı nedenle yük baytına göre hesaplanır.
    3) İstatistikler: tek aralıklı (2 paketlik) akışta IAT max/min/ortalama 0 yerine o aralık.
    """
    import cicflowmeter.flow as flow_mod
    from cicflowmeter.features.flow_bytes import FlowBytes
    from cicflowmeter.features.packet_length import PacketLength
    from cicflowmeter.features.context import PacketDirection  # noqa: F401  (yön enum'u)

    def get_packet_length(self, packet_direction=None):
        return [_payload_len(p) for p, d in self.flow.packets
                if packet_direction is None or d == packet_direction]

    PacketLength.get_packet_length = get_packet_length
    FlowBytes.get_bytes = lambda self: sum(_payload_len(p) for p, _ in self.flow.packets)
    flow_mod.get_statistics = _statistics


class _Rows(list):
    """FlowSession'ın yazıcısı yerine: tamamlanan akışları bellekte toplar."""
    def write(self, data):
        self.append(data)


def convert(pcap_path, csv_path):
    """Dönüş: (akış sayısı, işlenemeyen paket sayısı)."""
    import os
    import pandas as pd
    from scapy.layers.inet import IP, TCP, UDP
    from scapy.utils import PcapReader
    from cicflowmeter.flow_session import FlowSession

    patch_cicids2017()
    FlowSession.output_mode, FlowSession.output = "csv", os.devnull
    FlowSession.fields, FlowSession.verbose = None, False
    session = FlowSession()
    session.output_writer.file.close()          # devnull yazıcısı kullanılmıyor
    session.output_writer = rows = _Rows()
    errors = 0
    with PcapReader(str(pcap_path)) as reader:  # .pcap ve .pcapng
        for pkt in reader:
            if IP in pkt and (TCP in pkt or UDP in pkt):
                try:
                    session.on_packet_received(pkt)
                except Exception:               # tek bozuk paket tüm dönüşümü durdurmasın
                    errors += 1
    session.garbage_collect(None)               # kalan açık akışları da yaz
    if rows:
        pd.DataFrame(rows).to_csv(csv_path, index=False)
    return len(rows), errors


def main(argv=None):
    ap = argparse.ArgumentParser(description="pcap dosyasını akış CSV'sine çevirir.")
    ap.add_argument("pcap", type=Path, help="Wireshark/tcpdump kaydı (.pcap veya .pcapng)")
    ap.add_argument("csv", type=Path, help="yazılacak CSV dosyası")
    args = ap.parse_args(argv)
    if not args.pcap.is_file():
        sys.exit(f"Dosya bulunamadı: {args.pcap}")
    try:
        import cicflowmeter  # noqa: F401
    except ImportError:
        sys.exit("cicflowmeter paketi kurulu değil: pip install cicflowmeter --no-deps "
                 "(ayrıntı: docs/canli_demo_kurulum.md)")
    n, errors = convert(args.pcap, args.csv)
    if errors:
        print(f"Uyarı: {errors} paket işlenemedi ve atlandı.")
    if n == 0:
        sys.exit("Kayıtta TCP/UDP akışı bulunamadı; CSV yazılmadı. Doğru ağ arayüzünü "
                 "kaydettiğinizden emin olun.")
    print(f"{n} akış yazıldı: {args.csv}")


if __name__ == "__main__":
    main()
