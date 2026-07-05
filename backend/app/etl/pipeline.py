"""Command-line orchestration for the complete Phase 3 ETL pipeline."""

import logging
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import Engine

from app.config.logging import configure_logging
from app.config.settings import Settings, settings
from app.database.session import engine
from app.etl.amazon import transform_amazon
from app.etl.common import read_csv, save_csv
from app.etl.loader import load_frame
from app.etl.olist import transform_olist

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PipelineResult:
    """Record counts and output paths emitted by a successful pipeline run."""

    olist_rows: int
    amazon_rows: int
    olist_output: Path
    amazon_output: Path


def run_pipeline(config: Settings, database_engine: Engine) -> PipelineResult:
    """Extract, transform, save, and load both configured datasets."""
    logger.info("Reading Olist data from %s", config.olist_csv_path)
    olist = transform_olist(read_csv(config.olist_csv_path))

    logger.info("Reading Amazon review data from %s", config.amazon_csv_path)
    amazon = transform_amazon(read_csv(config.amazon_csv_path))

    olist_output = config.processed_data_dir / "olist_orders_processed.csv"
    amazon_output = config.processed_data_dir / "amazon_reviews_processed.csv"
    save_csv(olist, olist_output)
    save_csv(amazon, amazon_output)

    load_frame(olist, "olist_orders_processed", database_engine, config.etl_chunk_size)
    load_frame(amazon, "amazon_reviews_processed", database_engine, config.etl_chunk_size)

    return PipelineResult(
        olist_rows=len(olist),
        amazon_rows=len(amazon),
        olist_output=olist_output,
        amazon_output=amazon_output,
    )


def main() -> None:
    """Run the configured pipeline as a command-line process."""
    configure_logging(settings.log_level)
    result = run_pipeline(settings, engine)
    logger.info("ETL completed: %s", result)


if __name__ == "__main__":
    main()
