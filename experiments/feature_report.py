"""11. hafta: öznitelik önem raporu (Macro F1 sıralaması) ve Botnet karışıklığında üç grup.

Yöntem 9. hafta alarm eşiği seçimindekiyle aynı: model yalnızca alt-eğitimde eğitilir, her şey
doğrulama kümesinde ölçülür (experiments/alarm_threshold.py::validation_model). Test kümesine
dokunulmaz.

Permutation önemi yeniden hesaplanmaz: experiments/botnet_importance.py aynı model ve aynı
doğrulama kümesiyle onem_tablosu.csv'yi üretti (5 tekrar, Macro F1 düşüşü). Bu betik o tabloyu
okur, modeli yeniden eğitip grup sayılarının aynı çıktığını doğrular ve şunları üretir:
- onem_macro_f1_ilk15.png : Macro F1 permutation ilk 15 ile impurity önemi yan yana
- uc_grup_medyanlar.csv   : Macro F1 ilk 10 öznitelik için TP / FP / TN medyanları
- uc_grup_dagilim.png      : en önemli 3 öznitelikte üç grubun dağılımı
- uc_grup_ozet.json

Çalıştırma:
    python experiments/feature_report.py --sample-frac 0.05   # hızlı deneme
    python experiments/feature_report.py                      # tam veri
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.alarm_threshold import validation_model  # noqa: E402
from experiments.botnet_importance import groups  # noqa: E402
from run_pipeline import setup_logger, tr_int  # noqa: E402
from src import config  # noqa: E402

TOP_IMP = 15
TOP_MED = 10
TOP_PLOT = 3
GROUPS3 = ["TP", "FP", "TN"]
NAMES3 = {"TP": "(a) Doğru Botnet", "FP": "(b) Botnet sanılan Benign",
          "TN": "(c) Doğru Benign"}
COLORS3 = {"TP": "#C44E52", "FP": "#DD8452", "TN": "#55A868"}


def slog(x):
    return np.sign(x) * np.log10(1 + np.abs(x))


def three_group_medians(X_raw, masks, feats):
    """Her öznitelik için TP/FP/TN medyanı ve FP'nin hangi gruba yakın olduğu.

    Farklar slog(x) = sign(x)·log10(1+|x|) ölçeğinde (grafikteki ölçek) alınır: ağır kuyruklu
    sütunlarda std aykırı değerlere boğulur, log ölçeği ise "kaç basamak fark" diye okunur.
    konum: (FP − TN) / (TP − TN); 0 = Benign gibi, 1 = Botnet gibi (TP = TN ise tanımsız).
    """
    rows = []
    for f in feats:
        col = X_raw[f].to_numpy(dtype=float)
        med = {g: float(np.median(col[masks[g]])) for g in GROUPS3}
        lg = {g: slog(v) for g, v in med.items()}
        d_tp, d_tn = abs(lg["FP"] - lg["TP"]), abs(lg["FP"] - lg["TN"])
        gap = lg["TP"] - lg["TN"]
        rows.append({"oznitelik": f, "medyan_TP": med["TP"], "medyan_FP": med["FP"],
                     "medyan_TN": med["TN"], "fark_FP_TP_log": d_tp, "fark_FP_TN_log": d_tn,
                     "konum": (lg["FP"] - lg["TN"]) / gap if gap else np.nan,
                     "yakin": "TP" if d_tp < d_tn else ("TN" if d_tn < d_tp else "eşit")})
    return pd.DataFrame(rows)


def plot_importance15(imp, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    top = imp.sort_values("perm_macro_f1", ascending=False).head(TOP_IMP)[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(13, 6.5), sharey=True)
    axes[0].barh(top["oznitelik"], top["perm_macro_f1"], xerr=top["perm_macro_f1_std"],
                 color="#4C72B0")
    axes[0].set_title("Permutation önemi\n(karıştırınca Macro F1 düşüşü, doğrulama, 5 tekrar)")
    axes[1].barh(top["oznitelik"], top["impurity"], color="#8C8C8C")
    for y, (v, r) in enumerate(zip(top["impurity"], top["sira_impurity"])):
        axes[1].text(v, y, f"  {r}. sıra", va="center", fontsize=8)
    axes[1].set_title("RF feature_importances_ (impurity)\n(alt-eğitim + SMOTE verisinden)")
    for ax in axes:
        ax.grid(axis="x", alpha=0.3)
    fig.suptitle(f"Macro F1 permutation sıralamasında ilk {TOP_IMP} öznitelik")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def plot_three_groups(X_raw, masks, feats, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(feats), figsize=(5.2 * len(feats), 4.2))
    for ax, f in zip(np.atleast_1d(axes), feats):
        vals = {g: X_raw.loc[masks[g], f].to_numpy(dtype=float) for g in GROUPS3}
        t = {g: slog(v) for g, v in vals.items()}
        allv = np.concatenate(list(t.values()))
        bins = np.linspace(allv.min(), allv.max() + 1e-9, 41)
        for g in GROUPS3:
            ax.hist(t[g], bins=bins, density=True, histtype="step", lw=2, color=COLORS3[g],
                    label=f"{NAMES3[g]} ({tr_int(len(t[g]))})")
        ax.set_title(f)
        ax.set_xlabel("sign·log10(1 + |değer|)")
        ax.set_ylabel("yoğunluk (her grup kendi içinde)")
    np.atleast_1d(axes)[0].legend(fontsize=8)
    fig.suptitle("Üç grubun dağılımı (doğrulama kümesi)")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(config.DATA_DIR))
    ap.add_argument("--sample-frac", type=float, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    out = Path(args.out) if args.out else config.REPORTS_DIR / "hafta11"
    if args.sample_frac and not args.out:
        out = out / f"deneme_frac{args.sample_frac}"
    out.mkdir(parents=True, exist_ok=True)
    log = setup_logger(out / "uc_grup_log.txt")
    t0 = time.perf_counter()

    imp = pd.read_csv(out / "onem_tablosu.csv")      # botnet_importance.py çıktısı
    plot_importance15(imp, out / "onem_macro_f1_ilk15.png")

    M = validation_model(args, log)
    cn = M["class_names"]
    masks = groups(M["y_val"], M["pred"], cn.index("Benign"), cn.index("Botnet"))
    counts = {g: int(m.sum()) for g, m in masks.items()}
    log(f"Gruplar: {counts}")
    X_raw = M["X_val_raw"].reset_index(drop=True)

    by_macro = list(imp.sort_values("perm_macro_f1", ascending=False)["oznitelik"])
    med = three_group_medians(X_raw, masks, by_macro[:TOP_MED])
    med.to_csv(out / "uc_grup_medyanlar.csv", index=False, encoding="utf-8")
    plot_three_groups(X_raw, masks, by_macro[:TOP_PLOT], out / "uc_grup_dagilim.png")

    ozet = {"ornekleme_orani": args.sample_frac, "gruplar": counts,
            "ilk10_macro_f1": by_macro[:TOP_MED],
            "fp_yakin_sayilari": med["yakin"].value_counts().to_dict(),
            "konum_medyani": float(np.nanmedian(med["konum"])),
            "sure_dk": (time.perf_counter() - t0) / 60}
    (out / "uc_grup_ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    log(med.to_string())
    log(json.dumps(ozet, ensure_ascii=False))
    return ozet


if __name__ == "__main__":
    main()
