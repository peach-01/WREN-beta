from typing import Dict, Any, Iterable
from math import isfinite
from banks.components import COMPONENTS

DEFAULT_MACRO_GOALS = {"protein": 85.0,"carbs": 250.0,"fats": 70.0,"calories": 2000}

def _parse_qty(q) -> float:
    """Robustly parse a quantity value which may be int/float/str/dict."""
    try:
        if isinstance(q, (int, float)):
            return float(q)
        if isinstance(q, str):
            s = q.strip()
            # support patterns like "2 x", "1 cup", "1.0"
            if "x" in s:
                s = s.split("x", 1)[0].strip()
            parts = s.split()
            if parts:
                return float(parts[0])
            return 1.0
        if isinstance(q, dict):
            return float(q.get("serving", q.get("amount", 1)))
    except Exception:
        return 1.0
    return 1.0

def calculate_meal_macros(ingredients: Dict[str, Any]) -> Dict[str, float]:
    totals = {"protein": 0.0, "carbs": 0.0, "fats": 0.0, "calories": 0.0}
    if not ingredients:
        return totals
    for name, qty in ingredients.items():
        qty_f = _parse_qty(qty)
        comp = COMPONENTS.get(name) or COMPONENTS.get(name.lower()) or {}
        macros = comp.get("macros", comp)
        try:
            totals["protein"] += float(macros.get("protein", macros.get("protein_g", 0))) * qty_f
            totals["carbs"] += float(macros.get("carbs", macros.get("carbohydrates", 0))) * qty_f
            totals["fats"] += float(macros.get("fats", macros.get("fat", 0))) * qty_f
            totals["calories"] += float(macros.get("calories", macros.get("cal", 0))) * qty_f
        except Exception:
            # safe fallback: try converting each macro individually
            for k in ("protein", "carbs", "fats", "calories"):
                try:
                    totals[k] += float(macros.get(k, 0)) * qty_f
                except Exception:
                    pass
    return totals

def calculate_meal_object_macros(meal) -> Dict[str, float]:
    """Accepts either a Meal object (with get_macros) or a serialized meal dict."""
    if meal is None:
        return {"protein": 0.0, "carbs": 0.0, "fats": 0.0, "calories": 0.0}
    if hasattr(meal, "get_macros") and callable(getattr(meal, "get_macros")):
        try:
            m = meal.get_macros() or {}
            return {k: float(m.get(k, 0.0) or 0.0) for k in ("protein", "carbs", "fats", "calories")}
        except Exception:
            pass
    if isinstance(meal, dict):
        # support 'ingredients', 'components', or 'get_ingredients'
        if meal.get("ingredients"):
            return calculate_meal_macros(meal.get("ingredients", {}))
        comps = meal.get("components", {}) or {}
        flat = {}
        if comps and all(not isinstance(v, dict) for v in comps.values()):
            flat = comps
        else:
            for sec, val in comps.items():
                if isinstance(val, dict):
                    for k, v in val.items():
                        flat[k] = v
        if flat:
            return calculate_meal_macros(flat)
    # Fallback: try to call get_ingredients()
    if hasattr(meal, "get_ingredients") and callable(getattr(meal, "get_ingredients")):
        try:
            return calculate_meal_macros(meal.get_ingredients() or {})
        except Exception:
            pass
    return {"protein": 0.0, "carbs": 0.0, "fats": 0.0, "calories": 0.0}

def calculate_day_macros(day_meals: Iterable) -> Dict[str, float]:
    """Sum macros for all meals in a day (list of Meal objects or dicts)."""
    totals = {"protein": 0.0, "carbs": 0.0, "fats": 0.0, "calories": 0.0}
    for meal in (day_meals or []):
        macros = calculate_meal_object_macros(meal)
        for k in totals:
            totals[k] += float(macros.get(k, 0.0) or 0.0)
    return totals

def goal_adherence(macros: Dict[str, float], goals: Dict[str, float] = None) -> float:
    """Compute a percent adherence score (0-100) measuring how close `macros` are to `goals`."""
    goals = goals or DEFAULT_MACRO_GOALS
    if not macros:
        return 0.0
    diffs = []
    for k, g in goals.items():
        if not g or not isfinite(g):
            continue
        v = float(macros.get(k, 0.0) or 0.0)
        diffs.append(max(0.0, 1.0 - min(1.0, abs(v - g) / float(g))))
    if not diffs:
        return 0.0
    return round(sum(diffs) / len(diffs) * 100.0, 2)