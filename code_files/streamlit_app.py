"""Professional Patent Intelligence Platform - Modern Streamlit Dashboard."""

import sqlite3
from pathlib import Path
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DB_PATH = "patent_analysis.db"

st.set_page_config(
    page_title="Patent Intelligence Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

        html, body, [class*="css"]  {
            font-family: 'Inter', sans-serif !important;
            color: #0f172a;
            background: #eef4fb;
        }

        .stApp {
            background: #f1f5f9;
        }

        .sidebar .sidebar-content {
            background: linear-gradient(180deg, #111827 0%, #1f2937 100%);
            color: #f8fafc;
        }

        .sidebar .stMarkdown, .sidebar .stButton>button, .sidebar .stRadio>div>label {
            color: #f8fafc !important;
        }

        .sidebar .stRadio>div>label[data-checked="true"] {
            background: rgba(59, 130, 246, 0.18) !important;
            color: #ffffff !important;
            border-color: rgba(148, 163, 184, 0.4) !important;
        }

        .card {
            background: #ffffff;
            border-radius: 22px;
            padding: 1.8rem;
            box-shadow: 0 20px 45px rgba(15, 23, 42, 0.06);
            border: 1px solid rgba(226, 232, 240, 0.95);
            margin-bottom: 1.5rem;
        }

        .hero-card {
            background: linear-gradient(135deg, #111827 0%, #1e293b 100%);
            color: #f8fafc;
            border: none;
        }

        .hero-card h1 {
            margin: 0;
            font-size: 2.8rem;
            letter-spacing: -0.04em;
        }

        .hero-card p {
            color: rgba(226, 232, 240, 0.92);
            margin: 0.85rem 0 0;
            font-size: 1rem;
            line-height: 1.7;
        }

        .hero-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            margin-top: 1.5rem;
            padding: 0.75rem 1.1rem;
            border-radius: 999px;
            background: rgba(59, 130, 246, 0.14);
            color: #f8fafc;
            font-weight: 600;
            font-size: 0.92rem;
        }

        .metric-card {
            background: #ffffff;
            border-radius: 20px;
            padding: 1.5rem;
            border: 1px solid rgba(226, 232, 240, 0.9);
            box-shadow: 0 16px 35px rgba(15, 23, 42, 0.05);
        }

        .metric-card h4 {
            margin: 0 0 0.55rem;
            color: #64748b;
            font-size: 0.85rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }

        .metric-card .value {
            margin: 0;
            font-size: 2.1rem;
            font-weight: 800;
            color: #0f172a;
        }

        .metric-card .delta {
            color: #0f172a;
            margin-top: 0.5rem;
            font-weight: 600;
            opacity: 0.8;
        }

        .section-title {
            margin: 0 0 1rem;
            font-size: 1.55rem;
            font-weight: 700;
            color: #111827;
        }

        .table-container {
            border-radius: 20px;
            overflow: hidden;
            border: 1px solid #e2e8f0;
        }

        .streamlit-expanderHeader {
            font-weight: 700;
        }

        .stDataFrame table {
            border-collapse: collapse;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_connection(db_path: str):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@st.cache_data(show_spinner=False)
def load_comprehensive_data(_conn):
    data = {}

    data["totals"] = pd.read_sql_query(
        """
        SELECT
            (SELECT COUNT(*) FROM patents) AS total_patents,
            (SELECT COUNT(*) FROM inventors) AS total_inventors,
            (SELECT COUNT(*) FROM companies) AS total_companies,
            (SELECT COUNT(*) FROM relationships) AS total_relationships,
            (SELECT COUNT(DISTINCT year) FROM patents WHERE year > 0) AS years_covered,
            (SELECT MIN(year) FROM patents WHERE year > 0) AS earliest_year,
            (SELECT MAX(year) FROM patents WHERE year > 0) AS latest_year
        """,
        _conn,
    )

    data["top_inventors"] = pd.read_sql_query(
        """
        SELECT
            i.inventor_id,
            i.name,
            i.country,
            COUNT(DISTINCT r.patent_id) AS patent_count
        FROM relationships r
        JOIN inventors i USING(inventor_id)
        GROUP BY i.inventor_id, i.name, i.country
        ORDER BY patent_count DESC, i.name
        LIMIT 20
        """,
        _conn,
    )

    data["top_companies"] = pd.read_sql_query(
        """
        SELECT
            c.company_id,
            c.name,
            COUNT(DISTINCT r.patent_id) AS patent_count
        FROM relationships r
        JOIN companies c USING(company_id)
        GROUP BY c.company_id, c.name
        ORDER BY patent_count DESC, c.name
        LIMIT 20
        """,
        _conn,
    )

    data["top_countries"] = pd.read_sql_query(
        """
        SELECT
            i.country,
            COUNT(DISTINCT r.patent_id) AS patent_count,
            ROUND(COUNT(DISTINCT r.patent_id) * 100.0 / NULLIF((SELECT COUNT(DISTINCT patent_id) FROM relationships), 0), 2) AS market_share
        FROM relationships r
        JOIN inventors i USING(inventor_id)
        WHERE i.country IS NOT NULL AND i.country != 'Unknown'
        GROUP BY i.country
        ORDER BY patent_count DESC
        LIMIT 25
        """,
        _conn,
    )

    data["patents_per_year"] = pd.read_sql_query(
        """
        SELECT
            year,
            COUNT(*) AS patent_count
        FROM patents
        WHERE year > 0
        GROUP BY year
        ORDER BY year
        """,
        _conn,
    )

    data["patent_details"] = pd.read_sql_query(
        """
        SELECT
            p.patent_id,
            p.title,
            p.year,
            p.filing_date,
            COUNT(DISTINCT r.inventor_id) AS inventor_count,
            COUNT(DISTINCT r.company_id) AS company_count
        FROM patents p
        LEFT JOIN relationships r USING(patent_id)
        GROUP BY p.patent_id, p.title, p.year, p.filing_date
        ORDER BY p.year DESC
        LIMIT 100
        """,
        _conn,
    )

    data["inventor_productivity"] = pd.read_sql_query(
        """
        WITH inventor_stats AS (
            SELECT
                i.inventor_id,
                i.name,
                i.country,
                COUNT(DISTINCT r.patent_id) AS total_patents
            FROM inventors i
            JOIN relationships r USING(inventor_id)
            GROUP BY i.inventor_id, i.name, i.country
        ),
        country_stats AS (
            SELECT
                country,
                AVG(total_patents) AS avg_patents_per_inventor
            FROM inventor_stats
            GROUP BY country
        )
        SELECT
            i.inventor_id,
            i.name,
            i.country,
            i.total_patents,
            ROUND(c.avg_patents_per_inventor, 2) AS country_avg,
            ROUND((i.total_patents - c.avg_patents_per_inventor) / c.avg_patents_per_inventor * 100, 2) AS performance_vs_avg
        FROM inventor_stats i
        JOIN country_stats c USING(country)
        WHERE i.total_patents > c.avg_patents_per_inventor
        ORDER BY performance_vs_avg DESC
        LIMIT 50
        """,
        _conn,
    )

    data["ranked_inventors"] = pd.read_sql_query(
        """
        WITH inventor_counts AS (
            SELECT
                i.country,
                i.inventor_id,
                i.name,
                COUNT(DISTINCT r.patent_id) AS patent_count
            FROM inventors i
            JOIN relationships r USING(inventor_id)
            WHERE i.country IS NOT NULL AND i.country != 'Unknown'
            GROUP BY i.country, i.inventor_id, i.name
        )
        SELECT
            country,
            inventor_id,
            name,
            patent_count,
            ROW_NUMBER() OVER (PARTITION BY country ORDER BY patent_count DESC, name) AS rank
        FROM inventor_counts
        WHERE patent_count > 1
        ORDER BY country, rank
        LIMIT 100
        """,
        _conn,
    )

    return data


def build_layout():
    data = load_comprehensive_data(get_connection(DB_PATH))
    totals = data["totals"].iloc[0]

    st.sidebar.title("Patent Intelligence")
    st.sidebar.markdown("""
    High-volume analytics for patent discovery, portfolio performance and inventor/company insights.
    """)
    st.sidebar.divider()

    page = st.sidebar.radio(
        "Navigation",
        [
            "Executive Summary",
            "Top Inventors",
            "Top Companies",
            "Country Leadership",
            "Patent Trends",
            "Patent Details",
            "Inventor Productivity",
            "Country Rankings",
        ],
        index=0,
    )

    st.sidebar.divider()
    st.sidebar.markdown("### Data health")
    st.sidebar.metric("Patents", f"{int(totals['total_patents']):,}")
    st.sidebar.metric("Inventors", f"{int(totals['total_inventors']):,}")
    st.sidebar.metric("Companies", f"{int(totals['total_companies']):,}")
    st.sidebar.markdown(
        f"**Updated**: {datetime.now().strftime('%b %d, %Y %H:%M')}"
    )

    if totals["total_patents"] >= 1_000_000:
        st.sidebar.success("Ready for 1,000,000+ patents")
    else:
        st.sidebar.info(f"Loaded {int(totals['total_patents']):,} patents")

    st.sidebar.divider()
    st.sidebar.caption("Use the navigation menu to explore analytics, relationship discovery, and trends.")

    if page == "Executive Summary":
        show_dashboard(data, totals)
    elif page == "Top Inventors":
        show_top_inventors(data)
    elif page == "Top Companies":
        show_top_companies(data)
    elif page == "Country Leadership":
        show_country_leadership(data)
    elif page == "Patent Trends":
        show_patent_trends(data)
    elif page == "Patent Details":
        show_patent_details(data)
    elif page == "Inventor Productivity":
        show_inventor_productivity(data)
    elif page == "Country Rankings":
        show_country_rankings(data)


def show_dashboard(data, totals):
    st.markdown(
        '<div class="hero-card card">'
        '<h1>Enterprise Patent Intelligence</h1>'
        '<p>Built for high-volume portfolios, this dashboard surfaces the most important insights without loading every record into the browser.</p>'
        f'<div class="hero-pill">Dataset size: {int(totals["total_patents"]):,} patents</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    col1, col2, col3, col4 = st.columns([1, 1, 1, 1], gap="large")
    with col1:
        st.markdown('<div class="metric-card card"><h4>Total Patents</h4><p class="value">{:,}</p><p class="delta">Live production dataset</p></div>'.format(int(totals["total_patents"])), unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="metric-card card"><h4>Total Inventors</h4><p class="value">{:,}</p><p class="delta">Active inventor profiles</p></div>'.format(int(totals["total_inventors"])), unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="metric-card card"><h4>Total Companies</h4><p class="value">{:,}</p><p class="delta">Assignee network size</p></div>'.format(int(totals["total_companies"])), unsafe_allow_html=True)
    with col4:
        st.markdown('<div class="metric-card card"><h4>Relationships</h4><p class="value">{:,}</p><p class="delta">Patents linked to inventors and companies</p></div>'.format(int(totals["total_relationships"])), unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="card"><div class="section-title">Patent pipeline health</div>', unsafe_allow_html=True)
        health_cols = st.columns([1, 1, 1], gap="large")
        with health_cols[0]:
            st.metric("Years Covered", f"{int(totals['years_covered'])}", f"{int(totals['earliest_year'])}-{int(totals['latest_year'])}")
        with health_cols[1]:
            share = data['top_countries']['market_share'].iloc[0] if not data['top_countries'].empty else 0
            st.metric("Top country share", f"{share}%", "Market concentration")
        with health_cols[2]:
            top_inventor_patents = data['top_inventors']['patent_count'].iloc[0] if not data['top_inventors'].empty else 0
            st.metric("Top inventor patents", f"{int(top_inventor_patents):,}", "Highest inventor volume")
        st.markdown('</div>', unsafe_allow_html=True)

    chart_col1, chart_col2 = st.columns([1.5, 1], gap="large")
    with chart_col1:
        st.markdown('<div class="card"><div class="section-title">Patents Filed by Year</div>', unsafe_allow_html=True)
        fig = px.area(
            data['patents_per_year'],
            x='year',
            y='patent_count',
            title=None,
            labels={'year': 'Year', 'patent_count': 'Patents'},
            template='plotly_white',
        )
        fig.update_traces(line=dict(color='#0f766e', width=4), fillcolor='rgba(15,118,110,0.18)')
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='#f7fbfc', plot_bgcolor='#f7fbfc', height=420)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with chart_col2:
        st.markdown('<div class="card"><div class="section-title">Top Patent Countries</div>', unsafe_allow_html=True)
        fig = px.bar(
            data['top_countries'].head(10),
            x='patent_count',
            y='country',
            orientation='h',
            labels={'patent_count': 'Patent Count', 'country': 'Country'},
            template='plotly_white',
            color_discrete_sequence=['#0f766e'],
        )
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='#f7fbfc', plot_bgcolor='#f7fbfc', height=420)
        fig.update_yaxes(categoryorder='total ascending')
        st.plotly_chart(fig, use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    with st.container():
        st.markdown('<div class="card"><div class="section-title">Top Inventors and Companies</div>', unsafe_allow_html=True)
        inv_col, cmp_col = st.columns(2, gap="large")
        with inv_col:
            st.markdown('**Top Inventors**')
            st.dataframe(data['top_inventors'].head(8), use_container_width=True)
        with cmp_col:
            st.markdown('**Top Companies**')
            st.dataframe(data['top_companies'].head(8), use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)


def show_top_inventors(data):
    st.markdown('<div class="card"><div class="section-title">Top Inventors by Patents</div></div>', unsafe_allow_html=True)
    fig = px.bar(
        data['top_inventors'].head(20),
        x='patent_count',
        y='name',
        orientation='h',
        labels={'patent_count': 'Patents', 'name': 'Inventor'},
        template='plotly_white',
        color_discrete_sequence=['#0f766e'],
    )
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='#f7fbfc', plot_bgcolor='#f7fbfc', height=700)
    fig.update_yaxes(categoryorder='total ascending')
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(data['top_inventors'], use_container_width=True)


def show_top_companies(data):
    st.markdown('<div class="card"><div class="section-title">Top Companies by Patents</div></div>', unsafe_allow_html=True)
    fig = px.bar(
        data['top_companies'].head(20),
        x='patent_count',
        y='name',
        orientation='h',
        labels={'patent_count': 'Patents', 'name': 'Company'},
        template='plotly_white',
        color_discrete_sequence=['#0f766e'],
    )
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='#f7fbfc', plot_bgcolor='#f7fbfc', height=700)
    fig.update_yaxes(categoryorder='total ascending')
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(data['top_companies'], use_container_width=True)


def show_country_leadership(data):
    st.markdown('<div class="card"><div class="section-title">Country Leadership</div></div>', unsafe_allow_html=True)
    fig = px.pie(
        data['top_countries'].head(8),
        names='country',
        values='patent_count',
        hole=0.42,
        color_discrete_sequence=px.colors.qualitative.Safe,
        template='plotly_white',
    )
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=520)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(data['top_countries'], use_container_width=True)


def show_patent_trends(data):
    st.markdown('<div class="card"><div class="section-title">Patent Trends Over Time</div></div>', unsafe_allow_html=True)
    fig = px.line(
        data['patents_per_year'],
        x='year',
        y='patent_count',
        labels={'year': 'Year', 'patent_count': 'Patents'},
        markers=True,
        template='plotly_white',
        color_discrete_sequence=['#0f766e'],
    )
    fig.update_traces(line=dict(color='#0f766e', width=4))
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor='#f7fbfc', plot_bgcolor='#f7fbfc', height=520)
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(data['patents_per_year'], use_container_width=True)


def show_patent_details(data):
    st.markdown('<div class="card"><div class="section-title">Patent Details Sample</div></div>', unsafe_allow_html=True)
    st.write('Showing a browser-safe sample of the latest 100 patents and their inventor/company linkage counts.')
    st.dataframe(data['patent_details'], use_container_width=True)


def show_inventor_productivity(data):
    st.markdown('<div class="card"><div class="section-title">Inventor Productivity</div></div>', unsafe_allow_html=True)
    st.write('Inventors outperforming their country average by patent volume.')
    st.dataframe(data['inventor_productivity'], use_container_width=True)


def show_country_rankings(data):
    st.markdown('<div class="card"><div class="section-title">Ranked Inventors by Country</div></div>', unsafe_allow_html=True)
    st.dataframe(data['ranked_inventors'], use_container_width=True)


if __name__ == '__main__':
    if not Path(DB_PATH).exists():
        st.error(f'Database not found: {DB_PATH}. Run `python main_incremental.py Raw` or `python main.py Raw` first.')
    else:
        build_layout()
