# Machine Learning (`backend/app/ml/`)

Isolated home for all dengue Watch ML work. API services, frontend UI, and docs
do not live here.

## Scope

1. **Baseline first:** train on historical district case data and produce a
   reproducible forecast baseline (new results from past data).
2. **Then improve:** compare and add algorithms (for example boosting), plus
   ANN/sequence models and CNN-based breeding-site features later.

## Boundaries

| Location | Responsibility |
|----------|----------------|
| `backend/app/ml/` | ML code only (training, features, evaluation, model load/save) |
| `data/` | Datasets and model input files |
| `docs/` | Project documentation |
| `frontend/` | Web UI only |

## Status

- **Done:** CSV loader (`data_loader.py`) that schema-validates
  `data/Dengue_Data_2010_2020.csv` into a panel (`date`, `city`, `value`).
- **Done:** Temporal splits (`temporal_split.py`) — cutoff split and
  expanding-window walk-forward folds (no future leakage).
- **Next:** forecast baseline trained on past months, scored on later months.
