"""CICFlowMeter çıktısının sütun adlarını modelin beklediği 45 CICIDS2017 adına çevirir.

Neden gerekli?
* Model CICIDS2017 `MachineLearningCSV` adlarıyla eğitildi (artifacts/features.json).
  CICFlowMeter'ın başka sürümleri aynı öznitelikleri başka adlarla yazar; .pcap'ten yeni üretilen
  bir CSV bu yüzden "sütun eksik" hatası verir.
* Eşleme yalnızca AD değiştirir; değerlere dokunmaz. Model sözleşmesi (45 ad, aynı sıra) aynı
  kalır, dönüşümden sonra dosya normal CICIDS2017 CSV'si gibi işlenir.

Ad kümeleri ve doğrulama durumu (12. hafta, ayrıntı: docs/canli_demo_kurulum.md):
* PYTHON  : `pip install cicflowmeter` 0.2.0. Örnek bir pcap çevrilip başlık satırı ve birimler
            kontrol edildi (süre, IAT, Active, Idle mikrosaniye; CICIDS2017 ile aynı).
* JAVA    : ahlashkari/CICFlowMeter master, FlowFeature.java kaynak kodundaki başlık adları.
            Program çalıştırılmadı; adlar kaynaktan okundu.
* IDS2018 : CSE-CIC-IDS2018 CSV'lerindeki kısaltılmış adlar (Java 4.0 sürümünün bir çıktısı).
            **Doğrulanmadı**; yalnızca ad birebir tutarsa uygulanır, yanlış eşleme yapamaz.
"""

