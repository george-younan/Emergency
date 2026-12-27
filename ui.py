"""Small helpers shared by the pages."""
import pymysql
import streamlit as st

import db


def rows(sql, params=None):
    return db.run(sql, params)[0]


def table(sql, params=None):
    data = rows(sql, params)
    if data:
        st.dataframe(data, hide_index=True)
    else:
        st.info("Nothing to show yet.")


def pick(label, sql, params=None, key=None):
    """Selectbox over a query returning (id, label). Returns the id, or None."""
    options = {r["id"]: r["label"] for r in rows(sql, params)}
    return st.selectbox(label, list(options), format_func=options.get, key=key or label)


def transaction(work, message="Saved."):
    """Run work(cursor) as one transaction, then refresh the page."""
    try:
        with db.connect() as conn, conn.cursor() as cur:
            work(cur)  # closing without commit rolls back
            conn.commit()
    except pymysql.MySQLError as error:
        st.error(f"Nothing was saved: {error.args[-1]}")
    else:
        st.session_state.flash = message
        st.rerun()


def execute(sql, params=None, message="Saved."):
    transaction(lambda cur: cur.execute(sql, params), message)


def title(text):
    st.title(text)
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))


PATIENTS = "SELECT patient_id id, CONCAT(name, ' (#', patient_id, ')') label FROM Patients ORDER BY name"
DOCTORS = ("SELECT doc_id id, CONCAT(name, ', ', specialty, ' (', shift, ')') label "
           "FROM Doctors ORDER BY name")


def profile(table_name):
    """The Doctors, Nurses or Patients row linked to the logged-in account."""
    found = rows(f"SELECT * FROM {table_name} WHERE user_id = %s", [st.session_state.get("user_id")])
    if not found:
        st.info("Your account isn't linked to a profile yet. Ask an admin to link it on the Staff page.")
        st.stop()
    return found[0]
