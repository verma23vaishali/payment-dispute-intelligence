"""PySpark step: raw CSV -> checked, cleaned Parquet, with bad rows set aside.

Every row that fails a rule goes to the quarantine folder with the reason attached,
so nothing disappears silently.
"""
import json

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from . import config

RENAME = {
    "Complaint ID": "complaint_id", "Date received": "date_received", "Product": "product",
    "Sub-product": "sub_product", "Issue": "issue", "Sub-issue": "sub_issue",
    "Consumer complaint narrative": "narrative", "Company": "company", "State": "state",
    "Submitted via": "submitted_via", "Date sent to company": "date_sent",
    "Company response to consumer": "company_response", "Timely response?": "timely_response",
}


def get_spark() -> SparkSession:
    return (
        SparkSession.builder.appName("payment-disputes").master("local[*]")
        .config("spark.driver.memory", "4g")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.ansi.enabled", "false")  # a bad date becomes null, then is quarantined
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )


def read_raw(spark: SparkSession, paths: list[str]) -> DataFrame:
    df = (spark.read.option("header", True).option("multiLine", True)
          .option("quote", '"').option("escape", '"').csv(paths))
    missing = set(RENAME) - set(df.columns)
    if missing:
        raise ValueError(f"Source columns missing: {sorted(missing)}")
    return df.select([F.col(f"`{old}`").alias(new) for old, new in RENAME.items()])


def clean(df: DataFrame) -> DataFrame:
    for name in RENAME.values():
        trimmed = F.trim(F.col(name))
        df = df.withColumn(name, F.when(trimmed != "", trimmed))
    for name in ("date_received", "date_sent"):
        df = df.withColumn(name, F.coalesce(F.to_date(name, "yyyy-MM-dd"),
                                            F.to_date(name, "MM/dd/yyyy")))
    # CFPB masks personal details as XXXX. Those masks carry no meaning, so drop them.
    text = F.regexp_replace("narrative", r"\{?\$?[X]{2,}[X/\s]*\}?", " ")
    text = F.trim(F.regexp_replace(text, r"\s+", " "))
    df = df.withColumn("narrative", F.when(text != "", text))
    letters = F.regexp_replace(F.lower("narrative"), r"[^a-z]+", " ")
    return df.withColumn("text_hash", F.sha2(letters, 256))  # finds copy-paste complaints


def check(df: DataFrame) -> DataFrame:
    """Add a `failures` array naming each rule a row breaks."""
    newest_first = Window.partitionBy("complaint_id").orderBy(F.col("date_sent").desc_nulls_last())
    df = df.withColumn("_copy", F.row_number().over(newest_first))
    rules = {
        "missing_complaint_id": F.col("complaint_id").isNull(),
        "invalid_date_received": F.col("date_received").isNull(),
        "missing_issue": F.col("issue").isNull(),
        "missing_company": F.col("company").isNull(),
        "sent_before_received": F.col("date_sent") < F.col("date_received"),
        "duplicate_complaint_id": F.col("complaint_id").isNotNull() & (F.col("_copy") > 1),
    }
    failures = F.array_compact(F.array(*[F.when(rule, F.lit(name)) for name, rule in rules.items()]))
    return df.withColumn("failures", failures).drop("_copy")


def run() -> dict:
    products = config.load_config()["products"]
    spark = get_spark()
    raw = read_raw(spark, sorted(str(p) for p in config.RAW.glob("*.csv")))
    raw_count = raw.count()
    in_scope = clean(raw).where(F.col("product").isin(products))
    checked = check(in_scope).cache()

    good = checked.where(F.size("failures") == 0).drop("failures")
    bad = checked.where(F.size("failures") > 0)
    (good.withColumn("month", F.date_format("date_received", "yyyy-MM"))
     .repartition("month").write.mode("overwrite").partitionBy("month").parquet(str(config.SILVER)))
    bad.write.mode("overwrite").parquet(str(config.QUARANTINE))

    reasons = bad.select(F.explode("failures").alias("rule")).groupBy("rule").count().collect()
    stats = {
        "rows_read": raw_count,
        "rows_in_scope": checked.count(),
        "rows_passed": good.count(),
        "rows_quarantined": bad.count(),
        "quarantine_reasons": {r["rule"]: r["count"] for r in reasons},
    }
    config.ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (config.ARTIFACTS / "quality.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))
    spark.stop()
    if stats["rows_passed"] == 0:
        raise ValueError("No rows passed the quality checks")
    return stats
