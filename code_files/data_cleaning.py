"""Data cleaning utilities for the patent data pipeline."""

import logging
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd

from logging_config import DataCleaningError

logger = logging.getLogger(__name__)


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize DataFrame column names to lowercase snake_case."""
    normalized = {
        col: col.strip().lower().replace(" ", "_").replace("-", "_")
        for col in df.columns
    }
    return df.rename(columns=normalized)


def _cast_date(series: pd.Series, date_format: str = None) -> pd.Series:
    """Convert a pandas Series to datetime, coercing invalid values to NaT."""
    return pd.to_datetime(series, format=date_format, errors="coerce")


def clean_patents(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the patents table.

    Handles both standard format and Google Patents format.
    - Normalize column names
    - Remove duplicates and invalid rows
    - Convert filing_date to datetime
    - Extract year from filing_date if missing
    - Enforce required columns
    """
    try:
        df = normalize_columns(df)
        logger.info("Cleaning %d patents", len(df))

        # Map Google Patents columns to standard names
        if "patent_date" in df.columns:
            df = df.rename(columns={"patent_date": "filing_date", "patent_title": "title"})
        
        # Ensure required columns exist
        if "patent_id" in df.columns:
            df = df.rename(columns={"patent_id": "patent_id"})
        if "title" not in df.columns and "patent_title" in df.columns:
            df["title"] = df["patent_title"]
        
        df["title"] = df.get("title", "").fillna("").astype(str).str.strip()
        df["abstract"] = df.get("abstract", df.get("patent_abstract", "")).fillna("").astype(str)
        df["filing_date"] = _cast_date(df.get("filing_date", df.get("patent_date", pd.Series())))
        
        # Handle year extraction
        if "year" not in df.columns:
            df["year"] = pd.NA
        
        df["year"] = pd.to_numeric(df["year"], errors="coerce")
        
        # Extract year from filing_date when missing
        missing_year = df["year"].isna() & df["filing_date"].notna()
        df.loc[missing_year, "year"] = df.loc[missing_year, "filing_date"].dt.year

        df["year"] = df["year"].fillna(-1).astype(int)
        df = df[df["year"] > 0]

        # Keep only required columns
        df = df.drop_duplicates(subset=["patent_id"])
        df = df.dropna(subset=["patent_id"])

        logger.info("Cleaned %d patents", len(df))
        return df[["patent_id", "title", "abstract", "filing_date", "year"]].reset_index(drop=True)
    except Exception as e:
        logger.error("Error cleaning patents: %s", str(e))
        raise DataCleaningError(f"Failed to clean patents: {str(e)}") from e


