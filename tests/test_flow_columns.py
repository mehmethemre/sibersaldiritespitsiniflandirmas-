"""12. hafta: CICFlowMeter sütun dönüştürücüsü, pcap -> CSV sarmalayıcısı ve Sunum modu."""
import json

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import config, database
from src.alarm import get_security_logger
from src.flow_columns import ALIASES, FORMATS, to_model_columns
from src.inference import InferenceError, Predictor
from tests.conftest import FEATURES, make_flows

ROOT = config.ROOT
MODEL_FEATURES = json.loads((ROOT / "artifacts" / "features.json").read_text(encoding="utf-8")) \
    if (ROOT / "artifacts" / "features.json").exists() else list(ALIASES)


# ------------------------------------------------------------------ ad eşleme
def test_alias_table_covers_all_model_features():
    assert set(ALIASES) == set(MODEL_FEATURES) and len(ALIASES) == 45
    for names in ALIASES.values():
        assert len(names) == len(FORMATS)


@pytest.mark.parametrize("i", range(len(FORMATS)))
def test_each_format_maps_to_all_45_names(i):
    df = pd.DataFrame([[1.0] * 45], columns=[ALIASES[f][i] for f in MODEL_FEATURES])
    out, fmt = to_model_columns(df, MODEL_FEATURES)
    assert list(out.columns) == MODEL_FEATURES
    assert fmt == FORMATS[i]


def test_cicids_file_is_left_alone():
    df = pd.DataFrame([[1.0] * 45], columns=[f" {f.upper()} " for f in MODEL_FEATURES])
    out, fmt = to_model_columns(df, MODEL_FEATURES)
    assert fmt is None and out is df


def test_existing_model_column_is_not_overwritten():
    df = pd.DataFrame({"Flow Duration": [5.0], "flow_duration": [9.0], "flow_iat_mean": [1.0]})
    out, fmt = to_model_columns(df, ["Flow Duration", "Flow IAT Mean"])
    assert out["Flow Duration"].tolist() == [5.0] and "flow_duration" in out.columns
    assert fmt == "Python cicflowmeter"


def test_unknown_columns_return_none():
    df = pd.DataFrame({"a": [1], "b": [2]})
    assert to_model_columns(df, MODEL_FEATURES)[1] is None


# ------------------------------------------------------------------ inference ile birlikte
PY_NAMES = {f: ALIASES[f][0] for f in FEATURES if f in ALIASES}    # sahte modelin adları


def test_python_cicflowmeter_csv_is_analyzed(artifacts_dir):
    df = make_flows(n_per_class=10, seed=21).rename(columns=PY_NAMES).drop(columns="Label")
    res = Predictor(artifacts_dir).analyze(df.to_csv(index=False).encode())
    assert res.source_format == "Python cicflowmeter" and res.analyzed_rows == 60
    plain = Predictor(artifacts_dir).analyze(make_flows(3).to_csv(index=False).encode())
    assert plain.source_format is None


def test_converted_but_missing_column_says_so(artifacts_dir):
    df = make_flows(n_per_class=3).rename(columns=PY_NAMES).drop(columns="Total Fwd Packets")
    with pytest.raises(InferenceError) as e:
        Predictor(artifacts_dir).analyze(df.to_csv(index=False).encode())
    msg = str(e.value)
    assert "Python cicflowmeter çıktısı olarak tanındı" in msg and "Total Fwd Packets" in msg


