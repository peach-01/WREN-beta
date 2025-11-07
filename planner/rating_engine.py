from typing import Optional, Dict, Any
from planner.profiles import load_profiles, save_profiles, load_goals
from utils.persistence import load_ratings, save_ratings

def _load_global() -> Dict[str,Any]:
    return load_ratings() or {}

def _save_global(data:Dict[str,Any]):
    return save_ratings(data)

def record_user_rating(meal_id:str, rating:float) -> bool:
    """Store a rating both globally and inside the active user profile."""
    try:
        val = float(rating)
    except Exception:
        return False
    
    data = _load_global()
    data.setdefault(meal_id, [])
    if not isinstance(data[meal_id], list):
        try:
            data[meal_id] = float(data[meal_id])
        except Exception:
            data[meal_id] = []
    
    data[meal_id].append(val)
    _save_global(data)

    # record in active profile
    profiles = load_profiles()
    active = profiles.get("active_profile")
    if active and active in profiles.get("profiles",{}):
        profiles["profiles"][active].setdefault("food_ratings",{})[meal_id] = val
        save_profiles(profiles)
    return True

def get_average_rating(meal_id:str) -> Optional[float]:
    """Return average rating for meal_id or None if no ratings."""
    data = _load_global()
    arr = data.get(meal_id, [])
    if arr is None:
        return None
    if isinstance(arr, (int, float)):
        return float(arr)
    if isinstance(arr, list) and arr:
        nums = []
        for x in arr:
            try:
                nums.append(float(x))
            except Exception:
                continue
        if not nums:
            return None
        return round(sum(nums) / len(nums), 2)
    return None

def get_global_ratings_snapshot() -> Dict[str,Optional[float]]:
    """Return shallow summary"""
    data = _load_global()
    out = {}
    for k in data.keys():
        out[k] = get_average_rating(k)
    return out


# --- Macro Adherence Scoring ---
def macro_score(meal, goals:Optional[dict]=None) -> float:
    """Return 1-5 score for how close meal macros are to its goal share."""
    if goals is None:
        goals = load_goals() or {}

    if isinstance(goals, tuple) and len(goals) == 1:
        goals = goals[0]

    share = 1 / 6.0
    target = {}
    for k in ["calories","protein","carbs","fats"]:
        target[k] = float(goals.get(k,0) or 0) * share
    try:    
        m = meal.get_macros()
    except Exception:   # fallback to 0
        m = {"protein":0,"carbs":0,"fats":0,"calories":0}

    diffs = []
    for k, v in target.items():
        if v <= 0: 
            continue
        diffs.append(abs(m.get(k, 0) - v) / v)
    mean = sum(diffs) / len(diffs) if diffs else 0.0
    score = max(1.0, 5.0 - mean * 10)    # within 10% = 5, 30% = 2
    return round(score,2)

def auto_rate_macro_adherence(meal):
    """After generations, record internal rating for how well macros match goals"""
    try:
        score = float(macro_score(meal))
        mid = getattr(meal, "id", meal.name)
        try:
            record_user_rating(mid, score)
        except Exception: 
            pass
        return score
    except Exception:
        return None