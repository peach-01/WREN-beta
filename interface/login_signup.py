import streamlit as st
from planner.profiles import set_active_profile
from utils import auth
from planner import profiles

def login_signup_screen():
    mode = st.radio("Choose an option", ["Login", "Sign Up"], horizontal=True)

    if mode == "Sign Up":
        name = st.text_input("Name")
        weight = st.number_input("Current Weight (lbs)", min_value=70, max_value=400, value=150)
        goal = st.number_input("Goal Change (lbs/week)", min_value=-3.0, max_value=3.0, value=0.0, step=0.25)
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")

        if st.button("Create Account"):
            success, msg = auth.signup(name, email, password, weight, goal, profiles)
            if success:
                st.success(msg)
                st.session_state["authenticated"] = True
                st.session_state["active_profile_id"] = auth.get_profile_id(email)
                set_active_profile(st.session_state["active_profile_id"])
            else:
                st.error(msg)

    elif mode == "Login":
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
    
        if st.button("Login"):
            success, result = auth.login(email, password)
            if success:
                st.session_state["authenticated"] = True
                st.session_state["active_profile_id"] = result
                set_active_profile(result)
                st.success(f"Welcome back, {email}!")
            else:
                st.error(result)