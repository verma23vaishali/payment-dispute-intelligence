import csv

import pytest
from pyspark.sql import functions as F

from disputes import sample, transform


@pytest.fixture(scope="module")
def checked(spark, tmp_path_factory):
    path = tmp_path_factory.mktemp("raw") / "sample.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, sample.COLUMNS)
        writer.writeheader()
        writer.writerows(sample.make_rows(50))
    return transform.check(transform.clean(transform.read_raw(spark, [str(path)]))).cache()


def test_multiline_quoted_text_stays_one_row(checked):
    assert checked.count() == 55


@pytest.mark.parametrize("rule, expected", [
    ("duplicate_complaint_id", 1), ("invalid_date_received", 1),
    ("missing_issue", 1), ("sent_before_received", 1)])
def test_each_planted_problem_is_caught(checked, rule, expected):
    assert checked.where(F.array_contains("failures", rule)).count() == expected


def test_one_copy_of_a_duplicate_survives(checked):
    copies = checked.where("complaint_id = '1000000'")
    assert copies.count() == 2
    assert copies.where(F.size("failures") == 0).count() == 1


def test_masks_are_removed_but_words_stay(checked):
    text = checked.where("complaint_id = '1000005'").first()["narrative"]
    assert "XX" not in text
    assert "please help" in text


def test_missing_column_is_reported(spark, tmp_path):
    (tmp_path / "bad.csv").write_text("Product\nCredit card\n")
    with pytest.raises(ValueError, match="Complaint ID"):
        transform.read_raw(spark, [str(tmp_path / "bad.csv")])
