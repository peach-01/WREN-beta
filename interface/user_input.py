import json
import os
from typing import Dict, Any, List, Optional
from planner.recipes import add_recipe

CUSTOM_MEALS_FILE = "data/custom_meals.json"

def _ensure_dir():
    d = os.path.dirname(CUSTOM_MEALS_FILE)
    if d:
        os.makedirs(d, exist_ok=True)

def load_custom_meals() -> Dict[str, Dict[str, Any]]:
    if not os.path.exists(CUSTOM_MEALS_FILE):
        return {}
    try:
        with open(CUSTOM_MEALS_FILE, "r", encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}

def save_custom_meals(data: Dict[str, Dict[str, Any]]) -> None:
    _ensure_dir()
    with open(CUSTOM_MEALS_FILE, "w", encoding="utf-8") as f:
        json.dump(data or {}, f, indent=2, ensure_ascii=False)

def create_custom_meal_cli() -> None:
    """Interactive CLI to add a custom meal and optional recipe (works in terminal)."""
    print("\n🍳 Create Your Own Meal")
    name = input("Meal name: ").strip()
    if not name:
        print("Canceled.")
        return
    category = input("Type (breakfast/lunch/dinner/snack): ").strip().lower()
    try:
        protein_ = float(input("Protein (g): ").strip() or 0)
    except Exception:
        protein_ = 0.0
    try:
        carbs_ = float(input("Carbs (g): ").strip() or 0)
    except Exception:
        carbs_ = 0.0
    try:
        fats_ = float(input("Fats (g): ").strip() or 0)
    except Exception:
        fats_ = 0.0
    try:
        calories_ = float(input("Calories: ").strip() or 0)
    except Exception:
        calories_ = 0.0

    ingredients: Dict[str, Any] = {}
    print("\nEnter ingredients (type 'done' to finish):")
    while True:
        ing = input("Ingredient: ").strip()
        if not ing or ing.lower() == "done":
            break
        amt = input(f"Amount (e.g., '1', '1 x', '0.5'): ").strip()
        ingredients[ing] = amt or "1"

    has_recipe = input("Would you like to add a recipe now? (y/n): ").strip().lower()
    if has_recipe == "y":
        try:
            cook_time = int(input("Cook time (minutes): ").strip() or 0)
        except Exception:
            cook_time = 0
        steps: List[str] = []
        print("Enter recipe steps (type 'done' to finish):")
        while True:
            s = input("Step: ").strip()
            if not s or s.lower() == "done":
                break
            steps.append(s)
        notes = input("Notes (optional): ").strip()
        try:
            add_recipe(name, ingredients, steps, cook_time, notes)
        except Exception:
            pass

    data = load_custom_meals()
    key = name.strip().lower()
    data[key] = {
        "name": name,
        "category": category,
        "macros": {"protein": protein_, "carbs": carbs_, "fats": fats_, "calories": calories_},
        "ingredients": ingredients
    }
    save_custom_meals(data)
    print(f"\n✅ '{name}' added to your custom meal library!")

def list_custom_meals(category: Optional[str] = None) -> List[Dict[str, Any]]:
    meals = load_custom_meals()
    if category:
        return [v for v in meals.values() if v.get("category") == category]
    return list(meals.values())