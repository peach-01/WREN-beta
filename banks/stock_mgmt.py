import json
import os
from typing import Dict

INVENTORY_FILE = "data/inventory.json"

def _ensure_dir():
    d = os.path.dirname(INVENTORY_FILE)
    if d:
        os.makedirs(d, exist_ok=True)

def load_inventory() -> Dict[str, float]:
    if not os.path.exists(INVENTORY_FILE):
        return {}
    try:
        with open(INVENTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return {}

def save_inventory(inventory: Dict[str, float]) -> None:
    _ensure_dir()
    with open(INVENTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(inventory or {}, f, indent=2)

def update_inventory(item: str, amount: float, inventory: Dict[str, float] = None) -> Dict[str, float]:
    """Add (or subtract) amount to the inventory for item."""
    inv = inventory if inventory is not None else load_inventory()
    try:
        cur = float(inv.get(item, 0) or 0)
    except Exception:
        cur = 0.0
    inv[item] = cur + float(amount or 0)
    if inventory is None:
        save_inventory(inv)
    return inv

def use_from_inventory(item: str, amount: float, inventory: Dict[str, float] = None) -> Dict[str, float]:
    """Consume amount from inventory (never goes below zero). Returns updated inventory dict."""
    inv = inventory if inventory is not None else load_inventory()
    try:
        cur = float(inv.get(item, 0) or 0)
    except Exception:
        cur = 0.0
    inv[item] = max(0.0, cur - float(amount or 0))
    if inventory is None:
        save_inventory(inv)
    return inv