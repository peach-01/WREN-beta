import json
from datetime import datetime
import streamlit as st
from generator import generate_weekly_plan, finalize_week_plan, generate_suggestions, SLOTS
from utils.persistence import load_weekly_plan, save_weekly_plan
from banks.stock_mgmt import load_inventory
from interface.dashboard import (
    top_liked_foods, most_frequent_foods, macro_averages,
    rating_trends, meal_completion_rate, meal_streak_tracker
)
from planner.profiles import load_profiles, create_profile, add_allergy, load_goals
from planner.recipes import get_recipe
from grocery import compile_grocery_list
from meal_classes import DishMeal, BalancedMeal, get_component_info
from banks.components import COMPONENTS

# ---- HOME ----
def home_page():
    st.header("Today's Overview:")
    plan = st.session_state.get("plan") or load_weekly_plan()
    if not plan:
        st.warning("No plan found. Generate one under '⚙️ Meal Generation'.")
    else:
        day_idx = datetime.now().weekday()
        day = plan[day_idx] if len(plan) > day_idx else None
        if not day:
            st.info("No meals for today")
        else:
            days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            day_label = days[day_idx]
            st.subheader(f"📅 {day_label} - Today's Meals")
            # show each meal in day

            for slot_idx, meal in enumerate(day):
                if isinstance(meal, dict):
                    name = meal.get("name", "Meal")
                    st.markdown(f"### 🍽️ {name}")
                    ingredients = meal.get("ingredients") or {}
                    for k, v in ingredients.items():
                        st.write(f" - {k}: {v}")
                    continue

                # meal object
                card = {}
                try:
                    card = meal.why_card()
                except Exception:
                    card = {"avg_rating": None, "macro_score": None, "benefits": "", "tags": []}

                with st.expander(f"🍽️ {meal.name} - Rating: {card.get('avg_rating','N/A')}"):
                    st.write(card.get("benefits", ""))
                    #st.markdown(f"**Tags:** {', '.join(card.get('tags', []))}")
                    st.markdown("**Components:**")
                    for item, amount in (meal.get_ingredients() or {}).items():
                        try:
                            amt_str = str(amount)
                            if "x" in amt_str:
                                display_amt = amt_str
                            else:
                                display_amt = f"{float(amt_str)} x {COMPONENTS.get(item,{}).get('serving','serv')}"
                        except Exception:
                            display_amt = str(amount)
                        comp = COMPONENTS.get(item) or {}
                        serving_label = None
                        try:
                            info = get_component_info(item)
                            if isinstance(info, dict):
                                serving_label = info.get("serving")
                        except Exception:
                            serving_label = comp.get("serving")
                        if serving_label:
                            st.write(f" - {item.title()} - {display_amt}")
                        else:
                            st.write(f" - {item.title()} - {display_amt}")
                    macros = meal.get_macros() if hasattr(meal, "get_macros") else {}
                    st.write(f"**Totals:** {round(macros.get('protein', 0), 1)}g P | {round(macros.get('carbs', 0), 1)}g C | {round(macros.get('fats', 0), 1)}g F | {round(macros.get('calories', 0), 1)} kcal")
                    rec = get_recipe(meal.name)
                    if rec:
                        with st.expander("View Recipe"):
                            st.markdown(f"⏱️ **Cook Time:** {rec.get('cook_time', 0)} min")
                            st.markdown("**Ingredients:**")
                            for k, v in rec.get("ingredients", {}).items():
                                st.write(f" - {k}: {v}")
                            st.markdown("**Steps:**")
                            for s in rec.get("steps", []):
                                st.write(f" - {s}")
                            if rec.get("notes"):
                                st.info(f"💡 {rec['notes']}")

                    # check-off
                    unique_id = f"{day_label}_{slot_idx}_{getattr(meal, 'id', meal.name)[:8]}"
                    st.divider()
                    done = st.checkbox("✅ Mark as eaten", value=st.session_state.get("meal_progress", {}).get(unique_id, False), key=unique_id)
                    st.session_state.setdefault("meal_progress", {})[unique_id] = done

