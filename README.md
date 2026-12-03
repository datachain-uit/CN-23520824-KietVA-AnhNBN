# Knowledge Tracing: thesis research repository

Research repository for the thesis stage of Nguyen Bui Nhat Anh (23520056) and
Vo Anh Kiet (23520824), on knowledge tracing (KT) with multi-KC questions.

This repository is a working repository: it holds experiments, run logs and
aggregated results produced after the TAIMMA submission. The code and results of
the TAIMMA paper ("Intra-Question Label Leakage in Knowledge Tracing with
Multi-KC Questions: A Controlled Study on XES3G5M") are reproduced in a separate
repository.

## Data

No dataset is included. Download the data from the original sources, under their
own licenses, and preprocess it with pyKT:

- XES3G5M: https://github.com/ai4ed/XES3G5M
- ASSIST2009: from its original source

Preprocessing uses pyKT (https://github.com/pykt-team/pykt-toolkit), commit
`eec087e`, which produces `train_valid_sequences.csv` and
`test_question_window_sequences.csv` for XES3G5M.

## Environment

- Python: 3.10+
- PyTorch: >=2.1
- pyKT: commit `eec087e`

GPU T4 runs were done on Kaggle.

## Layout

| Path | Content |
|---|---|
| `src/` |  |
| `notebooks/` |  |
| `tests/` | Overfitting, shuffled-label and intervention checks |
| `results/runs/` | One folder per run: config.json, env.json, history.csv (per epoch), metrics.json; most pyKT runs also have training, prediction and memory logs. |
| `results/runs/registry/` | `registry.csv` lists all runs; `approved.csv` lists the reviewed runs |


## Finding a run

Every run has an id, which is the name of its folder under `results/runs/`, for
example `SIMPLEKT_C_f0_s42_20261104-0831`. To find a run:

1. Look up its id in `results/runs/registry/registry.csv`.
2. Open `results/runs/<run_id>/config.json` for the configuration and
   `results/runs/<run_id>/metrics.json` for the metrics.

## Notebooks

All notebooks have their outputs cleared before being committed. The numbers
reported in the thesis come from `metrics.json` of each run, not from notebook
output.

## What is not included

- Datasets (see Data).
- Per-student prediction files (`preds.parquet`, `preds_raw.parquet`, and the
  `.txt` prediction files written by pyKT). They contain per-student data and
  are kept outside the repository.
- Model checkpoints.

## License

See `LICENSE`. pyKT and the datasets keep their own licenses.
