# Payment Dispute Intelligence

[![CI](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/workflows/ci.yml)

What do people complain about when a card payment goes wrong, and can a model sort those complaints automatically?

I've worked with payment dispute data in my job, so I wanted a project on the same problem using public data. This one takes real complaints from the U.S. Consumer Financial Protection Bureau (CFPB), cleans them, loads them into a small warehouse, predicts the type of problem, and lets you search them with a plain question.

**Built with:** PySpark, dbt, DuckDB, Airflow, scikit-learn, Streamlit, Docker

## What I found

I ran it on March to July 2026: 3.1 million rows, of which 58,999 were about credit cards, prepaid cards or money transfers. ([run log](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/runs/52404440446), [all the numbers](docs/results.md))

- **Disputed purchases are the biggest problem by far.** There were 13,667 of them. Scams on money transfers came second with 5,255.
- **The classifier gets 59% right across 22 issue types.** Always guessing the most common issue gets 23%. It's good at purchase disputes (0.81 F1) and bad at vague ones like "Other service problem" (0.14).
- **The simple model won.** TF-IDF with logistic regression beat the embedding version, so that's the one used.
- **Search works well enough to be useful.** For 19 of 20 test questions, at least one of the top 5 results was about the right issue. Mixing keyword and vector search helped only a little.

## How it works

```mermaid
flowchart LR
    A[CFPB files] --> B[PySpark: clean and check]
    B -->|bad rows| Q[Quarantine]
    B --> C[Parquet]
    C --> D[dbt + DuckDB]
    D --> E[Issue classifier]
    D --> F[Search]
    D --> G[Trends]
    E --> H[Streamlit app]
    F --> H
    G --> H
```

The code is in [`src/disputes`](src/disputes), one file per step, and the SQL models are in [`dbt/models`](dbt/models).

## Try it

You need Python 3.11 or 3.12, and Java 17 or later.

```bash
git clone https://github.com/verma23vaishali/payment-dispute-intelligence.git
cd payment-dispute-intelligence
pip install -e ".[app,dev]"

disputes all --sample                # small made-up dataset, good for a first try
streamlit run src/disputes/app.py
```

For the real data, run `disputes all`. It downloads five large files from the CFPB into `data/raw/`, so check your disk space first. After that you can ask questions from the terminal:

```bash
disputes ask "Why was my dispute with a merchant denied?"
```

Answers are quotes from real complaints with their IDs. You can also plug in an LLM to write a summary by setting `LLM_API_KEY` and `LLM_MODEL` (plus `LLM_BASE_URL` if it isn't OpenAI). That part has tests, but I haven't measured it with a live model yet.

## Decisions worth explaining

**Testing on later complaints.** The model trains on older complaints and is tested on newer ones. A random split would look better but wouldn't match how it would really be used.

**Removing copy-paste complaints.** Lots of people send the same template. If copies end up in both training and test data, the score looks better than it is.

**Keeping bad rows.** Rows that fail a check go to a quarantine folder with the reason. No payment complaint failed in this run, so the tests use planted bad rows to prove the checks work.

## What it can't do

- Complaints are one side of the story. Nobody has verified them.
- People pick their own issue category and the categories overlap, so some "wrong" predictions are arguable.
- 20 test questions is a small set.
- The Airflow DAG loads without errors, but it isn't running on a server.

## Next

- [ ] Write more test questions
- [ ] Test the LLM summaries properly
- [ ] Add Snowflake as a second dbt target

## Data

[CFPB complaint archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/). Personal details are masked by the CFPB. The data isn't stored in this repo.