# ---- MEAL GENERATION ----
def meal_gen_page():
    st.header("Generate or Build Your Weekly Plan")
    collab = st.checkbox("Collaborative Mode", value=st.session_state.collaborative)
    st.session_state.collaborative = collab

    if st.button("Generate Weekly Plan"):
        if collab:
            with st.spinner("Preparing collaborative suggestions..."):
                suggestions = generate_suggestions(st.session_state.inventory, n_per_slot=4)
                st.session_state.pending_suggestions = suggestions
                st.session_state.selected_choices = {}
                st.session_state.collaborative = True
                st.session_state.current_day_idx = 0
                st.success("Suggestions ready — choose for each day then press Finalize.")
        else:
            with st.spinner("Auto-generating full weekly plan..."):
                plan, groceries = generate_weekly_plan(st.session_state.inventory, collaborative=False)
                if isinstance(plan, list):
                    st.session_state.plan = plan
                else:
                    st.session_state.plan = plan
            st.session_state.groceries = groceries
            save_weekly_plan(st.session_state.plan)
            st.success("Weekly plan generated.")

    # Collaborative UI (one day at a time)
    if st.session_state.get("collaborative", False):
        pending = st.session_state.get("pending_suggestions", {})
        if not pending:
            st.info("No pending suggestions - Click 'Generate Weekly Plan' to get new options.")
        else:
            day_idx = st.session_state.get("current_day_idx", 0)
            total_days = 7
            days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            st.subheader(f"🗓️ Day {day_idx + 1} - {days[day_idx]}")

            for meal_type, count in SLOTS:
                st.markdown(f"### {meal_type.title()}")
                for slot_idx in range(count):
                    slot_key = f"{day_idx}_{meal_type}_{slot_idx}"
                    candidates = pending.get(slot_key, []) or []
                    names = [c.name for c in candidates] or ["(no suggestions)"]
                    ui_key = f"sel_{slot_key}"
                    choice_name = st.selectbox(f"Choose {meal_type.capitalize()} - Day {day_idx+1}", names, key=ui_key)
                    if choice_name and choice_name != "(no suggestions)":
                        chosen = next((c for c in candidates if c.name == choice_name), None)
                        if chosen:
                            if isinstance(chosen, DishMeal) and meal_type in ("lunch", "dinner"):
                                goals = load_goals() or {}
                                chosen = BalancedMeal(chosen, goals)
                                try:
                                    chosen.balance(goals, meal_type, st.session_state.inventory)
                                    pass
                                except Exception:
                                    pass
                            st.session_state.selected_choices[slot_key] = chosen
                            st.markdown("**Preview**")
                            try:
                                st.code(chosen.describe_full())
                            except Exception:
                                st.write(chosen.name)

            col1, col2 = st.columns(2)
            with col1:
                if st.button("Save Day & Next"):
                    st.session_state.current_day_idx = min(st.session_state.current_day_idx + 1, total_days - 1)
                    st.success("Day saved — move to next day.")
            with col2:
                if st.button("Finalize Plan Now"):
                    sel = st.session_state.get("selected_choices", {})
                    plan, groceries = finalize_week_plan(st.session_state.inventory, selected_choices=sel, collaborative=True)
                    st.session_state.plan = plan
                    st.session_state.groceries = groceries
                    save_weekly_plan(plan)
                    st.session_state.pending_suggestions = {}
                    st.session_state.selected_choices = {}
                    st.session_state.collaborative = False
                    st.success("Weekly plan finalized and saved.")

