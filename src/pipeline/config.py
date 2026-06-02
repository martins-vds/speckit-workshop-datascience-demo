"""Configuration loading from environment variables and .env file."""

import os

from dotenv import load_dotenv

load_dotenv()

SODA_APP_TOKEN: str | None = os.getenv("SODA_APP_TOKEN") or None
DUCKDB_PATH: str = os.getenv("DUCKDB_PATH", "./data/iowa_liquor.duckdb")
SODA_BASE_URL: str = os.getenv(
    "SODA_BASE_URL", "https://data.iowa.gov/resource/m3tr-qhgy.json"
)
PAGE_SIZE: int = int(os.getenv("PAGE_SIZE", "50000"))
