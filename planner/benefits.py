import re
from typing import Dict, Any, List
from banks.components import COMPONENTS

def _ingredients_from_meal(meal) -> List[str]:
    """Return a flat list of ingredient names from Meal object or dict."""
    if meal is None:
        return []
    if hasattr(meal, "get_ingredients") and callable(getattr(meal, "get_ingredients")):
        try:
            return list((meal.get_ingredients() or {}).keys())
        except Exception:
            pass
    if isinstance(meal, dict):
        if meal.get("ingredients"):
            return list((meal.get("ingredients") or {}).keys())
        comps = meal.get("components", {}) or {}
        flat = []
        if comps and all(not isinstance(v, dict) for v in comps.values()):
            flat = list(comps.keys())
        else:
            for sec, val in comps.items():
                if isinstance(val, dict):
                    flat.extend(list(val.keys()))
        return flat
    return []

def get_benefits(meal) -> Dict[str, Any]:
    """Return a small dict with 'tags' and 'benefit_text' for friendly UI display. This function is intentionally conservative and positive."""
    try:
        if hasattr(meal, "get_macros") and callable(getattr(meal, "get_macros")):
            macros = meal.get_macros() or {}
        else:
            # fallback to components-based calculation
            ingredients = _ingredients_from_meal(meal)
            macros = {}
            for ing in ingredients:
                comp = COMPONENTS.get(ing) or COMPONENTS.get(ing.lower()) or {}
                m = comp.get("macros") or comp
                for k in ("protein", "carbs", "fats", "calories"):
                    macros[k] = macros.get(k, 0.0) + float(m.get(k, 0) or 0)
    except Exception:
        macros = {"protein": 0, "carbs": 0, "fats": 0, "calories": 0}

    ingredients = [i.lower() for i in _ingredients_from_meal(meal)]
    tags = set()
    desc = []

    # Macro-based framing
    try:
        p = float(macros.get("protein", 0) or 0)
        c = float(macros.get("carbs", 0) or 0)
        f = float(macros.get("fats", 0) or 0)
    except Exception:
        p, c, f = 0.0, 0.0, 0.0

    if p >= 20:
        desc.append("Supports muscle repair and steady energy.")
        tags.add("protein-rich")
    elif p >= 10:
        desc.append("Provides gentle protein support.")
        tags.add("moderate-protein")

    if c >= 30:
        desc.append("Replenishes energy to keep you going.")
        tags.add("energizing")
    elif c >= 10:
        desc.append("Offers easily-digestible energy.")
        tags.add("balanced-carbs")

    if f >= 10:
        desc.append("Helps keep you feeling satisfied and supports nutrient absorption.")
        tags.add("satisfying-fats")

    # Ingredient-based framing (keywords)
    if any(re.search(r"(berry|apple|orange|grape|banana|melon|strawber)", ing) for ing in ingredients):
        desc.append("Rich in natural antioxidants and fiber.")
        tags.add("antioxidants")
    if any(re.search(r"(chicken|turkey|fish|salmon|tuna|shrimp|beef|pork|tofu|tempeh)", ing) for ing in ingredients):
        desc.append("Provides lean protein that supports strength and recovery.")
        tags.add("lean-protein")
    if any(re.search(r"(avocado|olive oil|nuts|almond|seed|walnut|chia|flax)", ing) for ing in ingredients):
        desc.append("Contains heart-supportive healthy fats.")
        tags.add("heart-healthy")
    if any(re.search(r"(rice|quinoa|oatmeal|oats|pasta|potato|bread|wrap|bagel)", ing) for ing in ingredients):
        desc.append("Supplies comforting carbohydrates for stable energy.")
        tags.add("comfort-carbs")
    if any(re.search(r"(vegetable|spinach|broccoli|carrot|pepper|onion|kale|lettuce)", ing) for ing in ingredients):
        desc.append("Adds vitamins, minerals, and fiber for vitality.")
        tags.add("nutrient-dense")
    if any(re.search(r"(chocolate|cookie|cake|ice cream|dessert|brownie)", ing) for ing in ingredients):
        desc.append("Includes foods that allow flexibility and enjoyment.")
        tags.add("joyful-food")

    # Fallback
    if not desc:
        desc.append("Provides energy and enjoyment as part of a balanced week.")

    # Polished sentence: join with semicolons and final period
    if len(desc) == 1:
        benefit_text = desc[0]
    else:
        benefit_text = "; ".join(d for d in desc[:-1]) + "; and " + desc[-1]

    return {"tags": list(tags), "benefit_text": benefit_text}