# ---- GROCERY LIST ----
def grocery_page():
    st.header("🛒 Grocery Planner")

    plan = st.session_state.get("plan") or load_weekly_plan()
    inventory = st.session_state.get("inventory") or load_inventory()

    # Inventory editor
    with st.expander("Inventory"):
        inv_items = sorted(list(inventory.keys()))
        col_a, col_b = st.columns([3,1])
        with col_a:
            # show editable key/value rows
            new_inv = {}
            for item in inv_items:
                amt = inventory.get(item, 0)
                new_amt = st.number_input(f"{item.title()} (in stock)", value=float(amt or 0), key=f"inv_{item}", step=1.0)
                new_inv[item] = float(new_amt or 0)
            # allow adding a new item
            new_name = st.text_input("Add new inventory item (name)", key="inv_new_name")
            new_amt = st.number_input("Amount", value=1.0, key="inv_new_amount", step=1.0)
            if new_name:
                new_inv[new_name.strip()] = float(new_amt or 1.0)
        with col_b:
            if st.button("Save Inventory"):
                merged = dict(inventory)
                merged.update(new_inv)
                from banks.stock_mgmt import save_inventory
                save_inventory(merged)
                st.session_state.inventory = merged
                st.success("Inventory saved")
    
    with st.expander("Grocery List"):
        if not plan:
            st.warning("No plan found. Generate a plan to compute groceries.")
        else:
            groceries = compile_grocery_list(plan, st.session_state.get("inventory", inventory))
            if not groceries:
                st.success("You're fully stocked for the week! 🎉")
            else:
                st.subheader("Items needed this week")
                for item, qty in sorted(groceries.items()):
                    have = st.session_state.get("inventory", inventory).get(item, 0)
                    emoji = "✅" if have >= qty else "🛍️"
                    st.write(f"{emoji} **{item.title()}** — Need {qty} (In stock: {have})")
                st.download_button(
                    "📄 Download Grocery List (JSON)",
                    data=json.dumps(groceries, indent=2),
                    file_name="grocery_list.json",
                    mime="application/json"
                )

# --- Weekly Plan Page ---
def plan_page():
    st.header("This Week's Plan")
    plan = st.session_state.get("plan") or load_weekly_plan()
    if not plan:
        st.warning("No plan found. Generate one first.")
    else:
        days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
        for i, day in enumerate(plan):
            with st.expander(f"📅 {days[i]}"):
                for meal in day:
                    if isinstance(meal, dict):
                        st.markdown(f"**{meal.get('name', 'Meal')}")
                    card = {}
                    try:
                        card = meal.why_card()
                    except Exception:
                        card = {"avg_rating": None, "benefits": "", "tags": []}
                    st.markdown(f"**{meal.name}**  -  {card.get('avg_rating','N/A')}/5 ⭐")
                    st.write(card.get("benefits",""))
                    rec = get_recipe(meal.name)
                    if rec:
                        with st.expander("View Recipe"):
                            st.markdown(f"**Cook Time:**\t{rec.get('cook_time',0)} min")
                            st.markdown(f"**Note:**\t{rec.get("notes","")}")
                            st.markdown("**Ingredients:**")
                            
                            for item, amount in (rec.get("ingredients", {}) or {}).items():
                                try:
                                    amt_str = str(amount)
                                    if "x" in amt_str:
                                        display_amt = amt_str
                                    else:
                                        display_amt = f"{float(amt_str)} x {COMPONENTS.get(item,{}).get('serving','serv')}"
                                except Exception:
                                    display_amt = str(amount)
                                comp = COMPONENTS.get(item) or {}
                                serving_label = None
                                try:
                                    info = get_component_info(item)
                                    if isinstance(info, dict):
                                        serving_label = info.get("serving")
                                except Exception:
                                    serving_label = comp.get("serving")
                                if serving_label:
                                    st.write(f" - {item.title()} - {display_amt}")
                                else:
                                    st.write(f" - {item.title()} - {display_amt}")
                            
                            st.markdown("**Steps:**")
                            for s in rec.get("steps",[]):
                                st.write(f" - {s}")

                    # rating UI
                    with st.expander(f"Give a Rating"):
                        user_rating = st.number_input(f"Rate '{meal.name}' (0-5)", min_value=5.0, step=0.5, key=f"rate_{i}_{meal.id[:6]}")
                        if st.button(f"Save Rating for {meal.name}", key=f"save_rate_{i}_{meal.id[:6]}"):
                            try:
                                from planner.rating_engine import record_user_rating
                                record_user_rating(getattr(meal, "id", meal.name), user_rating)
                                st.success("Rating saved.")
                            except Exception:
                                st.error("Failed to save rating.")
                    st.divider()

