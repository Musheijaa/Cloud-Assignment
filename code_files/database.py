"""Database utilities for the patent data pipeline."""

import logging
import sqlite3
from pathlib import Path
from typing import Dict

import pandas as pd

from logging_config import DatabaseError

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS patents (
    patent_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    abstract TEXT,
    filing_date TEXT,
    year INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS inventors (
    inventor_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    country TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS companies (
    company_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS relationships (
    patent_id TEXT NOT NULL,
    inventor_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    PRIMARY KEY (patent_id, inventor_id, company_id),
    FOREIGN KEY (patent_id) REFERENCES patents(patent_id) ON DELETE CASCADE,
    FOREIGN KEY (inventor_id) REFERENCES inventors(inventor_id) ON DELETE CASCADE,
    FOREIGN KEY (company_id) REFERENCES companies(company_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_relationships_patent ON relationships(patent_id);
CREATE INDEX IF NOT EXISTS idx_relationships_inventor ON relationships(inventor_id);
CREATE INDEX IF NOT EXISTS idx_relationships_company ON relationships(company_id);
CREATE INDEX IF NOT EXISTS idx_patents_year ON patents(year);
CREATE INDEX IF NOT EXISTS idx_inventors_country ON inventors(country);
"""


def get_connection(db_path: str = "patent_analysis.db") -> sqlite3.Connection:
    """Open a SQLite connection with foreign key support."""
    try:
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path))
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        logger.info("Connected to database: %s", db_path)
        return conn
    except sqlite3.Error as e:
        logger.error("Failed to connect to database %s: %s", db_path, str(e))
        raise DatabaseError(f"Could not connect to {db_path}: {str(e)}") from e


def create_schema(conn: sqlite3.Connection) -> None:
    """Create the patent database schema."""
    try:
        logger.info("Creating database schema")
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        logger.info("Schema created successfully")
    except sqlite3.Error as e:
        logger.error("Failed to create schema: %s", str(e))
        raise DatabaseError(f"Could not create schema: {str(e)}") from e


def _insert_records(conn: sqlite3.Connection, table: str, columns: list[str], values: list[tuple]) -> int:
    """Insert records using INSERT OR IGNORE to avoid duplicates."""
    if not values:
        return 0

    placeholders = ", ".join("?" for _ in columns)
    query = f"INSERT OR IGNORE INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
    cursor = conn.cursor()
    cursor.executemany(query, values)
    conn.commit()
    return cursor.rowcount


def load_dataframe(conn: sqlite3.Connection, table: str, df: pd.DataFrame, columns: list[str]) -> int:
    """Load a pandas DataFrame into a database table."""
    # Convert any datetime/timestamp columns to strings
    df_copy = df[columns].copy()
    for col in columns:
        if pd.api.types.is_datetime64_any_dtype(df_copy[col]):
            df_copy[col] = df_copy[col].astype(str)
    
    records = [tuple(row[col] for col in columns) for _, row in df_copy.iterrows()]
    logger.info("Loading %s rows into table %s", len(records), table)
    return _insert_records(conn, table, columns, records)


def load_cleaned_data(conn: sqlite3.Connection, data: Dict[str, pd.DataFrame]) -> Dict[str, int]:
    """Insert cleaned patent data into the SQL database."""
    counts = {}
    counts["patents"] = load_dataframe(conn, "patents", data["patents"], ["patent_id", "title", "abstract", "filing_date", "year"])
    counts["inventors"] = load_dataframe(conn, "inventors", data["inventors"], ["inventor_id", "name", "country"])
    counts["companies"] = load_dataframe(conn, "companies", data["companies"], ["company_id", "name"])
    counts["relationships"] = load_dataframe(conn, "relationships", data["relationships"], ["patent_id", "inventor_id", "company_id"])
    return counts


def count_table_rows(conn: sqlite3.Connection, table: str) -> int:
    """Return the number of rows in a database table."""
    cursor = conn.execute(f"SELECT COUNT(*) AS count FROM {table}")
    return int(cursor.fetchone()[0])


def verify_database(conn: sqlite3.Connection) -> Dict[str, int]:
    """Verify that the expected tables contain rows after load."""
    return {
        "patents": count_table_rows(conn, "patents"),
        "inventors": count_table_rows(conn, "inventors"),
        "companies": count_table_rows(conn, "companies"),
        "relationships": count_table_rows(conn, "relationships"),
    }


def initialize_database(db_path: str = "patent_analysis.db") -> sqlite3.Connection:
    """Initialize the SQLite database and create schema."""
    conn = get_connection(db_path)
    create_schema(conn)
    return conn


if __name__ == "__main__":
    import argparse

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Create patent database schema and optionally load data.")
    parser.add_argument("db_path", nargs="?", default="patent_analysis.db", help="SQLite database path.")
    args = parser.parse_args()

    with get_connection(args.db_path) as conn:
        create_schema(conn)
        logger.info("Database ready at %s", args.db_path)
