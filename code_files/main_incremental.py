"""Incremental pipeline - processes data in small chunks to prevent freezing."""

import logging
import sys
from pathlib import Path

import pandas as pd

from data_cleaning import (
    clean_patents, clean_inventors, clean_companies,
    clean_relationships, enforce_referential_integrity
)
from database import initialize_database, load_dataframe, verify_database
from queries import run_analysis_queries
from reports import generate_reports, print_console_report
from logging_config import setup_logging, PipelineException

setup_logging()
logger = logging.getLogger(__name__)

CHUNK_SIZE = 50000  # Process 50k rows at a time


def load_in_chunks(file_path: Path, chunksize: int = CHUNK_SIZE):
    """Load TSV file in chunks to avoid memory issues."""
    logger.info(f"Loading {file_path.name} in chunks of {chunksize:,} rows...")
    
    chunks = []
    total_rows = 0
    
    for i, chunk in enumerate(pd.read_csv(file_path, sep="\t", chunksize=chunksize, dtype=str, low_memory=False)):
        total_rows += len(chunk)
        chunks.append(chunk)
        logger.info(f"  Loaded chunk {i+1}: {len(chunk):,} rows (total: {total_rows:,})")
        
        # Limit to prevent freezing - process max 200k rows
        if total_rows >= 200000:
            logger.info(f"  Reached limit of 200k rows, stopping...")
            break
    
    logger.info(f"Combining {len(chunks)} chunks...")
    return pd.concat(chunks, ignore_index=True)


def load_sample_data(base_path: str):
    """Load data incrementally in chunks."""
    base_dir = Path(base_path).resolve()
    logger.info(f"Starting incremental data load from: {base_dir}")
    
    # Step 1: Load patents
    logger.info("\n[1/5] Loading patents...")
    patents_file = base_dir / "g_patent.tsv"
    patents = load_in_chunks(patents_file, chunksize=50000)
    logger.info(f"✓ Loaded {len(patents):,} patents")
    
    # Step 2: Load abstracts
    logger.info("\n[2/5] Loading abstracts...")
    abstracts_file = base_dir / "g_patent_abstract.tsv"
    abstracts = load_in_chunks(abstracts_file, chunksize=50000)
    logger.info(f"✓ Loaded {len(abstracts):,} abstracts")
    
    logger.info("Merging patents with abstracts...")
    patents = patents.merge(abstracts, on="patent_id", how="left")
    logger.info(f"✓ Merged data: {len(patents):,} rows")
    
    # Step 3: Load inventors
    logger.info("\n[3/5] Loading inventors...")
    inventors_file = base_dir / "g_inventor_disambiguated.tsv"
    inventor_relations = load_in_chunks(inventors_file, chunksize=50000)
    logger.info(f"✓ Loaded {len(inventor_relations):,} inventor records")
    
    logger.info("Extracting unique inventors...")
    inventors = inventor_relations[["inventor_id", "disambig_inventor_name_first", "disambig_inventor_name_last", "location_id"]].drop_duplicates(subset=["inventor_id"])
    logger.info(f"✓ Found {len(inventors):,} unique inventors")
    
    # Step 4: Load assignees
    logger.info("\n[4/5] Loading assignees...")
    assignees_file = base_dir / "g_assignee_disambiguated.tsv"
    assignee_relations = load_in_chunks(assignees_file, chunksize=50000)
    logger.info(f"✓ Loaded {len(assignee_relations):,} assignee records")
    
    logger.info("Extracting unique companies...")
    companies = assignee_relations[["assignee_id", "disambig_assignee_organization", "disambig_assignee_individual_name_first", "disambig_assignee_individual_name_last"]].drop_duplicates(subset=["assignee_id"])
    logger.info(f"✓ Found {len(companies):,} unique companies")
    
    # Step 5: Extract relationships
    logger.info("\n[5/5] Extracting relationships...")
    patent_inventor = inventor_relations[["patent_id", "inventor_id"]].copy()
    patent_assignee = assignee_relations[["patent_id", "assignee_id"]].copy()
    logger.info(f"✓ Extracted {len(patent_inventor):,} patent-inventor links")
    logger.info(f"✓ Extracted {len(patent_assignee):,} patent-assignee links")
    
    return {
        "patents": patents,
        "inventors": inventors,
        "companies": companies,
        "patent_inventor": patent_inventor,
        "patent_assignee": patent_assignee,
    }


def insert_in_batches(conn, table: str, df: pd.DataFrame, columns: list, batch_size: int = 10000):
    """Insert data in small batches to prevent freezing."""
    total_rows = len(df)
    total_inserted = 0
    
    logger.info(f"Inserting {total_rows:,} rows into {table} in batches of {batch_size:,}...")
    
    for i in range(0, total_rows, batch_size):
        batch = df.iloc[i:i+batch_size]
        inserted = load_dataframe(conn, table, batch, columns)
        total_inserted += inserted
        
        progress = min(i + batch_size, total_rows)
        logger.info(f"  Progress: {progress:,}/{total_rows:,} rows ({progress*100//total_rows}%)")
    
    logger.info(f"✓ Inserted {total_inserted:,} rows into {table}")
    return total_inserted


