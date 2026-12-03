# pqc_exact_tools.py – simpleKT-PQC với ranh giới câu chính xác: biến thể gộp câu trong cùng
# pipeline, kiểm thử còn thiếu và cổng đối chiếu G0 (nhận xét 28/11, mục 6.3).
#
# Dùng trong notebook simplekt-pqc-cus-f0-s42.ipynb, SAU các ô định nghĩa group_start,
# repeat_flags_from_qidxs và simpleKT_PQC:
#     from pqc_exact_tools import *
#
# 1. Hai quy ước nhóm, chỉ khác ở mask attention (khung 6.3 của nhận xét):
#      exact  – nhóm theo is_repeat (file huấn luyện) / qidxs (file test), như notebook hiện tại;
#      merged – các dòng liền kề cùng mã câu hỏi là một nhóm (quy ước của simpleKT-PQC trong bài).
#    Tập dòng tính loss và tập câu được chấm LUÔN lấy theo exact ở cả hai biến thể, để hai lần
#    chạy chấm đúng cùng một tập câu và paired bootstrap (boot_metrics.py) dùng được.
# 2. test_immediate_repeat(model): T4 – lần trả lời liền trước của câu lặp được đọc (exact)
#    và không được đọc (merged).
# 3. python pqc_exact_tools.py groups --csv <file> [--qidxs]: T5 – tỉ lệ nhóm “gộp” (hai lần trả
#    lời trong một nhóm) theo quy ước exact phải bằng 0; in thêm số chỗ quy ước merged sẽ gộp.
# 4. python pqc_exact_tools.py g0 ...: cổng đối chiếu G0 (số câu, tập câu, AUC so với pyKT).
import argparse

import numpy as np
import pandas as pd
import torch

__all__ = ["exact_flags", "merged_flags", "group_flags", "loss_mask",
           "test_immediate_repeat", "check_groups"]


# ---------------------------------------------------------------- 1. quy ước nhóm
def exact_flags(batch):
    """Cờ 'cùng câu với dòng trước' theo ranh giới chính xác (giống notebook)."""
    if "qidxs" in batch and batch["qidxs"] is not None:
        q = batch["qidxs"]
        rep = torch.zeros_like(q)
        rep[:, 1:] = ((q[:, 1:] == q[:, :-1]) & (q[:, 1:] >= 0)).long()
        return rep
    return batch["is_repeat"]


def merged_flags(batch):
    """Quy ước gộp: dòng liền kề cùng mã câu hỏi coi là cùng câu, kể cả khi đó là hai lần
    trả lời liền nhau của cùng một câu."""
    q, real = batch["questions"], batch.get("real")
    if real is None:
        real = torch.ones_like(q, dtype=torch.bool)
    rep = torch.zeros_like(q)
    rep[:, 1:] = ((q[:, 1:] == q[:, :-1]) & real[:, 1:] & real[:, :-1]).long()
    return rep


def group_flags(batch, mode):
    if mode == "exact":
        return exact_flags(batch)
    if mode == "merged":
        return merged_flags(batch)
    raise ValueError(f"mode phải là 'exact' hoặc 'merged', nhận '{mode}'")


def loss_mask(batch, group_start):
    """Dòng tính loss / được chấm: như notebook, nhưng luôn theo ranh giới chính xác."""
    return (batch["selectmasks"] == 1) & (group_start(exact_flags(batch)) > 0)


# ---------------------------------------------------------------- 2. kiểm thử T4
@torch.no_grad()
def test_immediate_repeat(model, atol=1e-6):
    """Chuỗi: câu 7 (2 KC) trả lời hai lần liền nhau, rồi câu 9 (1 KC).
    exact : dòng 2–3 (lần 2 của câu 7) phải đổi khi đổi nhãn dòng 0–1 (lần 1);
            dòng 3 không đổi khi đổi nhãn dòng 2 (cùng lần trả lời).
    merged: dòng 2–3 không đổi khi đổi nhãn dòng 0–1 (đây là điểm yếu của quy ước gộp)."""
    model.eval()
    dev = next(model.parameters()).device
    T = lambda x: torch.tensor([x], device=dev)
    base = {"questions": T([7, 7, 7, 7, 9]), "concepts": T([1, 2, 1, 2, 3]),
            "responses": T([0, 0, 1, 1, 0]), "is_repeat": T([0, 1, 0, 1, 0]),
            "real": T([True] * 5), "selectmasks": T([1] * 5)}

    def run(mode, resp):
        d = dict(base, responses=T(resp))
        rep = group_flags(d, mode)
        d["is_repeat"] = rep          # notebook hiện tại đọc is_repeat khi không có qidxs
        d["group_flags"] = rep        # notebook đã vá (mục 6.3) đọc group_flags
        return model(d, return_logits=True)[0]

    flip_first = [1, 1, 1, 1, 0]      # đổi nhãn lần 1 (dòng 0–1)
    e0, e1 = run("exact", [0, 0, 1, 1, 0]), run("exact", flip_first)
    assert not torch.allclose(e0[2], e1[2], atol=atol), "exact: dòng 2 không đọc lần trả lời trước"
    assert not torch.allclose(e0[3], e1[3], atol=atol), "exact: dòng 3 không đọc lần trả lời trước"
    e2 = run("exact", [0, 0, 0, 1, 0])  # đổi nhãn dòng 2
    assert torch.allclose(e0[3], e2[3], atol=atol), "exact: dòng 3 đọc nhãn dòng 2 (rò rỉ trong câu)"
    m0, m1 = run("merged", [0, 0, 1, 1, 0]), run("merged", flip_first)
    assert torch.allclose(m0[2:4], m1[2:4], atol=atol), "merged: dòng 2–3 lại đọc lần trả lời trước"
    assert not torch.allclose(m0[4], m1[4], atol=atol), "merged: câu 9 không đọc câu 7"
    print("PASS T4: exact đọc lần trả lời liền trước của câu lặp; merged thì không")


