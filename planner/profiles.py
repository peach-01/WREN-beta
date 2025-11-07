import json, os
from datetime import datetime
from typing import Dict, Optional

PROFILE_FILE = "data/user_profiles.json"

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

def create_profile(name:str, email:str, weight_lbs:float, goal_change_lbs:float=0.0) -> str:
    """ Create and add a profile. Simple macro calc based on weight: maintenance cals ~ weight * 14; adjust by goal_change_lbs * 100; protein ~ 0.8 g per lb; carbs ~ 45% kcal, fats ~ 25% kcal"""
    data = load_profiles()
    pid = name.strip().lower().replace(" ", "_")
    # ensure uniqueness
    i = 1
    base = pid
    while pid in data.get("profiles", {}):
        i += 1
        pid = f"{base}_{i}"

    maintenance_cals = float(weight_lbs) * 14.0
    goal_cals = maintenance_cals + (float(goal_change_lbs) * 100)
    protein_g = round(float(weight_lbs) * 0.8)
    carbs_g = round((goal_cals * 0.45) / 4.0)
    fats_g = round((goal_cals * 0.25) / 9.0)

    profile = {
        "name": name,
        "email": email,
        "created_at": datetime.now().isoformat(),
        "weight_lbs": weight_lbs,
        "goal_change_lbs": goal_change_lbs,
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