def main(data_dir: str = ".", db_path: str = "patent_analysis.db"):
    """Incremental pipeline that processes data in chunks."""
    try:
        logger.info("="*70)
        logger.info("INCREMENTAL PATENT PIPELINE - Chunk-based processing")
        logger.info("="*70)
        
        # Step 1: Load data in chunks
        logger.info("\n📥 STEP 1: Loading data in chunks...")
        raw_data = load_sample_data(data_dir)
        
        # Step 2: Clean data
        logger.info("\n🧹 STEP 2: Cleaning data...")
        logger.info("Cleaning patents...")
        patents = clean_patents(raw_data["patents"])
        
        logger.info("Cleaning inventors...")
        inventors = clean_inventors(raw_data["inventors"])
        
        logger.info("Cleaning companies...")
        companies = clean_companies(raw_data["companies"])
        
        logger.info("Cleaning relationships...")
        patent_inventor = clean_relationships(raw_data["patent_inventor"], "patent_id", "inventor_id")
        patent_assignee = clean_relationships(raw_data["patent_assignee"], "patent_id", "company_id")
        
        logger.info("Enforcing referential integrity...")
        patent_inventor, patent_assignee, relationships = enforce_referential_integrity(
            patents, inventors, companies, patent_inventor, patent_assignee
        )
        
        cleaned_data = {
            "patents": patents,
            "inventors": inventors,
            "companies": companies,
            "patent_inventor": patent_inventor,
            "patent_assignee": patent_assignee,
            "relationships": relationships,
        }
        
        logger.info("✓ Data cleaning complete")
        
        # Step 3: Initialize database
        logger.info(f"\n💾 STEP 3: Initializing database at {db_path}...")
        conn = initialize_database(db_path)
        
        # Step 4: Insert data in batches
        logger.info("\n📤 STEP 4: Inserting data in batches...")
        insert_counts = {}
        
        insert_counts["patents"] = insert_in_batches(
            conn, "patents", cleaned_data["patents"],
            ["patent_id", "title", "abstract", "filing_date", "year"],
            batch_size=10000
        )
        
        insert_counts["inventors"] = insert_in_batches(
            conn, "inventors", cleaned_data["inventors"],
            ["inventor_id", "name", "country"],
            batch_size=10000
        )
        
        insert_counts["companies"] = insert_in_batches(
            conn, "companies", cleaned_data["companies"],
            ["company_id", "name"],
            batch_size=10000
        )
        
        insert_counts["relationships"] = insert_in_batches(
            conn, "relationships", cleaned_data["relationships"],
            ["patent_id", "inventor_id", "company_id"],
            batch_size=5000
        )
        
        logger.info("✓ Data insertion complete")
        
        # Step 5: Verify
        logger.info("\n✅ STEP 5: Verifying database...")
        verified_counts = verify_database(conn)
        
        # Step 6: Run analysis
        logger.info("\n📊 STEP 6: Running analysis queries...")
        analysis_results = run_analysis_queries(conn)
        
        # Step 7: Generate reports
        logger.info("\n📄 STEP 7: Generating reports...")
        reports_output = generate_reports(analysis_results, insert_counts, verified_counts, output_dir="reports")
        
        conn.close()
        
        # Summary
        print("\n" + "="*70)
        print("✓ PIPELINE COMPLETED SUCCESSFULLY")
        print("="*70)
        
        print("\n📊 Data Summary:")
        for name, df in cleaned_data.items():
            print(f"  • {name}: {len(df):,} rows")
        
        print("\n💾 Database Summary:")
        for table, count in verified_counts.items():
            print(f"  • {table}: {count:,} rows")
        
        print("\n📄 Reports Generated:")
        for name, path in reports_output.items():
            print(f"  • {name}: {path}")
        
        print("\n" + "="*70)
        logger.info("Pipeline completed successfully")
        
    except PipelineException as e:
        logger.error(f"Pipeline error: {e}")
        print(f"\n❌ ERROR: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        logger.exception("Unexpected error in pipeline")
        print(f"\n❌ UNEXPECTED ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run incremental patent pipeline.")
    parser.add_argument("data_dir", nargs="?", default=".", help="Directory containing raw TSV files.")
    parser.add_argument("--db", default="patent_analysis.db", help="SQLite database path.")
    parser.add_argument("--chunk-size", type=int, default=50000, help="Rows per chunk.")
    args = parser.parse_args()
    
    CHUNK_SIZE = args.chunk_size
    main(data_dir=args.data_dir, db_path=args.db)
