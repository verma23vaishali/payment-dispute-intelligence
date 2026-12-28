"""Make a small SYNTHETIC dataset, for tests and offline demos only.

These rows are invented. Results from them say nothing about real complaints.
"""
import csv
import random
from datetime import date, timedelta

from . import config

COLUMNS = [
    "Date received", "Product", "Sub-product", "Issue", "Sub-issue",
    "Consumer complaint narrative", "Company public response", "Company", "State", "ZIP code",
    "Tags", "Consumer consent provided?", "Submitted via", "Date sent to company",
    "Company response to consumer", "Timely response?", "Consumer disputed?", "Complaint ID",
]
TEMPLATES = {
    ("Credit card", "Problem with a purchase shown on your statement"): [
        "I disputed a charge of ${n} for a {item} that never arrived and the bank closed my dispute",
        "The merchant refused a refund for a {item} and my chargeback for ${n} was denied",
    ],
    ("Credit card", "Fees or interest"): [
        "I was charged a late fee of ${n} even though autopay was on for my {item} purchase",
        "My interest rate went up and I paid ${n} in interest on a {item}",
    ],
    ("Money transfer, virtual currency, or money service", "Fraud or scam"): [
        "A scammer convinced me to send ${n} for a {item} and the app will not return my money",
        "Someone pretending to be support stole ${n} from my wallet after I bought a {item}",
    ],
    ("Prepaid card", "Trouble using the card"): [
        "My prepaid card was declined at the store when buying a {item} with ${n} on it",
        "I cannot activate my gift card with ${n} and could not buy a {item}",
    ],
}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August"]
STORES = ["an online shop", "a market stall", "a big retailer", "a local store", "a website",
          "an auction", "a friend", "a travel site"]
ITEMS = ["laptop", "phone", "sofa", "jacket", "bicycle", "camera", "watch", "desk"]
RESPONSES = ["Closed with explanation", "Closed with monetary relief",
             "Closed with non-monetary relief"]


def make_rows(n: int = 1200, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        (product, issue), texts = rng.choice(list(TEMPLATES.items()))
        received = date(2026, 1, 1) + timedelta(days=rng.randrange(150))
        text = rng.choice(texts).format(n=rng.randrange(10, 9000), item=rng.choice(ITEMS))
        rows.append({
            **dict.fromkeys(COLUMNS, ""),
            "Date received": received.isoformat(),
            "Product": product,
            "Issue": issue,
            "Consumer complaint narrative": (
                f'{text}. This involved {rng.choice(STORES)} in {rng.choice(MONTHS)}. '
                f'Account XXXX XXXX, "order {i}",\nplease help.'),
            "Company": f"Example Bank {rng.randrange(1, 9)}",
            "State": rng.choice(["WA", "CA", "TX", "NY"]),
            "Submitted via": "Web",
            "Date sent to company": (received + timedelta(days=rng.randrange(4))).isoformat(),
            "Company response to consumer": rng.choice(RESPONSES),
            "Timely response?": "Yes" if rng.random() < 0.95 else "No",
            "Complaint ID": str(1_000_000 + i),
        })
    # Known problems, so the quality gate has something to catch.
    rows.append({**rows[0]})
    rows.append({**rows[1], "Complaint ID": "2000001", "Date received": "not a date"})
    rows.append({**rows[2], "Complaint ID": "2000002", "Issue": ""})
    rows.append({**rows[3], "Complaint ID": "2000003", "Date sent to company": "2020-01-01"})
    rows.append({**rows[4], "Complaint ID": "2000004", "Product": "Mortgage"})
    return rows


def run() -> None:
    config.RAW.mkdir(parents=True, exist_ok=True)
    with open(config.RAW / "synthetic.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, COLUMNS)
        writer.writeheader()
        writer.writerows(make_rows())
    (config.DATA / "source.txt").write_text("SYNTHETIC")
    print("Synthetic sample written")
