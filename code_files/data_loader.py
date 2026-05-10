"""Data loading utilities for the patent data pipeline."""

import logging
from pathlib import Path
from typing import Dict

import pandas as pd

from logging_config import DataLoadError

logger = logging.getLogger(__name__)


def _read_table(path: Path) -> pd.DataFrame:
    """Read a TSV or CSV file into a DataFrame."""
    try:
        if not path.exists():
            raise FileNotFoundError(f"Data file not found: {path}")

        if path.suffix.lower() == ".csv":
            logger.info("Loading CSV file: %s", path)
            return pd.read_csv(path)
        if path.suffix.lower() == ".tsv":
            logger.info("Loading TSV file: %s", path)
            return pd.read_csv(path, sep="\t")

        raise ValueError("Unsupported file type. Use .csv or .tsv files.")
    except (FileNotFoundError, ValueError, pd.errors.ParserError) as e:
        logger.error("Failed to read file %s: %s", path, str(e))
        raise DataLoadError(f"Could not read {path}: {str(e)}") from e



def _find_data_file(base_dir: Path, candidates: list[str]) -> Path:
    """Resolve a candidate file path from a directory.

    Supports multiple expected filenames so the pipeline can adapt to common dataset names.
    """
    base_dir = base_dir.resolve()  # Convert to absolute path
    logger.info("Looking for files in: %s", base_dir)
    
    for candidate in candidates:
        candidate_path = base_dir / candidate
        logger.debug("Checking for: %s (exists: %s)", candidate_path, candidate_path.exists())
        if candidate_path.exists():
            logger.info("Found: %s", candidate_path)
            return candidate_path

    available = [str(path.name) for path in base_dir.glob("*.tsv")] + [str(path.name) for path in base_dir.glob("*.csv")]
    raise FileNotFoundError(
        f"None of the expected files were found in {base_dir}.\n"
        f"Expected one of: {candidates}\n"
        f"Available files: {available}"
    )


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize DataFrame column names to lowercase snake_case."""
    normalized = {
        col: col.strip().lower().replace(" ", "_").replace("-", "_")
        for col in df.columns
    }
    return df.rename(columns=normalized)


def load_patents(path: str) -> pd.DataFrame:
    """Load patent records from a TSV/CSV file."""
    df = _read_table(Path(path))
    return normalize_columns(df)


def load_inventors(path: str) -> pd.DataFrame:
    """Load inventor records from a TSV/CSV file.
    
    For Google Patents format: extracts unique inventors from patent-inventor relationships.
    """
    df = _read_table(Path(path))
    return normalize_columns(df)


def load_companies(path: str) -> pd.DataFrame:
    """Load assignee/company records from a TSV/CSV file.
    
    For Google Patents format: extracts unique assignees from patent-assignee relationships.
    """
    df = _read_table(Path(path))
    return normalize_columns(df)


def load_patent_inventor_associations(path: str) -> pd.DataFrame:
    """Load patent-to-inventor relationship records from a TSV/CSV file.
    
    For Google Patents: reads directly from g_inventor_disambiguated.tsv.
    """
    df = _read_table(Path(path))
    return normalize_columns(df)


def load_patent_assignee_associations(path: str) -> pd.DataFrame:
    """Load patent-to-assignee relationship records from a TSV/CSV file.
    
    For Google Patents: reads directly from g_assignee_disambiguated.tsv.
    """
    df = _read_table(Path(path))
    return normalize_columns(df)


def load_raw_data(base_path: str) -> Dict[str, pd.DataFrame]:
    """Load all required patent dataset files from a base directory."""
    base_dir = Path(base_path).resolve()  # Convert to absolute path
    logger.info("Loading from: %s", base_dir)

    # Load patent metadata
    patents = load_patents(_find_data_file(base_dir, ["g_patent.tsv", "patent.tsv", "patent.csv"]))
    logger.info("Loaded patent metadata")

    # Load patent abstracts if available and merge
    abstract_path = None
    try:
        abstract_path = _find_data_file(base_dir, ["g_patent_abstract.tsv", "patent_abstract.tsv", "patent_abstract.csv"])
    except FileNotFoundError:
        logger.info("Patent abstract file not found; continuing without abstracts")

    if abstract_path is not None:
        abstracts = load_patents(abstract_path)
        patents = patents.merge(abstracts, on="patent_id", how="left")
        logger.info("Merged patent abstracts into patent metadata")

    # Load inventor relationships and inventors
    inventor_relations = load_patent_inventor_associations(_find_data_file(base_dir, ["g_inventor_disambiguated.tsv", "inventor.tsv", "inventor.csv"]))
    inventors = inventor_relations[["inventor_id", "disambig_inventor_name_first", "disambig_inventor_name_last", "location_id"]].copy()
    inventors = inventors.drop_duplicates(subset=["inventor_id"])

    # Load assignee relationships and companies
    assignee_relations = load_patent_assignee_associations(_find_data_file(base_dir, ["g_assignee_disambiguated.tsv", "assignee.tsv", "assignee.csv"]))
    companies = assignee_relations[["assignee_id", "disambig_assignee_organization", "disambig_assignee_individual_name_first", "disambig_assignee_individual_name_last"]].copy()
    companies = companies.drop_duplicates(subset=["assignee_id"])

    # Extract patent relationships
    patent_inventor = inventor_relations[["patent_id", "inventor_id"]].copy()
    patent_assignee = assignee_relations[["patent_id", "assignee_id"]].copy()

    return {
        "patents": patents,
        "inventors": inventors,
        "companies": companies,
        "patent_inventor": patent_inventor,
        "patent_assignee": patent_assignee,
    }



if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Load raw patent files into pandas DataFrames.")
    parser.add_argument("base_path", nargs="?", default=".", help="Directory containing patent.tsv and related files.")
    args = parser.parse_args()

    data = load_raw_data(args.base_path)
    for name, df in data.items():
        print(f"Loaded {name}: {len(df)} records, columns={list(df.columns)}")
