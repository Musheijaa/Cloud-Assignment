"""Report generation utilities for patent analysis."""

import json
import logging
from pathlib import Path
from typing import Dict

import pandas as pd

logger = logging.getLogger(__name__)

EXPORT_FILES = {
    "top_inventors": "top_inventors.csv",
    "top_companies": "top_companies.csv",
    "top_countries": "country_trends.csv",
    "patents_per_year": "patents_per_year.csv",
}


def _ensure_dir(output_dir: str) -> Path:
    path = Path(output_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_csv(df: pd.DataFrame, path: Path) -> None:
    """Save a DataFrame to CSV with safe index handling."""
    df.to_csv(path, index=False)
    logger.info("Exported CSV: %s", path)


def save_json(obj: dict, path: Path) -> None:
    """Save a dictionary to a JSON file."""
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, indent=2)
    logger.info("Exported JSON: %s", path)


def generate_reports(
    analysis_results: Dict[str, pd.DataFrame],
    insert_counts: Dict[str, int],
    verified_counts: Dict[str, int],
    output_dir: str = "reports",
) -> Dict[str, Path]:
    """Export analysis results and summary into CSV and JSON files."""
    output_path = _ensure_dir(output_dir)
    exported_paths: Dict[str, Path] = {}

    for query_name, filename in EXPORT_FILES.items():
        if query_name not in analysis_results:
            continue
        df = analysis_results[query_name]
        if df.empty:
            logger.warning("Skipping empty result set: %s", query_name)
            continue
        file_path = output_path / filename
        save_csv(df, file_path)
        exported_paths[query_name] = file_path

    summary = {
        "generated_at": pd.Timestamp.now().isoformat(),
        "insert_counts": insert_counts,
        "verified_counts": verified_counts,
        "exports": {name: str(path) for name, path in exported_paths.items()},
        "summary_tables": {},
    }

    # Include a small set of top rows for selected reports
    for query_name in ["top_inventors", "top_companies", "top_countries", "patents_per_year"]:
        if query_name in analysis_results:
            summary["summary_tables"][query_name] = analysis_results[query_name].head(10).to_dict(orient="records")

    summary_path = output_path / "summary_report.json"
    save_json(summary, summary_path)
    exported_paths["summary_report"] = summary_path

    return exported_paths


def print_console_report(analysis_results: Dict[str, pd.DataFrame]) -> None:
    """Print a formatted console report for analysis results."""
    for query_name, df in analysis_results.items():
        print(f"\n=== {query_name.replace('_', ' ').title()} ===")
        if df.empty:
            print("No records returned.")
            continue
        print(df.to_string(index=False, max_rows=10))
