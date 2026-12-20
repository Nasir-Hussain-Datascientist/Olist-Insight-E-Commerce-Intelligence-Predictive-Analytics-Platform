# Reproducibility Instructions

## Requirements
Python >= 3.10 (verified on 3.12), packages in `requirements.txt`. No network or database server needed.

## Steps
```bash
git clone <repo> && cd olist
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# Place the 9 Olist CSVs in data/raw/  (Kaggle: olistbr/brazilian-ecommerce; or unzip archive.zip into data/raw)
python run_pipeline.py            # full pipeline (~8-10 min on 1 CPU)
python run_tests.py               # 60+ tests, results in docs/test_results.md
```
Options: `python run_pipeline.py --skip-ml` (skip model training), `--from-stage sql` (resume).

## Determinism
All random processes use seed 42 (`src/config.py`). Tests prove: warehouse rebuild yields identical table checksums; segmentation output file is byte-identical across runs; seeded boosting is repeatable. Expect identical numbers on the same library versions; minor floating-point differences (e.g. permutation importance) may appear across scikit-learn versions.

## Kaggle download (only if data/raw is empty)
Create an API token (Kaggle -> Settings -> API), set `KAGGLE_USERNAME`/`KAGGLE_KEY` (see `.env.example`), then `pip install kaggle && kaggle datasets download -d olistbr/brazilian-ecommerce -p data/raw --unzip`.

## Verified environment of the delivered run
Python 3.12.3, pandas 3.0.6, numpy 2.5.4, scikit-learn 1.9.1, SciPy 1.18.1, matplotlib 3.11.2, SQLite 3.45.1, 1 CPU / 3 GB RAM.
