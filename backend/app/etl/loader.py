"""Transactional PostgreSQL loading operations for processed datasets."""

import logging

import pandas as pd
from sqlalchemy import Engine

logger = logging.getLogger(__name__)


def load_frame(
    frame: pd.DataFrame,
    table_name: str,
    engine: Engine,
    chunk_size: int,
) -> None:
    """Replace a target table with a processed frame inside one transaction."""
    if frame.empty:
        raise ValueError(f"Refusing to replace {table_name} with an empty dataset")

    with engine.begin() as connection:
        frame.to_sql(
            table_name,
            con=connection,
            if_exists="replace",
            index=False,
            chunksize=chunk_size,
            method="multi",
        )
    logger.info("Loaded %d records into %s", len(frame), table_name)
