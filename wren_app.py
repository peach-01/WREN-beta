import streamlit as st
from utils.persistence import load_weekly_plan
from banks.stock_mgmt import load_inventory
from interface.login_signup import login_signup_screen
from interface.pages import home_page, meal_gen_page, grocery_page, plan_page, analytics_dash, profile_page

#st.set_page_config(page_title="W.R.E.N. Recovery Companion", layout="wide")
st.title("🕊️ W.R.E.N.")
st.divider()

# session defaults
if "inventory" not in st.session_state:
    st.session_state.inventory = load_inventory()
if "pending_suggestions" not in st.session_state:
    st.session_state.pending_suggestions = {}
if "selected_choices" not in st.session_state:
    st.session_state.selected_choices = {}
if "collaborative" not in st.session_state:
    st.session_state.collaborative = False
if "current_day_idx" not in st.session_state:
    st.session_state.current_day_idx = 0
if "plan" not in st.session_state:
    st.session_state.plan = load_weekly_plan() or []

if "authenticated" not in st.session_state or not st.session_state["authenticated"]:
    login_signup_screen()
else:
    # Sidebar Navigation
    page = st.sidebar.radio("Navigate", [
        "🏠 Home",
        "⚙️ Meal Generation",
        "📅 Weekly Plan",
        "💚 Progress Dashboard",
        "🛒 Grocery List",
        "👤 Profile",
    ])

    if page == "🏠 Home":
        home_page()
    elif page == "⚙️ Meal Generation":
        meal_gen_page()
    elif page == "🛒 Grocery List":
        grocery_page()
    elif page == "📅 Weekly Plan":
        plan_page()
    elif page == "💚 Progress Dashboard":
        analytics_dash()
    elif page == "👤 Profile":
        profile_page()

    st.sidebar.divider()
    if st.sidebar.button("Logout"):
        st.session_state.clear()
        st.rerun()