# model adı: (Python cicflowmeter, Java CICFlowMeter master, CSE-CIC-IDS2018)
# Adı modelle aynı olanlar (ör. Java'da "Flow Duration") ayrıca eşlemeye gerek duymaz.
ALIASES = {
    "Flow Duration": ("flow_duration", "Flow Duration", "Flow Duration"),
    "Bwd IAT Total": ("bwd_iat_tot", "Bwd IAT Total", "Bwd IAT Tot"),
    "Fwd IAT Max": ("fwd_iat_max", "Fwd IAT Max", "Fwd IAT Max"),
    "Idle Min": ("idle_min", "Idle Min", "Idle Min"),
    "Bwd IAT Max": ("bwd_iat_max", "Bwd IAT Max", "Bwd IAT Max"),
    "Fwd IAT Mean": ("fwd_iat_mean", "Fwd IAT Mean", "Fwd IAT Mean"),
    "Fwd IAT Std": ("fwd_iat_std", "Fwd IAT Std", "Fwd IAT Std"),
    "Bwd IAT Mean": ("bwd_iat_mean", "Bwd IAT Mean", "Bwd IAT Mean"),
    "Fwd IAT Min": ("fwd_iat_min", "Fwd IAT Min", "Fwd IAT Min"),
    "Bwd IAT Min": ("bwd_iat_min", "Bwd IAT Min", "Bwd IAT Min"),
    "Flow IAT Std": ("flow_iat_std", "Flow IAT Std", "Flow IAT Std"),
    "Bwd IAT Std": ("bwd_iat_std", "Bwd IAT Std", "Bwd IAT Std"),
    "Flow Bytes/s": ("flow_byts_s", "Flow Bytes/s", "Flow Byts/s"),
    "Idle Std": ("idle_std", "Idle Std", "Idle Std"),
    "Flow IAT Mean": ("flow_iat_mean", "Flow IAT Mean", "Flow IAT Mean"),
    "Flow IAT Min": ("flow_iat_min", "Flow IAT Min", "Flow IAT Min"),
    "Total Length of Bwd Packets": ("totlen_bwd_pkts", "Total Length of Bwd Packet",
                                    "TotLen Bwd Pkts"),
    "Packet Length Variance": ("pkt_len_var", "Packet Length Variance", "Pkt Len Var"),
    "Active Max": ("active_max", "Active Max", "Active Max"),
    "Active Mean": ("active_mean", "Active Mean", "Active Mean"),
    "Active Min": ("active_min", "Active Min", "Active Min"),
    "Fwd Header Length": ("fwd_header_len", "Fwd Header Length", "Fwd Header Len"),
    "Active Std": ("active_std", "Active Std", "Active Std"),
    "Flow Packets/s": ("flow_pkts_s", "Flow Packets/s", "Flow Pkts/s"),
    "Bwd Packets/s": ("bwd_pkts_s", "Bwd Packets/s", "Bwd Pkts/s"),
    "Init_Win_bytes_forward": ("init_fwd_win_byts", "FWD Init Win Bytes", "Init Fwd Win Byts"),
    "Init_Win_bytes_backward": ("init_bwd_win_byts", "Bwd Init Win Bytes", "Init Bwd Win Byts"),
    "Total Length of Fwd Packets": ("totlen_fwd_pkts", "Total Length of Fwd Packet",
                                    "TotLen Fwd Pkts"),
    "Max Packet Length": ("pkt_len_max", "Packet Length Max", "Pkt Len Max"),
    "Bwd Packet Length Max": ("bwd_pkt_len_max", "Bwd Packet Length Max", "Bwd Pkt Len Max"),
    "Fwd Packet Length Max": ("fwd_pkt_len_max", "Fwd Packet Length Max", "Fwd Pkt Len Max"),
    "act_data_pkt_fwd": ("fwd_act_data_pkts", "Fwd Act Data Pkts", "Fwd Act Data Pkts"),
    "Average Packet Size": ("pkt_size_avg", "Average Packet Size", "Pkt Size Avg"),
    "Avg Fwd Segment Size": ("fwd_seg_size_avg", "Fwd Segment Size Avg", "Fwd Seg Size Avg"),
    "Bwd Packet Length Min": ("bwd_pkt_len_min", "Bwd Packet Length Min", "Bwd Pkt Len Min"),
    "Fwd Packet Length Min": ("fwd_pkt_len_min", "Fwd Packet Length Min", "Fwd Pkt Len Min"),
    "Min Packet Length": ("pkt_len_min", "Packet Length Min", "Pkt Len Min"),
    "Down/Up Ratio": ("down_up_ratio", "Down/Up Ratio", "Down/Up Ratio"),
    "PSH Flag Count": ("psh_flag_cnt", "PSH Flag Count", "PSH Flag Cnt"),
    "ACK Flag Count": ("ack_flag_cnt", "ACK Flag Count", "ACK Flag Cnt"),
    "URG Flag Count": ("urg_flag_cnt", "URG Flag Count", "URG Flag Cnt"),
    "Fwd PSH Flags": ("fwd_psh_flags", "Fwd PSH Flags", "Fwd PSH Flags"),
    "FIN Flag Count": ("fin_flag_cnt", "FIN Flag Count", "FIN Flag Cnt"),
    "ECE Flag Count": ("ece_flag_cnt", "ECE Flag Count", "ECE Flag Cnt"),
    "Fwd URG Flags": ("fwd_urg_flags", "Fwd URG Flags", "Fwd URG Flags"),
}
FORMATS = ("Python cicflowmeter", "Java CICFlowMeter", "CICFlowMeter (CSE-CIC-IDS2018 adları)")


def to_model_columns(df, features):
    """Sütun adlarını modelin adlarına çevirir. Dönüş: (df, algılanan biçim veya None).

    Model adları zaten varsa (CICIDS2017 CSV'si) hiçbir şey yapılmaz ve None döner.
    Büyük/küçük harf ve baş/son boşluk farkı yok sayılır. Bir model adı dosyada zaten varsa
    üzerine yazılmaz.
    """
    lower = {str(c).strip().lower(): c for c in df.columns}
    if all(f.lower() in lower for f in features):
        return df, None
    rename, hits = {}, [0] * len(FORMATS)
    for model_name in features:
        if model_name.lower() in lower:
            continue
        for i, alias in enumerate(ALIASES.get(model_name, ())):
            src = lower.get(alias.lower())
            if src is not None and src not in rename:
                rename[src] = model_name
                if alias.lower() != model_name.lower():
                    hits[i] += 1
                break
    if not rename:
        return df, None
    # Biçim adı: modelden FARKLI adı en çok tutan küme (ör. Java'da çoğu ad zaten aynıdır)
    best = max(range(len(FORMATS)), key=lambda i: hits[i])
    return df.rename(columns=rename), FORMATS[best]
