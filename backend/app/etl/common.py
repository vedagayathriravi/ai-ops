"""Reusable extraction, cleaning, and file-persistence operations."""

from pathlib import Path

import pandas as pd


def read_csv(path: Path) -> pd.DataFrame:
    """Read a UTF-8 CSV while preserving source values for transformation."""
    if not path.is_file():
        raise FileNotFoundError(f"Input CSV does not exist: {path}")
    return pd.read_csv(path, low_memory=False)


def normalize_missing_values(frame: pd.DataFrame) -> pd.DataFrame:
    """Standardize blank strings and common textual null markers as missing."""
    cleaned = frame.copy()
    text_columns = cleaned.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        cleaned[column] = cleaned[column].astype("string").str.strip()
        cleaned[column] = cleaned[column].replace(
            {"": pd.NA, "null": pd.NA, "None": pd.NA, "N/A": pd.NA}
        )
    return cleaned.dropna(how="all")


def remove_duplicates(
    frame: pd.DataFrame, subset: list[str] | None = None
) -> pd.DataFrame:
    """Keep the first deterministic occurrence of duplicate records."""
    return frame.drop_duplicates(subset=subset, keep="first").reset_index(drop=True)


def save_csv(frame: pd.DataFrame, path: Path) -> None:
    """Persist transformed data as a portable UTF-8 CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