# ---------------------------------------------------------------- 3. kiểm thử T5 trên file thật
def _ints(s):
    return np.array(str(s).split(","), dtype=np.int64)


def check_groups(csv_path, use_qidxs=False, max_rows=None):
    """Đếm nhóm theo quy ước exact trên file pyKT (train_valid_sequences.csv: is_repeat;
    file test có qidxs: --qidxs). Một nhóm là “gộp” nếu có hai mã câu khác nhau hoặc một KC
    xuất hiện hai lần (dấu hiệu hai lần trả lời trong một nhóm). Kết quả mong đợi: gộp = 0."""
    d = pd.read_csv(csv_path, nrows=max_rows)
    key = "qidxs" if use_qidxs else "is_repeat"
    n_grp = n_gop = n_merge_pos = n_cut = 0
    for q, c, k in zip(d["questions"], d["concepts"], d[key]):
        q, c, k = _ints(q), _ints(c), _ints(k)
        real = c >= 0
        q, c, k = q[real], c[real], k[real]
        if len(q) == 0:
            continue
        if use_qidxs:
            start = np.r_[True, k[1:] != k[:-1]]
        else:
            start = k == 0
            start[0] = True
            n_cut += int(k[0] != 0)                # cửa sổ bắt đầu giữa một câu
        sid = np.cumsum(start)
        n_grp += int(sid[-1])
        g = pd.DataFrame({"g": sid, "q": q, "c": c})
        bad = g.groupby("g").agg(nq=("q", "nunique"), n=("c", "size"), nc=("c", "nunique"))
        n_gop += int(((bad["nq"] > 1) | (bad["nc"] < bad["n"])).sum())
        # chỗ quy ước merged sẽ gộp: đầu nhóm mới nhưng cùng mã câu với dòng trước
        n_merge_pos += int((start[1:] & (q[1:] == q[:-1])).sum())
    print(f"{csv_path}: {len(d)} dòng, {n_grp} nhóm theo {key}")
    print(f"  nhóm gộp (exact): {n_gop}  -> {'ĐẠT' if n_gop == 0 else 'KHÔNG ĐẠT'} (G1-e)")
    print(f"  chỗ quy ước merged gộp hai lần trả lời: {n_merge_pos}")
    if not use_qidxs:
        print(f"  cửa sổ bắt đầu giữa một câu (is_repeat = 1 ở vị trí 0): {n_cut}")
    return n_gop, n_merge_pos


# ---------------------------------------------------------------- 4. cổng đối chiếu G0
def _auc(y, p):
    from sklearn.metrics import roc_auc_score
    return roc_auc_score(y, p)


def g0(custom, pykt, auc_ref, tol=0.005, n_expected=1099197, metric_fn=None):
    """custom: q_preds của biến thể merged trong pipeline tự viết (qidx, uid, y_true,
    p_late_mean). pykt: preds.parquet của simpleKT-PQC (pyKT) cùng fold, cùng seed."""
    a, b = pd.read_parquet(custom), pd.read_parquet(pykt)
    ok = True
    print(f"Số câu được chấm: tự viết {len(a)}, pyKT {len(b)}, mốc {n_expected}")
    ok &= len(a) == len(b) == n_expected
    same = set(a["qidx"]) == set(b["qidx"])
    print(f"Cùng tập qidx: {same}")
    ok &= same
    m = a.merge(b[["qidx", "y_true"]], on="qidx", suffixes=("", "_pykt"))
    lab = bool((m["y_true"] == m["y_true_pykt"]).all())
    print(f"Nhãn khớp trên mọi câu chung: {lab}")
    ok &= lab
    auc_c = _auc(a["y_true"], a["p_late_mean"])
    auc_b = _auc(b["y_true"], b["p_late_mean"])
    print(f"AUC tự viết (merged) {auc_c:.4f}; pyKT từ preds {auc_b:.4f}; mốc báo cáo {auc_ref:.4f}")
    gap = abs(auc_c - auc_ref)
    print(f"|chênh| = {gap:.4f} (ngưỡng {tol})")
    ok &= gap <= tol
    if metric_fn is not None:                  # hàm metric của nhóm trên dự đoán của pyKT
        mine = metric_fn(b["y_true"].to_numpy(), b["p_late_mean"].to_numpy())["auc"]
        print(f"Hàm metric của nhóm trên preds pyKT: {mine:.6f} (sklearn {auc_b:.6f})")
        ok &= abs(mine - auc_b) < 1e-6
    print("G0:", "ĐẠT" if ok else "KHÔNG ĐẠT – dừng, tìm nguyên nhân trước khi chạy fold 1–4")
    return ok


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("groups")
    s1.add_argument("--csv", required=True)
    s1.add_argument("--qidxs", action="store_true")
    s1.add_argument("--max_rows", type=int)
    s2 = sub.add_parser("g0")
    s2.add_argument("--custom", required=True)
    s2.add_argument("--pykt", required=True)
    s2.add_argument("--auc_ref", type=float, default=0.8162)
    s2.add_argument("--tol", type=float, default=0.005)
    s2.add_argument("--n_expected", type=int, default=1099197)
    a = ap.parse_args()
    if a.cmd == "groups":
        n_gop, _ = check_groups(a.csv, a.qidxs, a.max_rows)
        raise SystemExit(0 if n_gop == 0 else 1)
    raise SystemExit(0 if g0(a.custom, a.pykt, a.auc_ref, a.tol, a.n_expected) else 1)
