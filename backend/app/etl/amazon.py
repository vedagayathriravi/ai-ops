"""Transformations for common CSV exports of the Amazon Reviews dataset."""

import pandas as pd

from app.etl.common import normalize_missing_values, remove_duplicates

# Public Amazon review exports use several schemas; these known columns are handled
# when present without inventing values for absent fields.
TEXT_COLUMNS = {"reviewText", "review_body", "review_content", "summary"}
RATING_COLUMNS = {"overall", "star_rating", "rating"}
IDENTIFIER_COLUMNS = ("review_id", "reviewerID", "user_id", "asin", "product_id")


def _convert_timestamps(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize known Unix and textual review timestamps to UTC."""
    converted = frame.copy()
    if "unixReviewTime" in converted:
        converted["unixReviewTime"] = pd.to_datetime(
            pd.to_numeric(converted["unixReviewTime"], errors="coerce"),
            unit="s",
            errors="coerce",
            utc=True,
        )

    candidates = {
        column
        for column in converted.columns
        if any(token in column.lower() for token in ("date", "time", "timestamp"))
        and column != "unixReviewTime"
    }
    for column in candidates:
        converted[column] = pd.to_datetime(converted[column], errors="coerce", utc=True)
    return converted


def transform_amazon(frame: pd.DataFrame) -> pd.DataFrame:
    """Clean Amazon reviews while preserving the source schema."""
    cleaned = normalize_missing_values(frame)

    for column in RATING_COLUMNS.intersection(cleaned.columns):
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
        cleaned.loc[~cleaned[column].between(1, 5), column] = pd.NA

    # Missing review text is represented explicitly instead of dropping valid ratings.
    for column in TEXT_COLUMNS.intersection(cleaned.columns):
        cleaned[column] = cleaned[column].fillna("")

    cleaned = _convert_timestamps(cleaned)
    deduplication_key = [
        column for column in IDENTIFIER_COLUMNS if column in cleaned.columns
    ]
    return remove_duplicates(cleaned, subset=deduplication_key or None)
