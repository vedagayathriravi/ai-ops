"""Transformations for the Olist orders dataset."""

import pandas as pd

from app.etl.common import normalize_missing_values, remove_duplicates
from app.etl.exceptions import ETLValidationError

ORDER_ID = "order_id"
PURCHASED_AT = "order_purchase_timestamp"
DELIVERED_AT = "order_delivered_customer_date"
ESTIMATED_AT = "order_estimated_delivery_date"

REQUIRED_COLUMNS = {ORDER_ID, PURCHASED_AT, DELIVERED_AT, ESTIMATED_AT}
TIMESTAMP_COLUMNS = {
    PURCHASED_AT,
    "order_approved_at",
    "order_delivered_carrier_date",
    DELIVERED_AT,
    ESTIMATED_AT,
}


def transform_olist(frame: pd.DataFrame) -> pd.DataFrame:
    """Clean Olist orders and derive delivery performance features."""
    missing_columns = REQUIRED_COLUMNS.difference(frame.columns)
    if missing_columns:
        columns = ", ".join(sorted(missing_columns))
        raise ETLValidationError(f"Olist CSV is missing required columns: {columns}")

    cleaned = normalize_missing_values(frame)
    cleaned = cleaned.dropna(subset=[ORDER_ID])
    cleaned = remove_duplicates(cleaned, subset=[ORDER_ID])

    for column in TIMESTAMP_COLUMNS.intersection(cleaned.columns):
        cleaned[column] = pd.to_datetime(cleaned[column], errors="coerce", utc=True)

    delivery_duration = cleaned[DELIVERED_AT] - cleaned[PURCHASED_AT]
    delivery_days = delivery_duration.dt.total_seconds().div(86_400)
    # Negative delivery durations are impossible and are treated as invalid source data.
    cleaned["delivery_days"] = delivery_days.mask(delivery_days < 0).round(2)

    delay_duration = cleaned[DELIVERED_AT] - cleaned[ESTIMATED_AT]
    cleaned["delay_days"] = delay_duration.dt.total_seconds().div(86_400).round(2)
    cleaned["is_late"] = cleaned["delay_days"].gt(0).astype("boolean")
    cleaned.loc[cleaned["delay_days"].isna(), "is_late"] = pd.NA
    return cleaned
