"""Unit tests for the dengue cases CSV loader."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.ml.data_loader import default_dengue_csv_path, load_dengue_cases_csv


def test_load_dengue_cases_csv_returns_normalized_panel(tmp_path: Path) -> None:
    csv_path = tmp_path / "sample.csv"
    csv_path.write_text(
        "Date,City,Value\n2010-01-01,Colombo,584\n2010-02-01,Gampaha,100\n",
        encoding="utf-8",
    )

    frame = load_dengue_cases_csv(csv_path)

    assert list(frame.columns) == ["date", "city", "value"]
    assert len(frame) == 2
    assert str(frame.loc[0, "date"].date()) == "2010-01-01"
    assert frame.loc[0, "city"] == "Colombo"
    assert int(frame.loc[0, "value"]) == 584


def test_load_dengue_cases_csv_rejects_missing_columns(tmp_path: Path) -> None:
    csv_path = tmp_path / "bad.csv"
    csv_path.write_text("Date,City\n2010-01-01,Colombo\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Missing required columns"):
        load_dengue_cases_csv(csv_path)


def test_load_dengue_cases_csv_rejects_empty_file(tmp_path: Path) -> None:
    csv_path = tmp_path / "empty.csv"
    csv_path.write_text("Date,City,Value\n", encoding="utf-8")

    with pytest.raises(ValueError, match="no data rows"):
        load_dengue_cases_csv(csv_path)


def test_load_dengue_cases_csv_rejects_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist.csv"

    with pytest.raises(FileNotFoundError):
        load_dengue_cases_csv(missing)


def test_default_dengue_csv_path_points_at_repo_dataset() -> None:
    path = default_dengue_csv_path()

    assert path.name == "Dengue_Data_2010_2020.csv"
    assert path.is_file()
    frame = load_dengue_cases_csv(path)
    assert len(frame) == 3432
    assert list(frame.columns) == ["date", "city", "value"]
