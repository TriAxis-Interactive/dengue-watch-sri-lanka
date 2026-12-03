"""Time-ordered train/validation splits for panel forecasting."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class TemporalSplit:
    """One chronological train/validation fold.

    ``cutoff`` is the last date included in ``train``. Validation contains
    only rows with ``date`` strictly after ``cutoff``.
    """

    train: pd.DataFrame
    validation: pd.DataFrame
    cutoff: pd.Timestamp


def split_by_cutoff(frame: pd.DataFrame, cutoff: str | pd.Timestamp) -> TemporalSplit:
    """Split a panel so training uses dates up to ``cutoff`` only.

    This prevents future leakage: validation months are always after training.
    """
    if "date" not in frame.columns:
        raise ValueError("Panel frame must include a 'date' column")

    cutoff_ts = pd.Timestamp(cutoff)
    dated = frame.copy()
    dated["date"] = pd.to_datetime(dated["date"])

    train = dated.loc[dated["date"] <= cutoff_ts].reset_index(drop=True)
    validation = dated.loc[dated["date"] > cutoff_ts].reset_index(drop=True)

    if train.empty:
        raise ValueError("Temporal split produced an empty train set")
    if validation.empty:
        raise ValueError("Temporal split produced an empty validation set")

    return TemporalSplit(train=train, validation=validation, cutoff=cutoff_ts)


def iter_expanding_window_splits(
    frame: pd.DataFrame,
    *,
    min_train_periods: int,
    validation_periods: int = 1,
) -> Iterator[TemporalSplit]:
    """Yield expanding-window walk-forward folds over unique panel dates.

    Each fold trains on all months up to a cutoff and validates on the next
    ``validation_periods`` unique dates only. The training window grows as
    the cutoff moves forward.
    """
    if min_train_periods < 1:
        raise ValueError("min_train_periods must be >= 1")
    if validation_periods < 1:
        raise ValueError("validation_periods must be >= 1")
    if "date" not in frame.columns:
        raise ValueError("Panel frame must include a 'date' column")

    periods = sorted(pd.to_datetime(frame["date"]).unique())
    last_start_index = len(periods) - validation_periods
    if last_start_index < min_train_periods:
        raise ValueError(
            "Not enough unique dates for the requested train/validation windows"
        )

    for train_end_index in range(min_train_periods - 1, last_start_index):
        cutoff = pd.Timestamp(periods[train_end_index])
        validation_end = pd.Timestamp(
            periods[train_end_index + validation_periods]
        )
        full = split_by_cutoff(frame, cutoff=cutoff)
        validation = full.validation.loc[
            full.validation["date"] <= validation_end
        ].reset_index(drop=True)
        if validation.empty:
            raise ValueError("Walk-forward fold produced an empty validation set")
        yield TemporalSplit(train=full.train, validation=validation, cutoff=cutoff)
