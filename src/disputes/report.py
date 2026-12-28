"""Collect every measured result into reports/metrics.json and reports/results.md."""
import json

import duckdb

from . import config


def pct(x: float) -> str:
    return f"{x:.1%}"


def run() -> None:
    m = {name: json.loads((config.ARTIFACTS / f"{name}.json").read_text())
         for name in ("quality", "classifier", "index", "search")}
    m = {"data_source": (config.DATA / "source.txt").read_text(), **m}
    with duckdb.connect(str(config.WAREHOUSE), read_only=True) as con:
        first, last, companies = con.execute(
            "select min(date_received), max(date_received), count(distinct company_key) "
            "from main.fct_complaints").fetchone()
        issues = con.execute(
            "select product, issue, sum(complaints) n from main.mart_issue_trends "
            "group by all order by n desc, issue limit 8").fetchall()
    m["warehouse"] = {"first_date": str(first), "last_date": str(last), "companies": companies}
    q, c, s = m["quality"], m["classifier"], m["search"]
    sim, asked = s["similar_complaints"], s["questions"]
    lines = ["# Results", ""]
    if m["data_source"] != "CFPB":
        lines += ["> **Synthetic data.** These numbers only show that the code runs.", ""]
    lines += [
        f"Complaints received {first} to {last}.", "",
        "## Data", "", "| Measure | Value |", "|---|---|",
        f"| Rows read | {q['rows_read']:,} |",
        f"| Payment complaints | {q['rows_in_scope']:,} |",
        f"| Passed quality checks | {q['rows_passed']:,} |",
        f"| Quarantined | {q['rows_quarantined']:,} |",
        f"| Companies | {companies:,} |",
        f"| Distinct complaint texts indexed | {m['index']['complaints_indexed']:,} |", "",
        "## Issue classifier", "",
        (f"Tested on {c['test_rows']:,} later complaints ({c['test_period'][0]} to "
        f"{c['test_period'][1]}), across {c['issues_predicted']} issues."), "",
        "| Model | Accuracy | Macro F1 |", "|---|---|---|",
        (f"| Always guess the most common issue | {pct(c['baseline_most_common_issue']['accuracy'])}"
        f" | {c['baseline_most_common_issue']['macro_f1']:.3f} |"),
        f"| {c['chosen_model']} | {pct(c['test']['accuracy'])} | {c['test']['macro_f1']:.3f} |", "",
        "| Issue | F1 | Test complaints |", "|---|---|---|",
        *[f"| {k} | {v['f1']:.2f} | {v['complaints']:,} |" for k, v in
          sorted(c["f1_by_issue"].items(), key=lambda kv: -kv[1]["f1"])], "",
        "## Search", "",
        (f"Share of the top 5 results with the right issue, over {sim['queries']} complaints "
        f"and {asked['questions']} written questions."), "",
        "| Method | Similar complaints | Questions |", "|---|---|---|",
        *[f"| {label} | {pct(sim[key + '_precision_at_5'])} | "
          f"{pct(asked.get(key + '_precision_at_5', 0))} |"
          for label, key in (("Random guess", "random_guess"), ("Keyword (BM25)", "keyword"),
                             ("Vector", "vector"), ("Hybrid", "hybrid"))], "",
        "## Most common issues", "", "| Product | Issue | Complaints |", "|---|---|---|",
        *[f"| {p} | {i} | {int(n):,} |" for p, i, n in issues], ""]
    config.REPORTS.mkdir(exist_ok=True)
    (config.REPORTS / "metrics.json").write_text(json.dumps(m, indent=2) + "\n")
    (config.REPORTS / "results.md").write_text("\n".join(lines))
    print("\n".join(lines))
