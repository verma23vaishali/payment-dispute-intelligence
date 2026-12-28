"""Streamlit demo: ask questions, classify a complaint, and explore trends.

Run with: streamlit run src/disputes/app.py
"""
import duckdb
import joblib
import streamlit as st

from disputes import config
from disputes.answer import answer
from disputes.search import load_index

st.set_page_config(page_title="Payment Dispute Intelligence", layout="wide")
st.title("Payment Dispute Intelligence")
if (config.DATA / "source.txt").read_text() != "CFPB":
    st.warning("Synthetic demo data. These complaints are invented.")
st.caption("Complaints are consumers' own accounts and have not been verified.")

index = st.cache_resource(load_index)()
model = st.cache_resource(lambda: joblib.load(config.ARTIFACTS / "issue_classifier.joblib"))()


@st.cache_data
def query(sql: str):
    with duckdb.connect(str(config.WAREHOUSE), read_only=True) as con:
        return con.execute(sql).df()


ask, classify, trends = st.tabs(["Ask", "Classify", "Trends"])
with ask:
    question = st.text_input("Question", "Why was my dispute with a merchant denied?")
    if question:
        result = answer(question, index)
        st.markdown(result["answer"].replace("$", "\\$"))
        if len(result["sources"]):
            st.dataframe(result["sources"][["complaint_id", "date_received", "company",
                                            "product", "issue"]], hide_index=True)
with classify:
    text = st.text_area("Paste a complaint")
    if text:
        st.write("Predicted issue:", model.predict([text])[0])
with trends:
    monthly = query("select month, product, sum(complaints)::int complaints "
                    "from main.mart_issue_trends group by all order by month")
    st.line_chart(monthly, x="month", y="complaints", color="product")
    st.dataframe(query("select * from main.mart_company_monthly "
                       "order by month desc, complaints desc limit 200"), hide_index=True)
