import json
import os
from typing import List, Dict, Any

WEEKLY_PLAN_FILE = "data/weekly_plan.json"
INVENTORY_FILE = "data/inventory.json"
PROFILES_FILE = "data/user_profiles.json"
RATINGS_FILE = "data/meal_ratings.json"

def _ensure_dir(path: str):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)

# --- Weekly plan persistence ---
def save_weekly_plan(plan: List[List[Any]]) -> None:
    _ensure_dir(WEEKLY_PLAN_FILE)
    serial = []
    for day in (plan or []):
        day_serial = []
        if isinstance(day, list):
            for m in day:
                if hasattr(m, "to_dict"):
                    day_serial.append(m.to_dict())
                elif isinstance(m, dict):
                    day_serial.append(m)
                else:
                    # fallback minimal record
                    day_serial.append({"type": "Meal", "name": getattr(m, "name", str(m)), "ingredients": {}})
        else:
            continue
        serial.append(day_serial)
    with open(WEEKLY_PLAN_FILE, "w") as f:
        json.dump(serial, f, indent=2)

def load_weekly_plan() -> List[List[Any]]:
    if not os.path.exists(WEEKLY_PLAN_FILE):
        return []
    try:
        with open(WEEKLY_PLAN_FILE, "r") as f:
            data = json.load(f)
    except Exception:
        return []
    plan = []
    from meal_classes import BaseMeal
    for day in (data or []):
        day_out = []
        if not isinstance(day, list):
            continue
        for m in day:
            if isinstance(m, dict) and BaseMeal and hasattr(BaseMeal, "from_dict"):
                try:
                    obj = BaseMeal.from_dict(m)
                    day_out.append(obj)
                    continue
                except Exception:
                    # fallback to raw dict
                    day_out.append(m)
                    continue
            else:
                day_out.append(m)
        plan.append(day_out)
    return plan

# --- Inventory persistence ---
def save_inventory(inventory: Dict[str, float]) -> None:
    _ensure_dir(INVENTORY_FILE)
    with open(INVENTORY_FILE, "w") as f:
        json.dump(inventory or {}, f, indent=2)

def load_inventory() -> Dict[str, float]:
    if not os.path.exists(INVENTORY_FILE):
        return {}
    try:
        with open(INVENTORY_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}
    
# --- Profiles passthrough for compatibility ---
def load_profiles() -> Dict:
    if not os.path.exists(PROFILES_FILE):
        return {"profiles": {}, "active_profile": None}
    try:
        with open(PROFILES_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {"profiles": {}, "active_profile": None}

def save_profiles(data: Dict) -> None:
    _ensure_dir(PROFILES_FILE)
    with open(PROFILES_FILE, "w") as f:
        json.dump(data or {}, f, indent=2)


# --- Ratings Persistence ---
def save_ratings(data:Dict[str,Any]):
    _ensure_dir(RATINGS_FILE)
    with open(RATINGS_FILE, "w") as f:
        json.dump(data or {}, f, indent=2)

def load_ratings() -> Dict[str, float]:
    if not os.path.exists(RATINGS_FILE):
        return {}
    try:
        with open(RATINGS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}