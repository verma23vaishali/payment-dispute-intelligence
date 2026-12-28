# Detailed results

Produced by [this pipeline run](https://github.com/verma23vaishali/payment-dispute-intelligence/actions/runs/52404440446) on complaints received March 1 to July 31, 2026.

## Issue classifier

Trained on 17,438 complaints and tested on 4,338 later ones (June 17 to July 29, 2026). Issues with fewer than 100 training examples are left out, so the model covers 96.6% of test complaints.

| Model | Data | Accuracy | Macro F1 |
|---|---|---|---|
| TF-IDF + logistic regression (chosen) | Validation | 58.6% | 0.483 |
| Embeddings + logistic regression | Validation | 50.9% | 0.414 |
| TF-IDF + logistic regression (chosen) | **Test** | **59.2%** | **0.466** |
| Always guess the most common issue | Test | 22.7% | 0.017 |

| Issue | F1 | Test complaints |
|---|---|---|
| Problem with a purchase shown on your statement | 0.81 | 983 |
| Fees or interest | 0.69 | 380 |
| Getting a credit card | 0.65 | 262 |
| Fraud or scam | 0.64 | 414 |
| Trouble using the card | 0.63 | 77 |
| Trouble accessing funds in your mobile or digital wallet | 0.60 | 148 |
| Advertising and marketing, including promotional offers | 0.59 | 181 |
| Trouble using your card | 0.55 | 156 |
| Closing your account | 0.55 | 210 |
| Struggling to pay your bill | 0.54 | 35 |
| Managing, opening, or closing your mobile wallet account | 0.53 | 96 |
| Problem when making payments | 0.51 | 171 |
| Unauthorized transactions or other transaction problem | 0.46 | 228 |
| Other features, terms, or problems | 0.45 | 369 |
| Other transaction problem | 0.40 | 202 |
| Incorrect information on your report | 0.38 | 72 |
| Money was not available when promised | 0.36 | 100 |
| Problem with a purchase or transfer | 0.27 | 75 |
| Problem with a company's investigation into an existing problem | 0.20 | 66 |
| Confusing or missing disclosures | 0.18 | 35 |
| Other service problem | 0.14 | 32 |
| Unexpected or other fees | 0.13 | 46 |

## Search

Share of the top 5 results that have the right issue.

| Method | 500 similar-complaint queries | 20 written questions | Questions with a right result in the top 5 |
|---|---|---|---|
| Random guess | 9.8% | 8.9% | |
| Keyword (BM25) | 45.0% | 62.0% | 90% |
| Vector | 45.7% | 63.0% | 95% |
| Hybrid | 46.6% | 64.0% | 95% |

## Most common issues

| Product | Issue | Complaints |
|---|---|---|
| Credit card | Problem with a purchase shown on your statement | 13,667 |
| Money transfer, virtual currency, or money service | Fraud or scam | 5,255 |
| Credit card | Other features, terms, or problems | 4,722 |
| Credit card | Getting a credit card | 4,482 |
| Credit card | Fees or interest | 4,158 |
