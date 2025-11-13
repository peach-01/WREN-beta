import json, os
from datetime import datetime
from typing import Dict, Optional

PROFILE_FILE = "data/user_profiles.json"
IN_TO_CM = 2.54
LB_TO_KG = 0.454

def load_profiles() -> Dict:
    if not os.path.exists(PROFILE_FILE):
        return {"profiles": {}, "active_profile": None}
    try:
        with open(PROFILE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {"profiles": {}, "active_profile": None}
    
def save_profiles(data:Dict) -> None:
    os.makedirs(os.path.dirname(PROFILE_FILE), exist_ok=True)
    with open(PROFILE_FILE, "w") as f:
        json.dump(data, f, indent=2)

def get_active_profile() -> Optional[Dict]:
    data = load_profiles()
    active = data.get("active_profile")
    if not active:
        return None
    return data.get("profiles", {}).get(active)

def set_active_profile(profile_id:str) -> None:
    data = load_profiles()
    if profile_id in data.get("profiles", {}):
        data["active_profile"] = profile_id
        save_profiles(data)

def create_profile(name:str, email:str, weight_lbs:float, height:float, gender:str, activity:str, age:float, goal_change_lbs:float=0.0) -> str:
    """ Create and add a profile. Simple macro calc based on weight: maintenance cals ~ weight * 14; adjust by goal_change_lbs * 100; protein ~ 0.8 g per lb; carbs ~ 45% kcal, fats ~ 25% kcal"""
    data = load_profiles()
    pid = name.strip().lower().replace(" ", "_")
    w_kg = weight_lbs * LB_TO_KG

    # ensure uniqueness
    i = 1
    base = pid
    while pid in data.get("profiles", {}):
        i += 1
        pid = f"{base}_{i}"

    if gender == "Female":
        bmr = round((w_kg * 10) + (6.25 * height * IN_TO_CM) - (5 * age) - 161)
    else:
        bmr = round((w_kg * 10) + (6.25 * height * IN_TO_CM) - (5 * age) + 5)

    if (activity == "Sedentary (little to no exercise)"):
        act_mult = 1.2
    elif (activity == "Lightly Active (light exercise 1-3 days/week)"):
        act_mult = 1.375
    elif (activity == "Moderately Active (moderate exercise 3-5 days/week)"):
        act_mult = 1.55
    elif (activity == "Very Active (hard exercise 6-7 days/week)"):
        act_mult = 1.725
    elif (activity == "Super Active (very hard exercise & physical job or 2x training)"):
        act_mult = 1.9
    else:
        act_mult = 1.5
    
    maintenance_cals = bmr * act_mult
    goal_cals = maintenance_cals + (float(goal_change_lbs) * 150)
    
    if act_mult >= 1.55:
        # protein @ about 30% of kcal intake
        protein_g = round((goal_cals * 0.30) / 4.0)
    else:
        protein_g = round(float(w_kg) * 1.5)
    
    carbs_g = round((goal_cals * 0.45) / 4.0)   # carbs @ 45% of kcal intake
    fats_g = round((goal_cals * 0.2) / 9.0)     # fats @ 20% of kcal intake (leaves 5% wiggle room)

    profile = {
        "name": name,
        "email": email,
        "created_at": datetime.now().isoformat(),
        "age": age,
        "gender": gender.lower(),
        "height": height,
        "weight_lbs": weight_lbs,
        "goal_change_lbs": goal_change_lbs,
        "activity_level": activity.lower(),
        "macros": {
            "calories": goal_cals,
            "protein": protein_g,
            "carbs": carbs_g,
            "fats": fats_g
        },
        "food_ratings": {},     # user-specified meal feedback scores
        "tendencies": {
            "sweet_cravings": False,
            "salty_cravings": False,
            "low_appetite_morning": False,
        },
        "allergies": [],
        "personal_goals": [],
        "last_checkin": datetime.now().isoformat()
    }
    data.setdefault("profiles", {})[pid] = profile
    # if no active profile, sets this one
    if not data.get("active_profile"):
        data["active_profile"] = pid
    save_profiles(data)
    return pid

def update_profile_macros(profile_id:str, macros:Dict) -> None:
    data = load_profiles()
    profiles = data.setdefault("profiles", {})
    if profile_id in profiles:
        profiles[profile_id]["macros"] = macros
        save_profiles(data)

def add_allergy(profile_id:str, allergen: str) -> None:
    data = load_profiles()
    profiles = data.setdefault("profiles", {})
    if profile_id in profiles:
        al = profiles[profile_id].setdefault("allergies", [])
        if allergen not in al:
            al.append(allergen)
            save_profiles(data)

def rate_in_profile(profile_id:str, meal_id:str, rating:float) -> None:
    data = load_profiles()
    profiles = data.setdefault("profiles", {})
    if profile_id in profiles:
        profiles[profile_id].setdefault("food_ratings", {})[meal_id] = rating
        save_profiles(data)


def load_goals():
    """Return macros for active profile or default fallback."""
    prof = get_active_profile()
    if not prof:
        return {"calories": 2000, "protein": 85, "carbs": 250, "fats": 80},
    return prof.get("macros", {"calories": 2000, "protein": 85, "carbs": 250, "fats": 80})