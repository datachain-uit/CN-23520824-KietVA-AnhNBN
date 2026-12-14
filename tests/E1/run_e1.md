# E1 – Độ khó học được so với tỉ lệ sai thực nghiệm

Script: `e1_difficulty.py` (bản 05/12/2026). Chạy trên CPU, fold 0, seed 0.
Định nghĩa và ngưỡng giữ nguyên bản đã duyệt 28/11: `--thr_all 0.5`, `--thr_kc 0.3`, `--min_n 30`, `--min_q_per_kc 10`, `--n_boot 1000`.

## 1. Checkpoint và dữ liệu

| Mô hình | Checkpoint | run_id gốc | Nguồn |
| --- | --- | --- | --- |
| AKT | `AKT/model.ckpt` | `AKT_pyKT_f0_s42_20261025-1009` | `runs trên drive` |
| simpleKT | `simpleKT/model.ckpt` | `SIMPLEKT_pyKT_f0_s42_20261025-1447` | `runs trên drive` |

- Dữ liệu: `train_valid_sequences.csv` (bỏ `fold == 0` làm phần validation).
- pyKT: eec087e.

## 2. Lệnh chạy

Chạy ở thư mục chứa `e1_difficulty.py`, `train_valid_sequences.csv`, `AKT/`, `simpleKT/`.

```bash
mkdir -p tests/E1

# AKT
python e1_difficulty.py \
  --ckpt AKT/model.ckpt \
  --train_csv train_valid_sequences.csv \
  --valid_fold 0 \
  --out e1_akt_f0.csv 2>&1 | tee tests/E1/e1_akt_f0.log

# simpleKT
python e1_difficulty.py \
  --ckpt simpleKT/model.ckpt \
  --train_csv train_valid_sequences.csv \
  --valid_fold 0 \
  --out e1_simplekt_f0.csv 2>&1 | tee tests/E1/e1_simplekt_f0.log
```

Thư viện: numpy, pandas, torch, scipy.

## 3. Kết quả (5 827 câu có ít nhất 30 lần trả lời; 198 KC có ít nhất 10 câu)

| Mô hình | ρ toàn bộ | \|ρ\| [CI 95%] | Trung vị ρ trong KC (theo dấu toàn bộ) | Trung vị ρ trong KC (chưa xoay dấu) | Tỉ lệ KC có ρ > 0 | Trung vị \|ρ\| theo KC | Trần \|ρ\| | Theo luật đặt trước | Không phụ thuộc dấu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AKT | −0.008 | 0.008 [0.001; 0.039] | −0.405 | +0.405 | 0.551 | 0.817 | 0.977 | lệch đáng kể | **lệch một phần** |
| simpleKT | +0.037 | 0.037 [0.008; 0.065] | +0.165 | +0.165 | 0.561 | 0.588 | 0.977 | lệch đáng kể | lệch đáng kể |

Các số cũ trùng với báo cáo 05/12. Ba số mới (trung vị ρ chưa xoay dấu, tỉ lệ KC có ρ > 0, trung vị \|ρ\| theo KC) là phần bổ sung theo quyết định 7.2.

Log: `tests/E1/e1_akt_f0.log`, `tests/E1/e1_simplekt_f0.log`.

## 4. Thảo luận

**Kết luận dùng cho khóa luận.** AKT ghi là "lệch một phần". Theo luật đặt trước, E1 là "lệch đáng kể", nhưng điều kiện (ii) phụ thuộc quy ước dấu: với AKT, ρ toàn bộ = −0.008, gần 0, nên dấu dùng để xoay ρ trong KC là tùy ý (đổi dấu đồng thời mọi tham số độ khó và các vector nhân với chúng không làm đổi đầu ra của AKT). Lấy hướng làm ρ trong KC dương thì trung vị là +0.405 ≥ 0.3, nên (ii) sai và chỉ (i) đúng. Với simpleKT, trung vị là +0.165 < 0.3 theo cả hai cách đọc, nên kết luận vẫn là "lệch đáng kể".

**Cách đọc hai số mới.**
- Tỉ lệ KC có ρ > 0 là 0.551 (AKT) và 0.561 (simpleKT), xa 1. Hướng của độ khó học được không thống nhất giữa các KC: khoảng 55% KC cùng chiều và 45% ngược chiều với tỉ lệ sai.
- Trung vị \|ρ\| theo KC là 0.817 (AKT) và 0.588 (simpleKT), lớn hơn hẳn 0.405. Trong từng KC, thứ tự độ khó học được khớp khá mạnh với tỉ lệ sai, nhưng chiều khớp thay đổi theo KC.
- Hai số này cho thấy trung vị có dấu gần 0 (hoặc nhỏ) là do các KC triệt tiêu nhau về dấu, không phải do độ khó học được không mang thông tin.

**Giải thích.** Ở AKT, độ khó vào mô hình qua tích μ_q·d_c với d_c là vector riêng của từng KC, nên μ_q chỉ có nghĩa so với d_c của KC đó, không phải một thang độ khó chung giữa các câu. Số liệu khớp với điều này: \|ρ\| toàn bộ ≈ 0 dù tỉ lệ sai thực nghiệm rất ổn định (độ tin cậy split-half 0.954, trần \|ρ\| ≈ 0.977), còn trong cùng KC thì thứ tự khá đúng. Ở simpleKT, độ khó lấy từ thành phần chính thứ nhất của vector câu hỏi, và dấu của thành phần này cũng tùy ý, nên mức khớp yếu hơn AKT.

**Hệ quả cho C2.** Kết quả ủng hộ việc dùng một độ khó b_q trên thang logit, so sánh được giữa các câu, kèm ràng buộc nhận dạng (thiết kế C2, Bảng 6.2, mục 2).

**Giới hạn.**
- Chỉ một fold (fold 0), một seed.
- Trung vị \|ρ\| theo KC có mức nền do nhiễu: KC có ít nhất 10 câu thì \|ρ\| ngẫu nhiên đã khác 0. Chưa đo mức nền này (có thể xáo trộn tỉ lệ sai trong từng KC rồi tính lại).
- Checkpoint lấy từ dataset Kaggle; run_id gốc ghi ở mục 1.
