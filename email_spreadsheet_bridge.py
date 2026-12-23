import os
import sqlite3
import streamlit.components.v1 as components

_COMPONENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "email_spreadsheet_component")
_component = components.declare_component("email_spreadsheet_new_tab", path=_COMPONENT_DIR)

def load_email_filter_selections(db_path):
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS email_filter_selections (site_key TEXT NOT NULL, email TEXT NOT NULL, updated_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(site_key,email))")
        rows = conn.execute("SELECT site_key,email FROM email_filter_selections ORDER BY site_key,email").fetchall()
    out = {}
    for site, email in rows:
        out.setdefault(site, []).append(email)
    return out

def save_email_filter_selections(db_path, selections):
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS email_filter_selections (site_key TEXT NOT NULL, email TEXT NOT NULL, updated_at TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(site_key,email))")
        conn.execute("DELETE FROM email_filter_selections")
        rows = [(str(site).strip().lower(), str(email).strip().lower()) for site, emails in (selections or {}).items() for email in (emails or []) if str(site).strip() and str(email).strip()]
        if rows:
            conn.executemany("INSERT OR IGNORE INTO email_filter_selections(site_key,email) VALUES(?,?)", rows)
        conn.commit()

def show_email_filter_new_tab(records, categories, selections, blocklist, key="email_filter_new_tab"):
    return _component(records=records or [], categories=categories or [], selections=selections or {}, blocklist=blocklist or [], key=key, default=None)
