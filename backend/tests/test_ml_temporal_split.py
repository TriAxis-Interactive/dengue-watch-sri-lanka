"""Unit tests for temporal train/validation splits."""

from __future__ import annotations

import pandas as pd
import pytest

from app.ml.temporal_split import (
    TemporalSplit,
    iter_expanding_window_splits,
    split_by_cutoff,
)


def _panel(rows: list[tuple[str, str, int]]) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=["date", "city", "value"])
    frame["date"] = pd.to_datetime(frame["date"])
    frame["city"] = frame["city"].astype("string")
    frame["value"] = frame["value"].astype("int64")
    return frame


def test_split_by_cutoff_puts_earlier_months_in_train() -> None:
    frame = _panel(
        [
            ("2010-01-01", "Colombo", 10),
            ("2010-02-01", "Colombo", 20),
            ("2010-03-01", "Colombo", 30),
            ("2010-01-01", "Gampaha", 11),
            ("2010-02-01", "Gampaha", 21),
            ("2010-03-01", "Gampaha", 31),
        ]
    )

    result = split_by_cutoff(frame, cutoff="2010-02-01")

    assert isinstance(result, TemporalSplit)
    assert list(result.train["date"].dt.strftime("%Y-%m-%d").unique()) == [
        "2010-01-01",
        "2010-02-01",
    ]
    assert list(result.validation["date"].dt.strftime("%Y-%m-%d").unique()) == [
        "2010-03-01",
    ]
    assert len(result.train) == 4
    assert len(result.validation) == 2
    assert result.cutoff == pd.Timestamp("2010-02-01")


def test_split_by_cutoff_rejects_empty_train_or_validation() -> None:
    frame = _panel(
        [
            ("2010-01-01", "Colombo", 10),
            ("2010-02-01", "Colombo", 20),
        ]
    )

    with pytest.raises(ValueError, match="empty validation"):
        split_by_cutoff(frame, cutoff="2010-02-01")

    with pytest.raises(ValueError, match="empty train"):
        split_by_cutoff(frame, cutoff="2009-12-01")


def test_split_by_cutoff_requires_date_column() -> None:
    frame = pd.DataFrame({"city": ["Colombo"], "value": [1]})

    with pytest.raises(ValueError, match="date"):
        split_by_cutoff(frame, cutoff="2010-01-01")


def test_iter_expanding_window_splits_yields_non_overlapping_folds() -> None:
    rows: list[tuple[str, str, int]] = []
    for month in range(1, 7):
        rows.append((f"2010-{month:02d}-01", "Colombo", month * 10))
        rows.append((f"2010-{month:02d}-01", "Gampaha", month * 11))
    frame = _panel(rows)

    folds = list(
        iter_expanding_window_splits(
            frame,
            min_train_periods=3,
            validation_periods=1,
        )
    )

    assert len(folds) == 3
    for fold in folds:
        assert fold.train["date"].max() == fold.cutoff
        assert fold.validation["date"].min() > fold.cutoff
        assert set(fold.train["date"]) & set(fold.validation["date"]) == set()
    assert folds[0].cutoff == pd.Timestamp("2010-03-01")
    assert folds[-1].cutoff == pd.Timestamp("2010-05-01")
