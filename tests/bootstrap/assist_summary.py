# assist_summary.py – bảng ASSIST2009 (Mục 6.6): mean ± sd từ registry và Δ từ run_boot.py
# Chạy ở gốc repo:
#   python tests/bootstrap/assist_summary.py \
#       --registry $RUNS_A/registry/registry.csv \
#       --boot_dkt tests/bootstrap/out/boot_assist_dkt_pairs.csv \
#       --boot_skt tests/bootstrap/out/boot_assist_skt_pairs.csv \
#       --out tests/bootstrap/summary/assist
# Quy ước "clear" như Mục 5.2: cùng dấu ở mọi run và CI loại 0 ở hơn nửa số run.
import argparse, os
import pandas as pd

ROWS = [("DKT", "DKT", "A"), ("DKT-PQC", "DKT", "C"),
        ("simpleKT", "SIMPLEKT", "pyKT"), ("simpleKT-PQC", "SIMPLEKT", "C")]
MAP = {"DKT − A": None}


def norm(s):
    return " ".join(str(s).replace("−", "-").replace("–", "-").split())


def ms(s, nd=4):
    if len(s) < 2:
        return f"{s.iloc[0]:.{nd}f}"
    return f"{s.mean():.{nd}f} $\\pm$ {s.std(ddof=1):.{nd}f}"


def pairs_summary(path):
    d = pd.read_csv(path)
    out = []
    for (cmp_, met), g in d.groupby(["so_sanh", "metric"]):
        n = len(g)
        pos = int((g["delta"] > 0).sum())
        up, dn = int((g["lo"] > 0).sum()), int((g["hi"] < 0).sum())
        same = pos in (0, n)
        k = up if pos == n else dn
        level = "rõ" if (same and k > n / 2) else ("xu hướng" if same else "chưa phân biệt")
        out.append(dict(so_sanh=norm(cmp_), metric=met, n=n, mean=g["delta"].mean(),
                        min=g["delta"].min(), max=g["delta"].max(),
                        duong=pos, ci_tren=up, ci_duoi=dn, muc=level))
    return pd.DataFrame(out)


def main(a):
    reg = pd.read_csv(a.registry)
    reg = reg[reg["seed"] == a.seed]
    print("Cột registry:", list(reg.columns))
    body = []
    for label, model, variant in ROWS:
        d = reg[(reg["model"] == model) & (reg["variant"] == variant)]
        if len(d) != 5:
            print(f"CẢNH BÁO: {label} có {len(d)} run, mong đợi 5")
        if d.empty:
            continue
        acc = f"{d['acc'].mean():.4f}" if "acc" in d else "[..]"
        body.append(f"{label} & {len(d)} & {ms(d['auc'])} & {acc} & {d['brier'].mean():.4f} & "
                    f"{ms(d['ece'])} & {int(d['n_params'].iloc[0]):,} \\\\".replace(",", "\\,"))
    print("\nCÁC HÀNG BẢNG:\n" + "\n".join(body))

    ps = pd.concat([pairs_summary(a.boot_dkt), pairs_summary(a.boot_skt)], ignore_index=True)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    ps.round(5).to_csv(f"{a.out}_pairs.csv", index=False)
    print("\nΔ (PQC − baseline):\n" + ps.round(5).to_string(index=False))

    print("\nCÁC DÒNG Δ CHO LaTeX (đậm khi rõ; Brier/ECE giảm là tốt):")
    for cmp_, g in ps.groupby("so_sanh"):
        cells = []
        for r in g.itertuples():
            v = f"{r.mean:+.4f}"
            v = f"$\\mathbf{{{v}}}$" if r.muc == "rõ" else f"${v}$"
            cells.append(f"{r.metric[1:]} {v} ({r.duong};{r.ci_tren}/{r.ci_duoi})")
        print(f"{cmp_}: " + ", ".join(cells))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--registry", required=True)
    ap.add_argument("--boot_dkt", required=True)
    ap.add_argument("--boot_skt", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="tests/bootstrap/summary/assist")
    main(ap.parse_args())