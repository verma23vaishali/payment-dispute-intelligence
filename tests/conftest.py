import pandas as pd
import pytest

from disputes import transform


@pytest.fixture(scope="session")
def spark():
    session = transform.get_spark()
    yield session
    session.stop()


@pytest.fixture
def docs():
    return pd.DataFrame({
        "complaint_id": ["1", "2", "3", "4"],
        "product": ["Credit card"] * 4,
        "issue": ["Purchase", "Purchase", "Fees", "Fees"],
        "company": ["A"] * 4,
        "date_received": pd.to_datetime(["2026-01-01"] * 4),
        "narrative": [
            "The merchant never delivered my laptop and the bank denied my chargeback",
            "My dispute about a refund for a broken phone was rejected",
            "I was charged a late fee although autopay was on",
            "The annual fee was charged twice this year",
        ],
    })
