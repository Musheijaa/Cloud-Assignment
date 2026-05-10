"""Lightweight pipeline for large datasets - samples data to prevent freezing."""

import logging
import sys
from pathlib import Path

from data_cleaning import clean_all
from database import initialize_database, load_cleaned_data, verify_database
from queries import run_analysis_queries
from reports import generate_reports, print_console_report
from logging_config import setup_logging, PipelineException
import pandas as pd

setup_logging()
logger = logging.getLogger(__name__)

SAMPLE_SIZE = 100000  # Process only 100k rows per file


def load_sample_data(base_path: str) -> dict:
    """Load sampled data to avoid memory issues."""
    base_dir = Path(base_path).resolve()
    logger.info(f"Loading SAMPLE data from: {base_dir}")
    
    # Load patents (sample)
    logger.info("Loading patents (first 100k rows)...")
    patents = pd.read_csv(base_dir / "g_patent.tsv", sep="\t", nrows=SAMPLE_SIZE, dtype=str)
    
    # Load abstracts (sample)
    logger.info("Loading abstracts (first 100k rows)...")
    abstracts = pd.read_csv(base_dir / "g_patent_abstract.tsv", sep="\t", nrows=SAMPLE_SIZE, dtype=str)
    patents = patents.merge(abstracts, on="patent_id", how="left")
    
    # Load inventors (sample)
    logger.info("Loading inventors (first 100k rows)...")
    inventor_relations = pd.read_csv(base_dir / "g_inventor_disambiguated.tsv", sep="\t", nrows=SAMPLE_SIZE, dtype=str)
    inventors = inventor_relations[["inventor_id", "disambig_inventor_name_first", "disambig_inventor_name_last", "location_id"]].drop_duplicates(subset=["inventor_id"])
    
    # Load assignees (sample)
    logger.info("Loading assignees (first 100k rows)...")
    assignee_relations = pd.read_csv(base_dir / "g_assignee_disambiguated.tsv", sep="\t", nrows=SAMPLE_SIZE, dtype=str)
    companies = assignee_relations[["assignee_id", "disambig_assignee_organization", "disambig_assignee_individual_name_first", "disambig_assignee_individual_name_last"]].drop_duplicates(subset=["assignee_id"])
    
    patent_inventor = inventor_relations[["patent_id", "inventor_id"]].copy()
    patent_assignee = assignee_relations[["patent_id", "assignee_id"]].copy()
    
    logger.info("Sample data loaded successfully")
    
    return {
        "patents": patents,
        "inventors": inventors,
        "companies": companies,
        "patent_inventor": patent_inventor,
        "patent_assignee": patent_assignee,
    }


def main(data_dir: str = ".", db_path: str = "patent_analysis.db") -> None:
    """Load, clean, and initialize the patent pipeline database with sampled data."""
    try:
        logger.info("Starting LIGHTWEIGHT patent data pipeline")
        logger.info(f"Processing first {SAMPLE_SIZE:,} rows per file")
        
        raw_data = load_sample_data(data_dir)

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
    parser = argparse.ArgumentParser(description="Run the lightweight patent data pipeline.")
    parser.add_argument("data_dir", nargs="?", default=".", help="Directory containing raw TSV files.")
    parser.add_argument("--db", default="patent_analysis.db", help="SQLite database path.")
    parser.add_argument("--sample", type=int, default=100000, help="Number of rows to sample per file.")
    args = parser.parse_args()
    
    SAMPLE_SIZE = args.sample
    main(data_dir=args.data_dir, db_path=args.db)
