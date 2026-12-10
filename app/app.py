# app/app.py
import streamlit as st
import sys
import os

# Add the 'src' directory to the Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

st.set_page_config(
    page_title="Global LOB Microstructure Engine",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🌍 Global Limit Order Book & Microstructure Engine")
st.markdown("""
Welcome to the real-time liquidity radar. This tool aggregates live order book data 
across top-tier perpetual futures exchanges to reveal hidden walls, calculate 
Order Book Imbalance (OBI), and simulate market impact.
""")

st.info("👈 Use the sidebar to configure your target symbol and exchanges, then navigate to the pages above to explore the data.")