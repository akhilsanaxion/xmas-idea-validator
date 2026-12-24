"""The settings. Locally they come from the .env file; on Streamlit Cloud from Secrets."""
import os

from dotenv import load_dotenv

load_dotenv()


def get(name, default=""):
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st

        return st.secrets.get(name, default)
    except Exception:
        return default


MODEL_KEY = get("MODEL_KEY")
SEARCH_KEY = get("SEARCH_KEY")
MODEL_URL = get("MODEL_URL", "https://api.deepseek.com")
MODEL_NAME = get("MODEL_NAME", "deepseek-chat")
