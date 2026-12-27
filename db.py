"""All database access lives here."""
import pymysql
import streamlit as st


def connect():
    cfg = dict(st.secrets["mysql"])
    cfg["port"] = int(cfg["port"])
    return pymysql.connect(**cfg, charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor)


def run(sql, params=None):
    """Run one statement and commit. Returns (rows, affected_count)."""
    with connect() as conn, conn.cursor() as cur:
        count = cur.execute(sql, params)
        rows = list(cur.fetchall())
        conn.commit()
    return rows, count


def quote(name):
    return "`" + name.replace("`", "``") + "`"


def save(table, keys, rows, changes):
    """Apply st.data_editor changes in one transaction: all succeed or none do."""
    where = " AND ".join(f"{quote(k)} = %s" for k in keys)
    with connect() as conn, conn.cursor() as cur:
        try:
            for i in changes["deleted_rows"]:
                cur.execute(f"DELETE FROM {quote(table)} WHERE {where}", [rows[i][k] for k in keys])
            for i, edit in changes["edited_rows"].items():
                sets = ", ".join(f"{quote(c)} = %s" for c in edit)
                cur.execute(f"UPDATE {quote(table)} SET {sets} WHERE {where}",
                            [*edit.values(), *(rows[int(i)][k] for k in keys)])
            for new in changes["added_rows"]:
                new = {c: v for c, v in new.items() if v is not None and c != "_index"}
                if new:
                    cols = ", ".join(map(quote, new))
                    marks = ", ".join(["%s"] * len(new))
                    cur.execute(f"INSERT INTO {quote(table)} ({cols}) VALUES ({marks})", list(new.values()))
            conn.commit()
        except pymysql.MySQLError:
            conn.rollback()
            raise
