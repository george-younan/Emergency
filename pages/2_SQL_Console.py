import pymysql
import streamlit as st

import db

st.title("SQL console")
st.warning("Statements run and commit immediately. There is no undo.")
sql = st.text_area("One SQL statement", height=180)
if st.button("Run") and sql.strip():
    try:
        rows, count = db.run(sql)
    except pymysql.MySQLError as error:
        st.error(error.args[-1])
    else:
        if rows:
            st.dataframe(rows)
        else:
            st.success(f"Done. Rows affected: {count}")