# ------------------------------------------------------------------ pcap -> CSV (gerçek paket)
def test_pcap_to_csv_units_and_lengths_match_cicids2017(tmp_path):
    pytest.importorskip("cicflowmeter")
    from scapy.all import IP, TCP, Ether, Raw, wrpcap
    from scripts.pcap_to_csv import convert

    pk = []

    def add(t, src, dst, sport, dport, flags, payload=b""):
        p = Ether() / IP(src=src, dst=dst) / TCP(sport=sport, dport=dport, flags=flags)
        p = p / Raw(payload) if payload else p
        p.time = 1_700_000_000 + t
        pk.append(p)

    a, b = "10.0.0.1", "10.0.0.2"
    for t, s, d, sp, dp, fl, pl in [(0.0, a, b, 40000, 80, "S", b""),
                                    (0.1, b, a, 80, 40000, "SA", b""),
                                    (0.3, a, b, 40000, 80, "PA", b"x" * 100),
                                    (0.5, b, a, 80, 40000, "PA", b"y" * 500),
                                    (0.8, a, b, 40000, 80, "A", b"")]:
        add(t, s, d, sp, dp, fl, pl)
    add(2.0, "10.0.0.3", b, 55555, 22, "S")                # tarama: SYN -> RST
    add(2.001, b, "10.0.0.3", 22, 55555, "RA")
    wrpcap(str(tmp_path / "x.pcap"), pk)

    n, errors = convert(tmp_path / "x.pcap", tmp_path / "x.csv")
    df = pd.read_csv(tmp_path / "x.csv").set_index("dst_port")
    assert n == 2 and errors == 0
    assert {ALIASES[f][0] for f in ALIASES} <= set(df.columns)   # 45 adın hepsi var
    s, scan = df.loc[80], df.loc[22]
    assert s["flow_duration"] == pytest.approx(800_000)          # mikrosaniye
    assert s["flow_iat_mean"] == pytest.approx(200_000)          # 4 aralık, toplam 0,8 sn
    assert (s["totlen_fwd_pkts"], s["totlen_bwd_pkts"]) == (100, 500)   # yalnızca yük
    assert s["flow_byts_s"] == pytest.approx(600 / 0.8)
    assert scan["pkt_len_max"] == 0 and scan["flow_iat_max"] == pytest.approx(1000)


# ------------------------------------------------------------------ Sunum modu (arayüz)
@pytest.fixture
def app_env(artifacts_dir, tmp_path, monkeypatch):
    demo = tmp_path / "demo"
    demo.mkdir()
    make_flows(n_per_class=20, seed=22).to_csv(demo / "demo_portscan.csv", index=False)
    monkeypatch.setattr(config, "ARTIFACTS_DIR", artifacts_dir)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "app.db")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(config, "DEMO_DIR", demo)
    st.cache_resource.clear()
    yield tmp_path
    st.cache_resource.clear()
    logger = get_security_logger(tmp_path / "logs")
    for h in list(logger.handlers):
        h.close()
        logger.removeHandler(h)


def _sidebar_button(at, label):
    return next(b for b in at.sidebar.button if b.label == label)


def test_presentation_buttons_analyze_without_upload(app_env):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.run()
    labels = [b.label for b in at.sidebar.button]
    assert labels == ["Normal trafik", "DDoS saldırısı", "Port taraması", "Karma saldırılar"]
    assert _sidebar_button(at, "Normal trafik").disabled          # dosya yok -> pasif
    assert not _sidebar_button(at, "Port taraması").disabled

    at.sidebar.radio[0].set_value("Model Hakkında")               # başka sayfadan da çalışır
    at.run()
    _sidebar_button(at, "Port taraması").click()
    at.run()
    assert not at.exception
    assert at.sidebar.radio[0].value == "Analiz"
    assert any(s.value == "Sonuç: demo_portscan.csv" for s in at.subheader)
    assert any("Port taraması" in m.value for m in at.markdown)   # turuncu UYARI kartı
    conn = database.connect(app_env / "app.db")
    assert database.list_analyses(conn)["dosya_adi"].tolist() == ["demo_portscan.csv"]
    conn.close()
    at.run()                                                      # yeniden çizimde tekrar analiz yok
    conn = database.connect(app_env / "app.db")
    assert len(database.list_analyses(conn)) == 1
    conn.close()


def test_app_shows_converted_format_info(app_env):
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    at.run()
    csv = make_flows(n_per_class=10, seed=23).rename(columns=PY_NAMES).to_csv(index=False)
    at.file_uploader[0].set_value(("tarama_akislar.csv", csv.encode(), "text/csv"))
    at.run()
    at.button[0].click()
    at.run()
    assert not at.exception
    assert any("Python cicflowmeter" in i.value for i in at.info)
