import json
import os
from typing import Dict, Any, Optional, List

RECIPE_FILE = "data/recipes.json"

def _ensure_dir():
    d = os.path.dirname(RECIPE_FILE)
    if d:
        os.makedirs(d, exist_ok=True)

def load_recipes() -> Dict[str, Dict[str, Any]]:
    if not os.path.exists(RECIPE_FILE):
        return {}
    try:
        with open(RECIPE_FILE, "r", encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}

def save_recipes(data: Dict[str, Dict[str, Any]]) -> None:
    _ensure_dir()
    with open(RECIPE_FILE, "w", encoding="utf-8") as f:
        json.dump(data or {}, f, indent=2, ensure_ascii=False)

def add_recipe(meal_name: str, ingredients: Dict[str, Any], steps: List[str], cook_time: int = 0, notes: str = "") -> None:
    data = load_recipes()
    key = meal_name.strip().lower()
    data[key] = {
        "name": meal_name,
        "ingredients": ingredients or {},
        "steps": steps or [],
        "cook_time": int(cook_time or 0),
        "notes": notes or ""
    }
    save_recipes(data)

def get_recipe(meal_name: str) -> Optional[Dict[str, Any]]:
    if not meal_name:
        return None
    data = load_recipes()
    return data.get(meal_name.strip().lower())

def list_recipes() -> List[str]:
    data = load_recipes()
    return [v.get("name", k) for k, v in data.items()]