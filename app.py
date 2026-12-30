"""Streamlit partner portal. Run: streamlit run app.py"""
import pandas as pd
import streamlit as st

from core import connect, find_conflicts, register_deal, seed

st.set_page_config(page_title="Partner Portal", page_icon=":handshake:", layout="wide")
con = connect()
seed(con)

partner = st.sidebar.selectbox("Signed in as partner", ["SAP", "Accenture", "Capgemini", "Deloitte", "Infosys"])
st.title(":handshake: Partner Deal Registration")
st.caption("Register a deal, get instant conflict checks and protection, and track your pipeline.")

left, right = st.columns([1, 1.4])
with left:
    st.subheader("Register a deal")
    with st.form("reg", clear_on_submit=True):
        company = st.text_input("End-customer company")
        email = st.text_input("Customer contact email")
        value = st.number_input("Estimated deal value (USD)", min_value=0, step=10000, value=100000)
        if company:
            hits = find_conflicts(con, company)
            if hits:
                st.warning(f"Possible match: {hits[0]['company']}")
        submitted = st.form_submit_button("Submit registration")
    if submitted and company:
        status, msg = register_deal(con, partner, company, email, int(value))
        {"approved": st.success, "pending": st.info}.get(status, st.error)(f"**{status.upper()}** - {msg}")

with right:
    df = pd.read_sql("select partner, company, est_value_usd, registered_on, status, note from deals order by id desc", con)
    mine = df[df.partner == partner]
    c1, c2, c3 = st.columns(3)
    c1.metric("My registered deals", len(mine))
    c2.metric("My approved pipeline", f"${mine[mine.status == 'approved'].est_value_usd.sum():,.0f}")
    c3.metric("Awaiting review", int((mine.status == "pending").sum()))
    st.subheader("My deals")
    st.dataframe(mine.drop(columns="partner"), width="stretch", hide_index=True)
    st.subheader("Partner-sourced pipeline (internal view)")
    st.bar_chart(df[df.status == "approved"].groupby("partner").est_value_usd.sum())

