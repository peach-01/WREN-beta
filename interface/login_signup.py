import streamlit as st
from planner.profiles import set_active_profile
from utils import auth
from planner import profiles

def login_signup_screen():
    mode = st.radio("Choose an option", ["Login", "Sign Up"], horizontal=True)

    if mode == "Sign Up":
        name = st.text_input("Name")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        st.divider()
        age = st.number_input(label="Age (years)", min_value=15, max_value=100, value=30, step=1)
        weight = st.number_input(label="Current Weight (lbs)", min_value=70, max_value=400, value=150, step=5)
        goal = st.number_input(label="Goal Change (lbs/week)", min_value=-3.0, max_value=3.0, value=0.0, step=0.25)
        height = st.number_input(label="Height (in.)", min_value=45, max_value=110, value=65, step=1)
        gender = st.select_slider("Gender", options=["Male","Female","Other"])
        activity = st.select_slider(label="Activity Level", value="Lightly Active (light exercise 1-3 days/week)", options=["Sedentary (little to no exercise)","Lightly Active (light exercise 1-3 days/week)","Moderately Active (moderate exercise 3-5 days/week)","Very Active (hard exercise 6-7 days/week)","Super Active (very hard exercise & physical job or 2x training)"])
        st.divider()

        if st.button("Create Account"):
            success, msg = auth.signup(name=name, email=email, password=password, weight=weight, goal=goal, height=height, gender=gender, activity=activity, age=age, profiles_module=profiles)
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