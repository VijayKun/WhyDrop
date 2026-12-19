"""ASGI entrypoint for a public, credential-free Streamlit preview."""
import os
import sqlite3
import warehouse as w

os.environ.setdefault("STREAMLIT_GLOBAL_DEVELOPMENT_MODE", "false")
os.environ.setdefault("STREAMLIT_SERVER_FILE_WATCHER_TYPE", "none")
os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
import streamlit as st

from streamlit import config
for name, value in {
    "theme.base": "light", "theme.primaryColor": "#087c73",
    "theme.backgroundColor": "#F6F8FC", "theme.textColor": "#172847",
    "theme.secondaryBackgroundColor": "#EAF1FC", "client.toolbarMode": "minimal",
    "server.maxUploadSize": 3,
}.items():
    config.set_option(name, value)
w.local = True
w.preview = True
w.db = sqlite3.connect(":memory:", check_same_thread=False)
w.default = w.upload((w.ROOT / "olist.csv").read_bytes(), True)
app = st.App(str(w.ROOT / "studio.py"))
