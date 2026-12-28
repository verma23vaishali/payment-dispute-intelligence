# Payment Dispute Intelligence

[![CI](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/workflows/ci.yml)

**Domain:** Financial Services / Payments and Disputes

An end-to-end data and machine learning pipeline on real U.S. payment
complaints. It cleans and checks the data, models it in a warehouse,
predicts the type of problem in each complaint, and lets you search the
complaints with a plain question.

## Description

The pipeline downloads complaint files published by the Consumer Financial
Protection Bureau (CFPB) and keeps the ones about credit cards, prepaid
cards and money transfers. PySpark cleans each row and runs it through a
six-rule data quality gate. dbt then builds a tested star schema in DuckDB.
From there, a classifier predicts the complaint's issue, a hybrid search
index finds similar complaints, and a Streamlit app shows the results.

## Key Responsibilities Demonstrated

- Built a PySpark ingestion and cleaning step that processed 3.1 million
  rows and handles multi-line text, masked personal details and mixed date
  formats
- Built a six-rule data quality gate (missing ID, invalid date, missing
  issue, missing company, sent before received, duplicate ID) that
  quarantines failing rows with the reason attached
- Modeled the data in dbt as a star schema with two reporting tables and
  10 data tests, including a check that no complaints are lost
- Compared two text classifiers and tested the winner on later complaints
  it had never seen
- Removed copy-paste complaints before training, so the same text cannot
  appear in both the training and test data
- Built hybrid search that combines keyword (BM25) and vector ranking, and
  cites the ID of every complaint it quotes
- Structured the codebase as an installable package with unit tests,
  Docker, an Airflow DAG and a CI workflow

## Technology Used

Python, PySpark, dbt, DuckDB, Apache Airflow, scikit-learn, WordLlama
(text embeddings), pandas, Streamlit, Docker, pytest, GitHub Actions.

---

## Results Snapshot

Run on CFPB data for March to July 2026
([run log](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/runs/52404440446)):

| Data | Issue Classifier | Search |
|---|---|---|
| 3,146,008 rows processed | 59.2% accuracy across 22 issues | 19 of 20 test questions had a right result in the top 5 |
| 58,999 payment complaints from 563 companies | 22.7% if you always guess the most common issue | 64% of top-5 results had the right issue |
| 22,501 distinct complaint texts | Macro F1: 0.466 | 9% for a random guess |

**Key findings:**

1. Disputed purchases are the most common problem, with 13,667 complaints.
   Money transfer scams are second, with 5,255.
2. The simpler TF-IDF model beat the embedding model, so the pipeline
   uses it.
3. The classifier is good at purchase disputes (0.81 F1) and weak on vague
   issues such as "Other service problem" (0.14 F1).

Full tables are in [`docs/results.md`](docs/results.md).

## Project Structure

```
payment-dispute-intelligence/
├── config.yaml                      # source files, products, model and search settings
├── src/disputes/
│   ├── cli.py                       # runs one step or the whole pipeline
│   ├── ingest.py                    # downloads and unzips the CFPB files
│   ├── sample.py                    # makes a small synthetic dataset
│   ├── transform.py                 # PySpark cleaning and data quality gate
│   ├── classify.py                  # trains and compares issue classifiers
│   ├── embed.py                     # text embeddings
│   ├── search.py                    # BM25 + vector hybrid search
│   ├── answer.py                    # answers with cited complaints
│   ├── evaluate.py                  # measures search quality
│   ├── report.py                    # writes the results report
│   └── app.py                       # Streamlit app
├── dbt/
│   ├── models/staging/              # cleaned complaints
│   ├── models/marts/                # facts, dimensions, reporting tables
│   └── tests/                       # custom data test
├── dags/payment_disputes.py         # Airflow DAG
├── eval/questions.csv               # 20 search test questions
├── tests/                           # pytest unit tests
├── docs/results.md                  # detailed results
├── Dockerfile
├── pyproject.toml
└── .github/workflows/               # CI and full pipeline run
```

## Setup

Requires Python 3.11 or 3.12, and Java 17 or later.

```bash
git clone https://github.com/verma23vaishali/payment-dispute-intelligence.git
cd payment-dispute-intelligence
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -e ".[app,dev]"
```

## Run

```bash
# Quick demo on synthetic data
disputes all --sample

# Full run: downloads the real CFPB files into data/raw/
disputes all

# Ask a question
disputes ask "Why was my dispute with a merchant denied?"

# Open the app
streamlit run src/disputes/app.py
```

This runs the full pipeline: ingest → data quality gate → dbt models →
classifier → search index → evaluation → `reports/results.md`.

## Test

```bash
pytest -v
```

## Docker

```bash
docker build -t disputes .
docker run -p 8501:8501 disputes
```

## Notes

- **Data source:** [CFPB complaint archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/).
  The files are large, so they are downloaded at run time and not stored in
  this repository.
- Complaints are consumers' own accounts and have not been verified.
- Consumers choose the issue category themselves and many categories
  overlap, which limits how accurate a classifier can be.
- No payment complaint failed the quality gate in this run. The unit tests
  use planted bad rows to prove the rules work.
- The app can also use an LLM to write summaries (`LLM_API_KEY` and
  `LLM_MODEL`). This is covered by unit tests but has not been evaluated
  with a live model.
- The Airflow DAG is checked in CI but is not deployed.
