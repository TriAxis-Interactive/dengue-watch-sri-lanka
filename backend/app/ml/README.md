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
| `data/` | Datasets and model input files (upload when ready) |
| `docs/` | Project documentation |
| `frontend/` | Web UI only |

## Status

Package scaffold only. No training pipeline or model code yet. Dataset upload
is pending.
