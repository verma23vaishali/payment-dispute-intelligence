"""Load modelling text from the dbt warehouse."""
import duckdb
import pandas as pd

from . import config


def load_complaints() -> pd.DataFrame:
    """One row per distinct complaint text, oldest first.

    Copy-paste complaints are common. Keeping one of each stops the same text from
    landing in both the training and test sets.
    """
    with duckdb.connect(str(config.WAREHOUSE), read_only=True) as con:
        return con.execute("""
            select complaint_id, date_received, product, issue, company, narrative
            from main.stg_complaints
            where narrative is not null
            qualify row_number() over (partition by text_hash
                                       order by date_received, complaint_id) = 1
            order by date_received, complaint_id
        """).df()
