# Payment Dispute Intelligence

[![CI](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/workflows/ci.yml)

An end-to-end data and AI project on real U.S. payment complaints. It cleans and tests the data, models it in a warehouse, predicts what each complaint is about, and answers questions with citations to the original complaints.

**Stack:** PySpark, dbt, DuckDB, Airflow, scikit-learn, embeddings, hybrid search (RAG), Streamlit, Docker, GitHub Actions

## Results

The first full run on real data is in progress. Measured results will be added here.

## How it works

```mermaid
flowchart LR
    A[CFPB archive files] --> B[PySpark: clean and check]
    B -->|failed a rule| Q[Quarantine with reasons]
    B -->|passed| C[Parquet by month]
    C --> D[dbt + DuckDB: tested star schema]
    D --> E[Issue classifier]
    D --> F[Hybrid search index]
    D --> G[Company and issue trends]
    F --> H[Cited answers]
    E --> I[Streamlit app]
    G --> I
    H --> I
```

| Step | Code | What it does |
|---|---|---|
| Ingest | [`ingest.py`](src/disputes/ingest.py) | Downloads and safely unpacks the official files |
| Transform | [`transform.py`](src/disputes/transform.py) | Applies six quality rules and keeps failed rows with the reason |
| Model | [`dbt/`](dbt) | Builds facts, dimensions and two reporting tables, with 10 data tests |
| Classify | [`classify.py`](src/disputes/classify.py) | Compares two models, then tests the winner on later complaints |
| Search | [`search.py`](src/disputes/search.py) | Combines keyword (BM25) and vector search |
| Answer | [`answer.py`](src/disputes/answer.py) | Cites sources, and refuses when the evidence is weak |
| Evaluate | [`evaluate.py`](src/disputes/evaluate.py) | Measures search quality against a random guess |

## Run it

You need Python 3.11 or 3.12 and Java 17 or later.

```bash
git clone https://github.com/verma23vaishali/payment-dispute-intelligence.git
cd payment-dispute-intelligence
pip install -e ".[app,dev]"

disputes all --sample       # quick demo on synthetic data
disputes all                # full run: downloads the real CFPB files
disputes ask "Why was my dispute with a merchant denied?"
streamlit run src/disputes/app.py
```

Or use Docker: `docker build -t disputes . && docker run -p 8501:8501 disputes`

**Optional LLM summaries.** By default, answers are cited excerpts, so no API key is needed. To have an LLM write a summary, set `LLM_API_KEY`, `LLM_MODEL` and, for a provider other than OpenAI, `LLM_BASE_URL`. If the LLM cites a complaint that was not retrieved, its answer is discarded and the excerpts are shown instead.

## Design choices

- **Test on later complaints.** The classifier trains on earlier months and is tested on newer ones, which is how it would be used.
- **Remove copy-paste complaints first.** Many people submit the same template. Leaving copies in would put the same text in training and testing, and inflate the score.
- **Combine two kinds of search.** Keyword search finds exact terms such as "chargeback". Vector search finds the same idea in different words.
- **Treat complaint text as untrusted.** Complaints are wrapped as data in the LLM prompt, so text inside them cannot close its own wrapper.

## Limits

- Complaints are consumers' own accounts. They are **not verified**, and they are not a representative sample of all customers.
- Only complaints with a published story are included, so company counts here are **not total complaint counts**.
- The issue label is chosen by the consumer and is sometimes wrong, which limits how accurate any classifier can look.
- Search quality is measured by matching issues. That is a useful signal, but not proof that every answer is correct. LLM summaries have not been evaluated.
- The Airflow DAG is checked for errors in CI but is not deployed anywhere.

## Data

[CFPB Consumer Complaint Database Narratives Archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/). The CFPB masks personal details before publishing. The files to load are listed in [`config.yaml`](config.yaml). No complaint data is stored in this repository, and the `--sample` option uses invented text.
