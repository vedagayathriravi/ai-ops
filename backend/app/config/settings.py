"""Environment-backed application settings loaded from a local .env file."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Local development values are loaded before the immutable settings object is built.
load_dotenv()


def _get_bool(name: str, default: bool = False) -> bool:
    """Parse a conventional boolean environment variable."""
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime configuration sourced from environment variables."""

    app_name: str = os.getenv(
        "APP_NAME", "AI Operations Intelligence Platform"
    )
    app_version: str = os.getenv("APP_VERSION", "0.1.0")
    environment: str = os.getenv("ENVIRONMENT", "development")
    debug: bool = _get_bool("DEBUG")
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/ai_ops",
    )
    olist_csv_path: Path = Path(
        os.getenv("OLIST_CSV_PATH", "data/raw/olist_orders_dataset.csv")
    )
    amazon_csv_path: Path = Path(
        os.getenv("AMAZON_CSV_PATH", "data/raw/amazon_reviews.csv")
    )
    processed_data_dir: Path = Path(
        os.getenv("PROCESSED_DATA_DIR", "data/processed")
    )
    etl_chunk_size: int = int(os.getenv("ETL_CHUNK_SIZE", "10000"))
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
    ai_max_result_rows: int = int(os.getenv("AI_MAX_RESULT_ROWS", "100"))
    ai_sql_timeout_ms: int = int(os.getenv("AI_SQL_TIMEOUT_MS", "5000"))
    embedding_model: str = os.getenv(
        "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
    )
    faiss_index_path: Path = Path(
        os.getenv("FAISS_INDEX_PATH", "data/faiss/sop_index")
    )
    rag_chunk_size: int = int(os.getenv("RAG_CHUNK_SIZE", "1000"))
    rag_chunk_overlap: int = int(os.getenv("RAG_CHUNK_OVERLAP", "200"))
    rag_top_k: int = int(os.getenv("RAG_TOP_K", "5"))
    max_pdf_bytes: int = int(os.getenv("MAX_PDF_BYTES", "10485760"))
    anomaly_contamination: float = float(
        os.getenv("ANOMALY_CONTAMINATION", "0.05")
    )
    anomaly_min_samples: int = int(os.getenv("ANOMALY_MIN_SAMPLES", "10"))
    anomaly_max_rows: int = int(os.getenv("ANOMALY_MAX_ROWS", "250000"))
    anomaly_max_results: int = int(os.getenv("ANOMALY_MAX_RESULTS", "100"))


settings = Settings()
