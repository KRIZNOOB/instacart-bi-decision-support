import streamlit as st

from src.components import render_sidebar_nav
from src.pages.aisle_rules import render_aisle_rules_page
from src.pages.bi_phi import render_bi_phi_page
from src.pages.buy_it_again import render_buy_it_again_page
from src.styles import inject_global_styles

st.set_page_config(
    page_title="Instacart BI — Decision Support Layer",
    page_icon=":bar_chart:",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_global_styles()

if "active_page" not in st.session_state:
    st.session_state["active_page"] = "bi_phi"

with st.sidebar:
    chosen_page = render_sidebar_nav(st.session_state["active_page"])

if chosen_page != st.session_state["active_page"]:
    st.session_state["active_page"] = chosen_page
    st.rerun()

active = st.session_state["active_page"]
if active == "bi_phi":
    render_bi_phi_page()
elif active == "aisle_rules":
    render_aisle_rules_page()
elif active == "buy_it_again":
    render_buy_it_again_page()
