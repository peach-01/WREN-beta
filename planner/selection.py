import random
from typing import Dict, Any, List
from banks.meal_bank import MEAL_BANK
from meal_classes import BreakfastMeal, DishMeal, SnackMeal
from planner.rating_engine import get_average_rating
from planner.profiles import load_goals
from banks.stock_mgmt import load_inventory

def _to_number_mult(v):
    """Normalize a component multiplier: accept int/float/"1", "2 x cup", {"serving":1}, etc."""
    if isinstance(v, (int, float)):
            return float(v)
    if isinstance(v, dict):
        try:
            return float(v.get("serving", v.get("amount", 1)))
        except Exception:
            return 1.0
    if isinstance(v, str):
        s = v.strip()
        # allow "1", "1.0", "2 x cup", "1 cup"
        if "x" in s:
            left = s.split("x", 1)[0].strip()
            try:
                return float(left)
            except Exception:
                pass
        try:
            return float(s.split()[0])
        except Exception:
            return 1.0
    return 1.0

def meal_from_bank_entry(entry:Dict[str, Any]):
    """Convert single MEAL_BANK entry into Meal"""
    name = entry.get("name") or entry.get("title") or "Unnamed Meal"
    typ = (entry.get("type") or "").lower()
    comps = entry.get("components") or {}
    goals = load_goals() or {}
    inv = load_inventory() or {}

    # if comps are flat -> wrap
    if comps and all(not isinstance(v, dict) for v in comps.values()):
        comps = {"main": {k: _to_number_mult(v) for k, v in comps.items()}}
    else:
        # ensure number multipliers
        for sec, val in list(comps.items()):
            if isinstance(val, dict):
                comps[sec] = {k: _to_number_mult(v) for k, v in val.items()}
        
    if typ == "breakfast" or entry.get("type") == "BreakfastMeal":
        # breakfast entries may provide name slots (protein, dairy, carb)
        main = comps.get("main", {})
        prot = entry.get("protein") or next(iter(main.keys()), "")
        carb = entry.get("carb") or (list(main.keys())[1] if len(main) > 1 else "")
        dairy = entry.get("dairy") or (list(main.keys())[2] if len(main) > 2 else "")
        choice1 = entry.get("choice1") or (list(main.keys())[3] if len(main) > 3 else "")
        choice2 = entry.get("choice2") or (list(main.keys())[4] if len(main) > 4 else "")

        bm = BreakfastMeal(protein=prot or "", dairy=dairy or "", carb=carb or "", choice1=choice1 or "", choice2=choice2 or "", name=name)
        #bm.balance(goals, inv)
        bm.items_override = {k: str(v) for k, v in (comps.get("main", {}) or {}).items()}
        return bm
    
    if typ == "snack":
        snack = SnackMeal(name=name, items={k: str(v) for k, v in comps.get("main", {}) or {}})
        #snack.balance(goals, inv)
        return snack

    # default dish
    return DishMeal(name=name, components=comps)

def _iter_bank_entries():
    """Yield meal entries from whichever bank shape exists (MEAL_BANK or FLAT_MEAL_BANK)."""
    if MEAL_BANK:
        if isinstance(MEAL_BANK, dict):
            for v in MEAL_BANK.values():
                yield v
        elif isinstance(MEAL_BANK, list):
            for v in MEAL_BANK:
                yield v
        else:
            for v in MEAL_BANK:
                yield v

def get_suggestions_for_meal(meal_type:str, n:int=4, inventory:dict=None) -> List:
    """Return a short list (3-4) of Meal objects for UI selection. Scores by global average rating (if available) + small randomness."""
    meal_type = (meal_type or "").lower()
    pool = []

    # prefer explicit type -> tags fallback
    for entry in _iter_bank_entries():
        try:
            typ = (entry.get("type") or "").lower()
            tags = [t.lower() for t in entry.get("tags", [])]
        except Exception:
            typ = ""
            tags = []
        if meal_type == typ or meal_type in tags:
            pool.append(entry)

    # fallback if no match
    if not pool:
        for entry in _iter_bank_entries():
            if meal_type in (str(entry.get("type") or "").lower()):
                pool.append(entry)
    # if still empty, fallback to everything (limited)
    if not pool:
        pool = list(_iter_bank_entries())[:200]    

    # dedupe by name & make Meal objs
    seen = set()
    candidates = []
    for entry in pool:
        m = meal_from_bank_entry(entry)
        name = getattr(m, "name", None) or ""
        if name in seen:
            continue
        seen.add(entry.get("name"))
        rating = get_average_rating(getattr(m, "id", m.name)) or 0.0
        score = rating + random.random() * 0.25
        candidates.append((score, m))

    candidates.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in candidates[:max(3, min(n, 4))]]