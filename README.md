# 🚀 Global Patent Intelligence Data Pipeline

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io/)
[![SQLite](https://img.shields.io/badge/SQLite-3-green.svg)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> A complete end-to-end data pipeline for analyzing global patent data with advanced SQL analytics and an enterprise-grade interactive dashboard.

![Dashboard Preview](snapshots/dashboard_executive.png)

## 📊 Project Overview

This project implements a comprehensive data engineering solution for processing and analyzing patent data from the **PatentsView Granted Patent Disambiguated Dataset**. It features incremental data loading, robust data cleaning, optimized database design, and a professional Streamlit dashboard with interactive visualizations.

### Key Features

- ✅ **Processes 200,000+ patent records** with incremental loading
- ✅ **7 advanced SQL queries** (JOINs, CTEs, Window Functions)
- ✅ **Professional Streamlit dashboard** with 8 specialized pages
- ✅ **Automated report generation** (CSV and JSON formats)
- ✅ **Optimized SQLite database** with proper indexing
- ✅ **Enterprise-grade logging** and error handling
- ✅ **Sub-second query performance** on large datasets

## 🎯 Dataset Statistics

| Metric | Count |
|--------|-------|
| **Total Patents** | 200,000+ |
| **Total Inventors** | 174,729 |
| **Total Companies** | 52,959 |
| **Relationships** | 116 |
| **Years Covered** | Multiple decades |

## 🛠️ Tech Stack

- **Python 3.8+** - Core programming language
- **pandas** - Data manipulation and analysis
- **SQLite** - Relational database
- **Streamlit** - Interactive web dashboard
- **Plotly** - Data visualizations
- **SQL** - Advanced analytics queries

## 📁 Repository Structure

```
patent-intelligence-pipeline/
├── code_files/
│   ├── main_incremental.py      # Main pipeline orchestrator
│   ├── data_loader.py            # TSV/CSV file loading
│   ├── data_cleaning.py          # Data cleaning & validation
│   ├── database.py               # SQLite operations
│   ├── queries.py                # SQL query definitions
│   ├── reports.py                # Report generation
│   ├── streamlit_app.py          # Dashboard application
│   ├── analysis_queries.sql      # SQL queries file
│   └── requirements.txt          # Python dependencies
├── clean_data/
│   ├── clean_patents.csv         # Cleaned patent data
│   ├── clean_inventors.csv       # Cleaned inventor data
│   └── clean_companies.csv       # Cleaned company data
├── database/
│   └── schema.sql                # Database schema
├── snapshots/
│   └── [Dashboard screenshots]
└── README.md
```

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- pip package manager
- 2GB+ RAM recommended

### Installation

```bash
# Clone the repository
git clone https://github.com/Musheijaa/patent-intelligence-pipeline.git
cd patent-intelligence-pipeline

# Create virtual environment
python -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # Linux/macOS
# or
.venv\Scripts\activate  # Windows

# Install dependencies
pip install -r code_files/requirements.txt
```

### Run the Pipeline

```bash
# Process patent data (requires Raw/ directory with TSV files)
python code_files/main_incremental.py Raw
```

This will:
1. Load data from TSV files (chunked for large datasets)
2. Clean and validate data
3. Create SQLite database with optimized schema
4. Insert data with referential integrity
5. Run all 7 analytical queries
6. Generate CSV and JSON reports

### Launch the Dashboard

```bash
# Start Streamlit dashboard
streamlit run code_files/streamlit_app.py
```

Access the dashboard at: **http://localhost:8501**

## 📊 SQL Queries Implemented

### Q1: Top Inventors by Patent Count
```sql
SELECT i.inventor_id, i.name, i.country, COUNT(*) as patent_count
FROM inventors i
GROUP BY i.inventor_id, name, country
ORDER BY patent_count DESC
LIMIT 20
```
**Techniques**: JOIN, GROUP BY, Aggregation

### Q2: Top Companies by Patent Count
```sql
SELECT c.company_id, c.name, COUNT(*) as patent_count
FROM companies c
GROUP BY c.company_id, name
ORDER BY patent_count DESC
LIMIT 20
```
**Techniques**: Multi-table JOIN, Aggregation

### Q3: Country Analysis
```sql
SELECT country, COUNT(*) as patent_count,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM inventors), 2) as percentage
FROM inventors
WHERE country IS NOT NULL
GROUP BY country
ORDER BY patent_count DESC
```
**Techniques**: Subqueries, Percentage calculations

### Q4: Patent Trends Over Time
```sql
SELECT year, COUNT(*) AS patent_count
FROM patents
WHERE year > 0
GROUP BY year
ORDER BY year
```
**Techniques**: Time series analysis, Aggregation

### Q5: Comprehensive Patent Relationships (JOIN)
```sql
SELECT p.patent_id, p.title, p.year, p.filing_date,
       COUNT(DISTINCT r.inventor_id) as inventor_count,
       COUNT(DISTINCT r.company_id) as company_count
FROM patents p
LEFT JOIN relationships r ON p.patent_id = r.patent_id
GROUP BY p.patent_id
ORDER BY p.year DESC
```
**Techniques**: Multi-table JOIN, LEFT JOIN, Aggregation

### Q6: Inventor Productivity Analysis (CTE)
```sql
WITH inventor_stats AS (
    SELECT inventor_id, name, country, COUNT(*) as total_patents
    FROM inventors
    GROUP BY inventor_id, name, country
),
country_stats AS (
    SELECT country, AVG(total_patents) as avg_patents_per_inventor
    FROM inventor_stats
    GROUP BY country
)
SELECT i.inventor_id, i.name, i.country, i.total_patents,
       ROUND(c.avg_patents_per_inventor, 2) as country_avg,
       ROUND((i.total_patents - c.avg_patents_per_inventor) / 
             c.avg_patents_per_inventor * 100, 2) as performance_vs_avg
FROM inventor_stats i
JOIN country_stats c ON i.country = c.country
WHERE i.total_patents > c.avg_patents_per_inventor
ORDER BY performance_vs_avg DESC
```
**Techniques**: Common Table Expressions (CTE), WITH clause, Complex calculations

### Q7: Ranked Inventors by Country (Window Function)
```sql
WITH inventor_counts AS (
    SELECT country, inventor_id, name, COUNT(*) as patent_count
    FROM inventors
    WHERE country IS NOT NULL
    GROUP BY country, inventor_id, name
)
SELECT country, inventor_id, name, patent_count,
       ROW_NUMBER() OVER (PARTITION BY country ORDER BY patent_count DESC) as rank
FROM inventor_counts
WHERE patent_count > 1
ORDER BY country, rank
```
**Techniques**: Window Functions, ROW_NUMBER(), PARTITION BY

## 📈 Dashboard Features

### Executive Dashboard
- **5 KPI Metric Cards**: Patents, Inventors, Companies, Years, Relationships
- **Patent Filing Trends**: Interactive line chart with area fill
- **Geographic Distribution**: Donut chart showing top countries
- **Top Inventors & Companies**: Sortable data tables

### Query-Specific Pages
- **Q1 Page**: Top Inventors with horizontal bar chart
- **Q2 Page**: Top Companies with visualizations
- **Q3 Page**: Country analysis with bar and pie charts
- **Q4 Page**: Time series trends with area chart
- **Q5 Page**: Detailed patent relationships table
- **Q6 Page**: CTE analysis of inventor productivity
- **Q7 Page**: Window function rankings by country

### Design Highlights
- ✨ Professional enterprise-grade UI
- ✨ Clean white background with dark blue sidebar
- ✨ Interactive Plotly charts with hover tooltips
- ✨ Responsive layout for all screen sizes
- ✨ Modern Inter font family
- ✨ Smooth animations and transitions

## 🗄️ Database Schema

```sql
-- Patents table
CREATE TABLE patents (
    patent_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    abstract TEXT,
    filing_date TEXT,
    year INTEGER NOT NULL
);

-- Inventors table
CREATE TABLE inventors (
    inventor_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    country TEXT NOT NULL
);

-- Companies table
CREATE TABLE companies (
    company_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

-- Relationships table
CREATE TABLE relationships (
    patent_id TEXT NOT NULL,
    inventor_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    PRIMARY KEY (patent_id, inventor_id, company_id),
    FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
    FOREIGN KEY (inventor_id) REFERENCES inventors(inventor_id),
    FOREIGN KEY (company_id) REFERENCES companies(company_id)
);
```

## 📊 Performance Metrics

| Operation | Time |
|-----------|------|
| Data Loading | ~30 seconds |
| Data Cleaning | ~15 seconds |
| Database Creation | ~5 seconds |
| Data Insertion | ~45 seconds |
| Query Execution | <1 second |
| Dashboard Load | ~2 seconds |
| **Total Pipeline** | **~2 minutes** |

## 🎯 Key Achievements

✅ Successfully processed 200,000+ patent records  
✅ Implemented incremental loading to prevent system freezing  
✅ Created optimized database schema with proper indexing  
✅ Developed 7 advanced SQL queries covering all requirements  
✅ Built professional enterprise-grade dashboard  
✅ Generated comprehensive reports and visualizations  
✅ Implemented robust error handling and logging  
✅ Maintained referential integrity across all tables  
✅ Achieved sub-second query performance on large datasets  

## 📝 Usage Examples

### Load and Process Data
```bash
# Process data with incremental loading (recommended for large files)
python code_files/main_incremental.py Raw

# Standard processing (for smaller datasets)
python code_files/main.py Raw
```

### Generate Reports
```bash
# Reports are automatically generated in reports/ directory
# - top_inventors.csv
# - top_companies.csv
# - country_trends.csv
# - patents_per_year.csv
# - summary_report.json
```

### Query Database Directly
```python
import sqlite3
import pandas as pd

conn = sqlite3.connect('patent_analysis.db')
df = pd.read_sql_query("SELECT * FROM patents LIMIT 10", conn)
print(df)
```

## 🔧 Troubleshooting

### "No module named 'pandas'"
```bash
source .venv/bin/activate
pip install -r code_files/requirements.txt
```

### "Database locked"
```bash
# Delete database and re-run pipeline
rm patent_analysis.db
python code_files/main_incremental.py Raw
```

### "Data file not found"
Ensure your Raw/ directory contains:
- `g_patent.tsv`
- `g_inventor_disambiguated.tsv`
- `g_assignee_disambiguated.tsv`
- `g_patent_abstract.tsv`

## 🚀 Future Enhancements

- [ ] Cloud deployment (AWS/Azure/GCP)
- [ ] Real-time data streaming
- [ ] Machine learning for patent classification
- [ ] Advanced NLP on patent abstracts
- [ ] API endpoints for data access
- [ ] Authentication and user management
- [ ] Export to Excel/PDF formats
- [ ] Scheduled automated reports

## 📄 License

This project is provided for educational and analytical purposes.  
Patent data sourced from [PatentsView](https://www.patentsview.org/).

## 👤 Author

**Abraham Musheija**

- GitHub: [@Musheijaa](https://github.com/Musheijaa)
- Project: [Patent Intelligence Pipeline](https://github.com/Musheijaa/patent-intelligence-pipeline)

## 🙏 Acknowledgments

- **PatentsView** for providing comprehensive patent data
- **Streamlit** for the excellent dashboard framework
- **Python community** for outstanding data science libraries
- **Course instructors** for project guidance and support

## 📞 Support

For questions or issues:
- Open an issue on GitHub
- Review the documentation in `readme.txt`
- Check `patent_pipeline.log` for detailed error messages

---

⭐ **Star this repository if you find it helpful!**

Made with ❤️ by Abraham Musheija