def clean_inventors(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the inventors table.
    
    For Google Patents format: extracts unique inventors from inventor relationships.
    """
    df = normalize_columns(df)
    
    # Handle Google Patents format
    if "disambig_inventor_name_first" in df.columns:
        logger.info("Processing Google Patents inventor format with %d records", len(df))
        # Create inventor name from first/last
        df["name"] = (
            df.get("disambig_inventor_name_first", "").fillna("").astype(str).str.strip() + " " +
            df.get("disambig_inventor_name_last", "").fillna("").astype(str).str.strip()
        ).str.strip()
        df["country"] = df.get("location_id", "Unknown").fillna("Unknown").astype(str)
        
        # Extract unique inventors
        df = df[["inventor_id", "name", "country"]].drop_duplicates(subset=["inventor_id"])
    else:
        # Standard format
        df = df.rename(columns={"inventorid": "inventor_id"}) if "inventorid" in df.columns else df
        
        required_cols = ["inventor_id", "name"]
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Missing required inventor column: {col}")
        
        df = df.drop_duplicates(subset=["inventor_id"])
        df["country"] = df.get("country", pd.Series(dtype="string")).fillna("Unknown").astype(str)
        df["name"] = df["name"].astype(str).str.strip()
        df = df[["inventor_id", "name", "country"]]
    
    df = df.dropna(subset=["inventor_id", "name"])
    logger.info("Cleaned %d unique inventors", len(df))
    return df.reset_index(drop=True)


def clean_companies(df: pd.DataFrame) -> pd.DataFrame:
    """Clean the companies/assignees table.
    
    For Google Patents format: extracts unique assignees from relationships.
    """
    df = normalize_columns(df)
    
    # Handle Google Patents format
    if "disambig_assignee_organization" in df.columns:
        logger.info("Processing Google Patents assignee format with %d records", len(df))
        # Use organization name, fall back to individual name
        df["name"] = df.get("disambig_assignee_organization", "").fillna("")
        mask = (df["name"] == "") | (df["name"].isna())
        individual_names = (
            df.get("disambig_assignee_individual_name_first", "").fillna("").astype(str).str.strip() + " " +
            df.get("disambig_assignee_individual_name_last", "").fillna("").astype(str).str.strip()
        ).str.strip()
        df.loc[mask, "name"] = individual_names[mask]
        
        # Extract unique assignees
        df = df[["assignee_id", "name"]].drop_duplicates(subset=["assignee_id"])
        df = df.rename(columns={"assignee_id": "company_id"})
    else:
        # Standard format
        if "companyid" in df.columns:
            df = df.rename(columns={"companyid": "company_id"})
        if "assignee_id" in df.columns:
            df = df.rename(columns={"assignee_id": "company_id"})

        required_cols = ["company_id", "name"]
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Missing required company column: {col}")

        df = df.drop_duplicates(subset=["company_id"])
        df["name"] = df["name"].astype(str).str.strip()
        df = df[["company_id", "name"]]
    
    df = df.dropna(subset=["company_id", "name"])
    df["name"] = df["name"].astype(str).str.strip()
    df = df[df["name"] != ""]
    logger.info("Cleaned %d unique companies", len(df))
    
    return df.reset_index(drop=True)


def clean_relationships(df: pd.DataFrame, left_key: str, right_key: str) -> pd.DataFrame:
    """Clean relationship tables linking patents to inventors or companies.
    
    For Google Patents format: handles patent_id + inventor_id or patent_id + assignee_id.
    """
    df = normalize_columns(df)
    
    # Map Google Patents column names
    if "patent_id" in df.columns and "inventor_id" in df.columns:
        # Inventor relationships
        df = df[["patent_id", "inventor_id"]].drop_duplicates()
        df = df.dropna(subset=["patent_id", "inventor_id"])
        return df.reset_index(drop=True)
    elif "patent_id" in df.columns and "assignee_id" in df.columns:
        # Assignee relationships - rename to company_id
        df = df.rename(columns={"assignee_id": "company_id"})
        df = df[["patent_id", "company_id"]].drop_duplicates()
        df = df.dropna(subset=["patent_id", "company_id"])
        return df.reset_index(drop=True)
    else:
        # Standard format
        df = df.rename(columns={left_key.lower(): left_key, right_key.lower(): right_key})

        if left_key not in df.columns or right_key not in df.columns:
            raise ValueError(f"Missing relationship columns: {left_key}, {right_key}")

        df = df.drop_duplicates(subset=[left_key, right_key])
        df = df.dropna(subset=[left_key, right_key])
        df[left_key] = df[left_key].astype(str).str.strip()
        df[right_key] = df[right_key].astype(str).str.strip()

        return df[[left_key, right_key]].reset_index(drop=True)


def enforce_referential_integrity(
    patents: pd.DataFrame,
    inventors: pd.DataFrame,
    companies: pd.DataFrame,
    patent_inventor: pd.DataFrame,
    patent_assignee: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Keep only valid relationship rows that reference existing master records."""
    patent_ids = set(patents["patent_id"])
    inventor_ids = set(inventors["inventor_id"])
    company_ids = set(companies["company_id"])

    patent_inventor = patent_inventor[patent_inventor["patent_id"].isin(patent_ids)]
    patent_inventor = patent_inventor[patent_inventor["inventor_id"].isin(inventor_ids)]

    patent_assignee = patent_assignee[patent_assignee["patent_id"].isin(patent_ids)]
    patent_assignee = patent_assignee[patent_assignee["company_id"].isin(company_ids)]

    merged = patent_inventor.merge(patent_assignee, on="patent_id", how="outer")
    merged = merged.drop_duplicates(subset=["patent_id", "inventor_id", "company_id"])

    return patent_inventor, patent_assignee, merged


def clean_all(data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Clean all input tables and enforce referential integrity."""
    patents = clean_patents(data["patents"])
    inventors = clean_inventors(data["inventors"])
    companies = clean_companies(data["companies"])
    patent_inventor = clean_relationships(data["patent_inventor"], "patent_id", "inventor_id")
    patent_assignee = clean_relationships(data["patent_assignee"], "patent_id", "company_id")

    patent_inventor, patent_assignee, relationships = enforce_referential_integrity(
        patents, inventors, companies, patent_inventor, patent_assignee
    )

    return {
        "patents": patents,
        "inventors": inventors,
        "companies": companies,
        "patent_inventor": patent_inventor,
        "patent_assignee": patent_assignee,
        "relationships": relationships,
    }


if __name__ == "__main__":
    import argparse
    from data_loader import load_raw_data

    parser = argparse.ArgumentParser(description="Clean patent dataset files.")
    parser.add_argument("base_path", nargs="?", default=".", help="Directory containing input files.")
    args = parser.parse_args()

    raw = load_raw_data(args.base_path)
    cleaned = clean_all(raw)
    for name, df in cleaned.items():
        print(f"{name}: {len(df)} rows")
