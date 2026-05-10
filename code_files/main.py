"""Entry point for the patent data pipeline."""

import logging
import sys
from pathlib import Path

from data_cleaning import clean_all
from data_loader import load_raw_data
from database import initialize_database, load_cleaned_data, verify_database
from queries import run_analysis_queries
from reports import generate_reports, print_console_report
from logging_config import setup_logging, PipelineException

setup_logging()
logger = logging.getLogger(__name__)


def main(data_dir: str = ".", db_path: str = "patent_analysis.db") -> None:
    """Load, clean, and initialize the patent pipeline database."""
    try:
        logger.info("Starting patent data pipeline")
        logger.info("Loading raw data from %s", Path(data_dir).resolve())
        raw_data = load_raw_data(data_dir)

        logger.info("Cleaning raw data...")
        cleaned_data = clean_all(raw_data)

        logger.info("Initializing database schema at %s", db_path)
        with initialize_database(db_path) as conn:
            insert_counts = load_cleaned_data(conn, cleaned_data)
            verified_counts = verify_database(conn)
            analysis_results = run_analysis_queries(conn)

        print("\nClean data summary:")
        for name, df in cleaned_data.items():
            print(f"- {name}: {len(df):,} rows, {len(df.columns)} columns")

        print("\nDatabase insert summary:")
        for table, count in insert_counts.items():
            print(f"- {table}: {count} rows inserted")

        print("\nDatabase verification summary:")
        for table, count in verified_counts.items():
            print(f"- {table}: {count} rows present")

        print_console_report(analysis_results)

        reports_output = generate_reports(analysis_results, insert_counts, verified_counts, output_dir="reports")
        print("\nReports exported:")
        for name, path in reports_output.items():
            print(f"- {name}: {path}")

        logger.info("Pipeline completed successfully")
    except PipelineException as e:
        logger.error("Pipeline error: %s", str(e))
        print(f"\nERROR: {str(e)}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error in pipeline")
        print(f"\nUNEXPECTED ERROR: {str(e)}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run the patent data pipeline.")
    parser.add_argument("data_dir", nargs="?", default=".", help="Directory containing raw TSV files.")
    parser.add_argument("--db", default="patent_analysis.db", help="SQLite database path.")
    args = parser.parse_args()
    main(data_dir=args.data_dir, db_path=args.db)
