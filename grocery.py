from collections import defaultdict
from typing import List, Dict, Any

EMOJI_MAP = {
    "egg": "🥚", "ham": "🥩", "cheese": "🧀", "milk": "🥛", "yogurt": "🍦",
    "cereal": "🥣", "strawberries": "🍓", "banana": "🍌", "pineapple": "🍍",
    "raisins": "🍇", "almonds": "🌰", "walnuts": "🌰", "trail mix": "🥜",
    "pretzels": "🥨", "bagel": "🥯", "cream cheese": "🧈", "rice": "🍚", "nut butter": "🥜",
}

def _parse_qty(q):
    try:
        if isinstance(q, (int, float)):
            return float(q)
        if isinstance(q, str):
            s = q.strip()
            if "x" in s:
                s = s.split("x", 1)[0].strip()
            try:
                return float(s.split()[0])
            except Exception:
                try:
                    return float(s)
                except Exception:
                    return 1.0
        if isinstance(q, dict):
            return float(q.get("serving", q.get("amount", 1)))
    except Exception:
        return 1.0
    return 1.0

# ___ Grocery List Compiler ___
def compile_grocery_list(weekly_plan: List[List[Any]], inventory: Dict[str, float] = None) -> Dict[str, float]:
    inventory = inventory or {}
    acc = defaultdict(float)

    # Count ingredients from the meal plan
    for day in weekly_plan:
        for meal in day:
            items = {}
            if isinstance(meal, dict):
                if meal.get("ingredients"):
                    items = meal.get("ingredients",{})
                else:
                    comps = meal.get("components",{}) or {}
                    if comps and all(not isinstance(v, dict) for v in comps.values()):
                        items = comps
                    else:
                        for sec, m in comps.items():
                            if isinstance(m, dict):
                                for k, v in m.items():
                                    items[k] = v
            else:
                try:
                    items = meal.get_ingredients() or {}
                except Exception:
                    items = {}

            for it, qty in items.items():
                acc[it] += _parse_qty(qty)

    # subtract inventory
    needed = {}
    for k, v in acc.items():
        have = float(inventory.get(k, 0) or 0)
        short = max(0.0, v - have)
        if short > 0:
            needed[k] = round(short, 2)
    return needed


def print_grocery_list(grocery_list:Dict[str,float]):
    if not grocery_list:
        print("\n🛒 Grocery List: All items available! 🎉")
        return
    print("\n🛒 Grocery List for the Week:")
    print("────────────────────────────")
    for item in sorted(grocery_list.keys()):
        emoji = EMOJI_MAP.get(item, "🛍️")
        print(f"  {emoji} {item} x{grocery_list[item]}")
    print("────────────────────────────")