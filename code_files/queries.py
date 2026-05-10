"""SQL query definitions for patent analysis."""

import logging
from typing import Dict

import pandas as pd
import sqlite3

from logging_config import QueryError

logger = logging.getLogger(__name__)



def _run_query(conn: sqlite3.Connection, query: str, params: tuple = None) -> pd.DataFrame:
    """Execute a SQL query and return the results as a DataFrame."""
    try:
        logger.debug("Executing query: %s", query[:100] + "..." if len(query) > 100 else query)
        return pd.read_sql_query(query, conn, params=params or ())
    except Exception as e:
        logger.error("Query execution failed: %s", str(e))
        raise QueryError(f"Query execution failed: {str(e)}") from e


def top_inventors(conn: sqlite3.Connection, limit: int = 10) -> pd.DataFrame:
    """Find the top inventors by patent count."""
    query = """
    SELECT
        i.inventor_id,
        i.name,
        i.country,
        COUNT(DISTINCT r.patent_id) AS patent_count
    FROM relationships r
    JOIN inventors i USING(inventor_id)
    GROUP BY i.inventor_id, i.name, i.country
    ORDER BY patent_count DESC, i.name
    LIMIT ?
    """
    return _run_query(conn, query, (limit,))


def top_companies(conn: sqlite3.Connection, limit: int = 10) -> pd.DataFrame:
    """Find the top companies by patent count."""
    query = """
    SELECT
        c.company_id,
        c.name,
        COUNT(DISTINCT r.patent_id) AS patent_count
    FROM relationships r
    JOIN companies c USING(company_id)
    GROUP BY c.company_id, c.name
    ORDER BY patent_count DESC, c.name
    LIMIT ?
    """
    return _run_query(conn, query, (limit,))


def top_countries(conn: sqlite3.Connection, limit: int = 20) -> pd.DataFrame:
    """Find top inventor countries by patent count."""
    query = """
    SELECT
        i.country,
        COUNT(DISTINCT r.patent_id) AS patent_count
    FROM relationships r
    JOIN inventors i USING(inventor_id)
    GROUP BY i.country
    ORDER BY patent_count DESC, i.country
    LIMIT ?
    """
    return _run_query(conn, query, (limit,))


def patents_per_year(conn: sqlite3.Connection) -> pd.DataFrame:
    """Compute patent count trend by year."""
    query = """
    SELECT
        year,
        COUNT(*) AS patent_count
    FROM patents
    GROUP BY year
    ORDER BY year
    """
    return _run_query(conn, query)


def all_patent_relationships(conn: sqlite3.Connection, limit: int = 100) -> pd.DataFrame:
    """Join patents, inventors, and companies into a single relationship result."""
    query = """
    SELECT
        p.patent_id,
        p.title,
        p.filing_date,
        p.year,
        i.inventor_id,
        i.name AS inventor_name,
        i.country AS inventor_country,
        c.company_id,
        c.name AS company_name
    FROM relationships r
    JOIN patents p USING(patent_id)
    JOIN inventors i USING(inventor_id)
    JOIN companies c USING(company_id)
    ORDER BY p.year, p.patent_id, i.inventor_id, c.company_id
    LIMIT ?
    """
    return _run_query(conn, query, (limit,))


def cte_inventor_activity(conn: sqlite3.Connection, limit: int = 50) -> pd.DataFrame:
    """Use a CTE to compute inventor activity and filter by patent volume."""
    query = """
    WITH inventor_patent_counts AS (
        SELECT
            r.inventor_id,
            i.name,
            i.country,
            COUNT(DISTINCT r.patent_id) AS patent_count
        FROM relationships r
        JOIN inventors i USING(inventor_id)
        GROUP BY r.inventor_id, i.name, i.country
    )
    SELECT
        inventor_id,
        name,
        country,
        patent_count
    FROM inventor_patent_counts
    WHERE patent_count > 1
    ORDER BY patent_count DESC, name
    LIMIT ?
    """
    return _run_query(conn, query, (limit,))


def ranking_top_inventors_by_country(conn: sqlite3.Connection, limit: int = 3) -> pd.DataFrame:
    """Return ranked inventors per country using window functions."""
    query = """
    WITH inventor_patent_counts AS (
        SELECT
            i.country,
            r.inventor_id,
            i.name,
            COUNT(DISTINCT r.patent_id) AS patent_count
        FROM relationships r
        JOIN inventors i USING(inventor_id)
        GROUP BY i.country, r.inventor_id, i.name
    ),
    ranked AS (
        SELECT
            country,
            inventor_id,
            name,
            patent_count,
            ROW_NUMBER() OVER (PARTITION BY country ORDER BY patent_count DESC, name) AS rank
        FROM inventor_patent_counts
    )
    SELECT country, inventor_id, name, patent_count, rank
    FROM ranked
    WHERE rank <= ?
    ORDER BY country, rank
    """
    return _run_query(conn, query, (limit,))


def run_analysis_queries(conn: sqlite3.Connection) -> Dict[str, pd.DataFrame]:
    """Run the standard patent analysis queries and return named results."""
    try:
        logger.info("Running analysis queries")
        results = {
            "top_inventors": top_inventors(conn),
            "top_companies": top_companies(conn),
            "top_countries": top_countries(conn),
            "patents_per_year": patents_per_year(conn),
            "all_relationships": all_patent_relationships(conn),
            "inventor_activity_cte": cte_inventor_activity(conn),
            "ranked_inventors_by_country": ranking_top_inventors_by_country(conn),
        }
        logger.info("Analysis queries completed successfully")
        return results
    except QueryError:
        raise
    except Exception as e:
        logger.error("Unexpected error during analysis: %s", str(e))
        raise QueryError(f"Analysis failed: {str(e)}") from e
