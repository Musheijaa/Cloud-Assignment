-- Patent Intelligence Platform - Database Schema
-- Global patent data with inventor and company relationships
-- Created: May 2026

PRAGMA foreign_keys = ON;

-- Patent records with metadata
CREATE TABLE IF NOT EXISTS patents (
    patent_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    abstract TEXT,
    filing_date TEXT,
    year INTEGER NOT NULL
);

-- Inventor records with geographic information
CREATE TABLE IF NOT EXISTS inventors (
    inventor_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    country TEXT NOT NULL
);

-- Company/Assignee records
CREATE TABLE IF NOT EXISTS companies (
    company_id TEXT PRIMARY KEY,
    name TEXT NOT NULL
);

-- Relationships linking patents to inventors and companies
CREATE TABLE IF NOT EXISTS relationships (
    patent_id TEXT NOT NULL,
    inventor_id TEXT NOT NULL,
    company_id TEXT NOT NULL,
    PRIMARY KEY (patent_id, inventor_id, company_id),
    FOREIGN KEY (patent_id) REFERENCES patents(patent_id) ON DELETE CASCADE,
    FOREIGN KEY (inventor_id) REFERENCES inventors(inventor_id) ON DELETE CASCADE,
    FOREIGN KEY (company_id) REFERENCES companies(company_id) ON DELETE CASCADE
);

-- Indexes for optimized query performance on large datasets (1M+ patents)
CREATE INDEX IF NOT EXISTS idx_relationships_patent ON relationships(patent_id);
CREATE INDEX IF NOT EXISTS idx_relationships_inventor ON relationships(inventor_id);
CREATE INDEX IF NOT EXISTS idx_relationships_company ON relationships(company_id);
CREATE INDEX IF NOT EXISTS idx_patents_year ON patents(year);
CREATE INDEX IF NOT EXISTS idx_inventors_country ON inventors(country);
