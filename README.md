# Portevo SaaS Metrics — Product Analytics SQL

SQL analysis of a simulated SaaS product database for Portevo, an AI-powered career intelligence platform for public health professionals. Models real product analytics including conversion funnels, cohort revenue, channel performance, and churn patterns across 300 users and 12 months of activity.

## Key Findings

- **Referral channel converts at 2x the rate of Organic (18.7% vs 9.0%) — highest-leverage acquisition source**
- **Revenue is severely concentrated: top quintile (8 users, 22%) drives 66.8% of total revenue ($1,301 of $1,947)**
- **78% of non-converting users churn after just 1–2 sessions (138 single-session, 68 two-session drop-offs)**
- **Dashboard Service generates nearly equal revenue to Full Reports despite 4.6x fewer transactions ($854 vs $874) — premium services are the highest-margin lever**

## SQL Concepts Covered

`SERIAL` · Multi-table `JOIN`s · `CASE` statements · Window functions (`NTILE OVER`) · Cohort analysis · Funnel analysis · Revenue concentration · `GROUP BY` · CTEs · `NULLIF` · Date arithmetic

## Project Structure

| File | Description |
|------|-------------|
| `01_schema.sql` | Table definitions for `users`, `sessions`, `transactions`, `report_generations` |
| `02_queries.sql` | 15 analytical queries covering conversion funnels, revenue trends, churn patterns, and product performance |
| `seed.py` | Python script to populate the database with 300 epidemiologically-weighted SaaS user records |

## Setup

**Prerequisites:** PostgreSQL, Python 3, psycopg2-binary

```bash
# Create the database
psql -U <user> -c "CREATE DATABASE portevo_metrics;"

# Apply schema
psql -U <user> -d portevo_metrics -f 01_schema.sql

# Seed data (uses random.seed(42) for reproducibility)
pip install psycopg2-binary
python seed.py

# Run queries
psql -U <user> -d portevo_metrics -f 02_queries.sql
```

## Dataset Overview

| Dimension | Detail |
|-----------|--------|
| Total users | 300 (June 2025 – June 2026) |
| Overall conversion rate | 12.3% |
| Total revenue | $1,946.76 |
| MRR | $162.23 |
| Avg revenue per paying user (ARPPU) | $52.62 |
| Avg days to conversion | 16 days |
| Acquisition channels | Organic, Referral, LinkedIn, Email Campaign, Direct |
| Products | Full Report ($19), Dashboard Service, Data Cleaning, Documentation |
| User types | MPH Student, MPH Graduate, PH Professional, Career Changer |
