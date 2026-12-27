from datetime import timedelta
from decimal import Decimal

import pandas as pd
import pymysql
import streamlit as st

import db


def display(value):
    """Turn types the editor can't edit well into ones it can."""
    if isinstance(value, timedelta):  # MySQL TIME
        seconds = int(value.total_seconds())
        return f"{seconds // 3600:02}:{seconds % 3600 // 60:02}:{seconds % 60:02}"
    return float(value) if isinstance(value, Decimal) else value


st.title("Tables")
tables, _ = db.run("SELECT table_name AS name FROM information_schema.tables "
                   "WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE' ORDER BY 1")
table = st.selectbox("Table", [t["name"] for t in tables])
columns, _ = db.run("SELECT column_name AS name, column_type AS type, column_key AS ckey, extra AS extra "
                    "FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = %s "
                    "ORDER BY ordinal_position", [table])
names = [c["name"] for c in columns]
keys = [c["name"] for c in columns if c["ckey"] == "PRI"]
rows, _ = db.run(f"SELECT * FROM {db.quote(table)} ORDER BY {', '.join(map(db.quote, keys))}")

config = {}
for c in columns:
    if c["type"].startswith("enum("):
        config[c["name"]] = st.column_config.SelectboxColumn(options=c["type"][6:-2].split("','"))
    if "VIRTUAL GENERATED" in c["extra"] or "STORED GENERATED" in c["extra"]:
        config[c["name"]] = st.column_config.Column(disabled=True)

st.caption("Edit cells, add rows at the bottom, or select rows and delete them. Then save.")
version = st.session_state.get("version", 0)
key = f"editor-{table}-{version}"
frame = pd.DataFrame([{n: display(r[n]) for n in names} for r in rows], columns=names)
st.data_editor(frame, key=key, num_rows="dynamic", hide_index=True, column_config=config)

if st.button("Save changes", type="primary"):
    try:
        db.save(table, keys, rows, st.session_state[key])
    except pymysql.MySQLError as error:
        st.error(f"Nothing was saved: {error.args[-1]}")
    else:
        st.session_state.version = version + 1
        st.rerun()