# --- Analytics Dashboard ---
def analytics_dash():
    st.header("Progress Analytics")
    period = st.selectbox("Time Range", ["week","month","year","all"], index=0)
    days_map = {"week":7,"month":30,"year":365, "all":9999}
    days = days_map.get(period, 7)
    adh = macro_averages(days)
    st.metric("Macro Adeherence", f"{adh.get('average',0)}/5", help="Average meal-to-goal alignment")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Top Liked Meals")
        for f in top_liked_foods(5):
            st.write(f"⭐ {f.get('meal_name', f.get('meal_id',''))} - {f.get('avg_rating')}/5 ")
    with col2:
        st.subheader("Most Frequent Meals")
        for f in most_frequent_foods(days):
            st.write(f" - {f['meal_name']} ({f['count']}x)")

    st.divider()
    #st.subheader("Macro Averages")
    #st.json(macro_averages(days))
    trends = rating_trends(days)
    st.metric("Rating Trend", f"{trends.get('average',0)}/5", trends.get("trend",""))
    comp = meal_completion_rate()
    st.metric("Meals Completed", f"{comp.get('rate',0)}%", f"{comp.get('completed',0)}/{comp.get('total',0)} logged")
    streak = meal_streak_tracker()
    st.metric("Current Streak", f"{streak.get('streak',0)} days", f"Longest: {streak.get('longest',0)} days")


def profile_page():
    st.header("Profile Management")

    data = load_profiles()
    profiles = data.get("profiles", {})
    active = data.get("active_profile")

    if not profiles:
        st.info("No profiles found. Create your first one below.")
    else:
        '''names = [p["name"] for p in profiles.values()]
        active_profile_name = profiles.get(active, {}).get("name", None)
        selected = st.selectbox("Select Profile", names, index=names.index(active_profile_name) if active_profile_name else 0)
        for pid, prof in profiles.items():
            if prof["name"] == selected:
                set_active_profile(pid)
                active = pid
                break'''
        
        prof = profiles[active]
        st.subheader(f"Active Profile:   {prof['name']}")
        #st.write("**Macros**:", prof["macros"])
        st.write("**Allergies**:", ", ".join(prof.get("allergies", [])) or "None")
        #st.write("**Personal Goals**:", ", ".join(prof.get("personal_goals", [])) or "None")

    st.divider()
    st.header("Update Profile")

    name = st.text_input("Name", value=prof["name"])
    weight = st.number_input("Current Weight (lbs)", min_value=70, max_value=400, value=prof["weight_lbs"])
    goal = st.number_input("Goal Change (lbs/week)", min_value=-3.0, max_value=3.0, value=prof["goal_change_lbs"], step=0.25)
    age = st.number_input(label="Age (years)", min_value=15, max_value=100, value=30, step=1)
    height = st.number_input(label="Height (in.)", min_value=45, max_value=110, value=65, step=1)
    gender = st.multiselect("Gender", options=["Male","Female","Other"],)
    activity = st.select_slider(label="Activity Level", value=prof["activity"], options=["Sedentary (little to no exercise)","Lightly Active (light exercise 1-3 days/week)","Moderately Active (moderate exercise 3-5 days/week)","Very Active (hard exercise 6-7 days/week)","Super Active (very hard exercise & physical job or 2x training)"])

    if st.button("Save Profile"):
        pid = create_profile(name=name, weight_lbs=weight, goal_change_lbs=goal, age=age, height=height, gender=gender, activity=activity)
        st.success(f"Profile '{name}' saved and active.")

    st.divider()
    if active:
        st.header("Update Preferences")
        allergen = st.text_input("Add Allergy")
        if st.button("Add Allergy") and allergen:
            add_allergy(active, allergen)
            st.success(f"Added allergy: {allergen}")