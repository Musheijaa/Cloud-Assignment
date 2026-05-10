-- ============================================================================
-- PATENT INTELLIGENCE PLATFORM - SQL ANALYSIS QUERIES
-- ============================================================================
-- Author: Abraham Musheija
-- Description: Complete set of analytical SQL queries for patent data analysis
-- Database: SQLite
-- ============================================================================

-- ============================================================================
-- QUERY 1: TOP INVENTORS BY PATENT COUNT
-- ============================================================================
-- Description: Identifies the most prolific inventors based on patent count
-- Techniques: JOIN, GROUP BY, Aggregation, ORDER BY
-- ============================================================================

SELECT
    i.inventor_id,
    i.name,
    i.country,
    COUNT(DISTINCT r.patent_id) AS patent_count
FROM relationships r
JOIN inventors i USING(inventor_id)
GROUP BY i.inventor_id, i.name, i.country
ORDER BY patent_count DESC, i.name
LIMIT 10;


-- ============================================================================
-- QUERY 2: TOP COMPANIES BY PATENT COUNT
-- ============================================================================
-- Description: Ranks companies by their patent portfolio size
-- Techniques: JOIN, GROUP BY, Aggregation, ORDER BY
-- ============================================================================

SELECT
    c.company_id,
    c.name,
    COUNT(DISTINCT r.patent_id) AS patent_count
FROM relationships r
JOIN companies c USING(company_id)
GROUP BY c.company_id, c.name
ORDER BY patent_count DESC, c.name
LIMIT 10;


-- ============================================================================
-- QUERY 3: TOP COUNTRIES BY PATENT COUNT
-- ============================================================================
-- Description: Analyzes global patent distribution by inventor country
-- Techniques: JOIN, GROUP BY, Aggregation, ORDER BY
-- ============================================================================

SELECT
    i.country,
    COUNT(DISTINCT r.patent_id) AS patent_count
FROM relationships r
JOIN inventors i USING(inventor_id)
GROUP BY i.country
ORDER BY patent_count DESC, i.country
LIMIT 20;


-- ============================================================================
-- QUERY 4: PATENT TRENDS OVER TIME
-- ============================================================================
-- Description: Temporal analysis of patent filing trends by year
-- Techniques: GROUP BY, Aggregation, Time Series Analysis
-- ============================================================================

SELECT
    year,
    COUNT(*) AS patent_count
FROM patents
GROUP BY year
ORDER BY year;


-- ============================================================================
-- QUERY 5: COMPREHENSIVE PATENT RELATIONSHIPS (JOIN QUERY)
-- ============================================================================
-- Description: Complete view of patents with associated inventors and companies
-- Techniques: Multi-table JOIN, Relationship mapping
-- ============================================================================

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
ORDER BY p.year DESC, p.patent_id, i.inventor_id, c.company_id
LIMIT 100;


-- ============================================================================
-- QUERY 6: INVENTOR ACTIVITY ANALYSIS (CTE QUERY)
-- ============================================================================
-- Description: Identifies active inventors with multiple patents using CTEs
-- Techniques: Common Table Expressions (WITH clause), Subqueries, Filtering
-- ============================================================================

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
LIMIT 50;


-- ============================================================================
-- QUERY 7: RANKED INVENTORS BY COUNTRY (WINDOW FUNCTION)
-- ============================================================================
-- Description: Ranks top inventors within each country using window functions
-- Techniques: Window Functions (ROW_NUMBER), PARTITION BY, CTEs
-- ============================================================================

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
SELECT 
    country, 
    inventor_id, 
    name, 
    patent_count, 
    rank
FROM ranked
WHERE rank <= 3
ORDER BY country, rank;


-- ============================================================================
-- ADDITIONAL ANALYTICAL QUERIES
-- ============================================================================

-- Average patents per inventor by country
SELECT
    i.country,
    COUNT(DISTINCT i.inventor_id) AS inventor_count,
    COUNT(DISTINCT r.patent_id) AS patent_count,
    ROUND(CAST(COUNT(DISTINCT r.patent_id) AS FLOAT) / COUNT(DISTINCT i.inventor_id), 2) AS avg_patents_per_inventor
FROM relationships r
JOIN inventors i USING(inventor_id)
GROUP BY i.country
HAVING inventor_count > 10
ORDER BY avg_patents_per_inventor DESC
LIMIT 20;


-- Company-Inventor collaboration analysis
SELECT
    c.name AS company_name,
    COUNT(DISTINCT r.inventor_id) AS unique_inventors,
    COUNT(DISTINCT r.patent_id) AS total_patents,
    ROUND(CAST(COUNT(DISTINCT r.patent_id) AS FLOAT) / COUNT(DISTINCT r.inventor_id), 2) AS patents_per_inventor
FROM relationships r
JOIN companies c USING(company_id)
GROUP BY c.company_id, c.name
HAVING total_patents > 5
ORDER BY total_patents DESC
LIMIT 20;


-- Year-over-year patent growth
WITH yearly_counts AS (
    SELECT
        year,
        COUNT(*) AS patent_count
    FROM patents
    GROUP BY year
)
SELECT
    year,
    patent_count,
    LAG(patent_count) OVER (ORDER BY year) AS previous_year_count,
    patent_count - LAG(patent_count) OVER (ORDER BY year) AS yoy_change,
    ROUND(
        (CAST(patent_count - LAG(patent_count) OVER (ORDER BY year) AS FLOAT) / 
         LAG(patent_count) OVER (ORDER BY year)) * 100, 
        2
    ) AS yoy_growth_pct
FROM yearly_counts
ORDER BY year;


-- ============================================================================
-- END OF ANALYSIS QUERIES
-- ============================================================================
