import random
from typing import Dict, List, Any, Tuple
from meal_classes import DishMeal, BalancedMeal, BreakfastMeal
from planner.selection import get_suggestions_for_meal
from utils.persistence import save_weekly_plan
from planner.rating_engine import auto_rate_macro_adherence
from planner.profiles import load_goals
from grocery import compile_grocery_list

SLOTS = [("breakfast", 1), ("lunch", 1), ("dinner", 1), ("snack", 3)]
DAYS = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],


def build_meal_for_type(meal_type: str, inventory: Dict[str, float] = None):
    """Pick one meal for meal_type using selection suggestions and wrap if needed."""
    inventory = inventory or {}
    goals = load_goals() or {}
    options = get_suggestions_for_meal(meal_type=meal_type, inventory=inventory, n=4)
    if not options:
        return None
    chosen = random.choice(options)
    # For lunch/dinner, wrap into BalancedMeal if DishMeal
    if isinstance(chosen, DishMeal) and meal_type in ("lunch", "dinner"):
        bm = BalancedMeal(chosen, goals)
        try:
            #bm.balance(goals, meal_type, inventory)
            pass
        except Exception:
            pass
        chosen = bm
    # auto rate macro adherence quietly
    try:
        auto_rate_macro_adherence(chosen)
    except Exception:
        pass
    return chosen

def generate_suggestions(inventory:Dict[str,float], n_per_slot=4) -> Dict[str,List]:
    """Returns a slot key for interactive selection of meals"""
    suggestions = {}
    for day_idx in range(7):
        for meal_type, count in SLOTS:
            for slot in range(count):
                key = f"{day_idx}_{meal_type}_{slot}"
                options = get_suggestions_for_meal(meal_type=meal_type, inventory=inventory, n=n_per_slot)
                suggestions[key] = options
    return suggestions

def finalize_week_plan(inventory:Dict[str,float], selected_choices:Dict[str,Any]=None, collaborative:bool=False) -> Tuple[List[List[Any]], Dict[str,float]]:
    """Turn selections into a concrete weekly plan, deduct inventory, return grocery list."""
    selected_choices = selected_choices or {}
    weekly_plan = []

    for day_idx in range(7):
        day_meals = []
        for meal_type, count in SLOTS:
            for slot in range(count):
                slot_key = f"{day_idx}_{meal_type}_{slot}"
                if slot_key in selected_choices:
                    meal = selected_choices.get(slot_key)
                else:
                    meal = build_meal_for_type(meal_type, inventory)
                # meal fallback
                if meal is None:
                    meal = BreakfastMeal("egg", "2% milk", "toast", "berries", "cheese") if meal_type == "breakfast" else DishMeal("Simple Meal", {"main": {"rice": 1}})
                day_meals.append(meal)
        weekly_plan.append(day_meals)

    # compute groceries
    groceries = compile_grocery_list(weekly_plan, inventory)
    # persist plan
    try:
        save_weekly_plan(weekly_plan)
    except Exception:
        pass

    return weekly_plan, groceries

def generate_weekly_plan(inventory:Dict[str,float], collaborative:bool=False, suggestion_selector=None):
    """Auto-generate a full 7-day plan (non-collaborative)"""
    weekly_plan = []
    for _ in range(7):
        day_meals = []
        for meal_type, count in SLOTS:
            for _ in range(count):
                meal = build_meal_for_type(meal_type, inventory)
                if meal is None:
                    meal = BreakfastMeal("egg", "2% milk", "toast", "berries", "cheese") if meal_type == "breakfast" else DishMeal("Simple Meal", {"main": {"rice": 1}})
                day_meals.append(meal)
        weekly_plan.append(day_meals)
    groceries = compile_grocery_list(weekly_plan, inventory)
    try:
        save_weekly_plan(weekly_plan)
    except Exception:
        pass
    return weekly_plan, groceries