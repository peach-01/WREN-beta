import uuid
import random
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from banks.components import COMPONENTS
from planner.rating_engine import macro_score, get_average_rating
from planner.profiles import load_goals
    
def _to_float(v):
    try:
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            # accepts "1", "1.0", "2 x cup", "1 cup"
            s = v.strip()
            if "x" in s:
                s = s.split("x", 1)[0].strip()
            try:
                return float(s.split()[0])
            except Exception:
                try:
                    return float(s)
                except Exception:
                    return 1.0
        if isinstance(v, dict):
            return float(v.get("serving", v.get("amount", 1)))
    except Exception:
        return 1.0
    return 1.0

def _flatten_components(components:Dict[str,Any]) -> Dict[str,float]:
    """Turn sectioned components into flat mapping ingredient -> multiplier (float)."""
    out = {}
    if not components:
        return out
    if all(not isinstance(val, dict) for val in components.values()):
        for k, v in components.items():
            out[k] = _to_float(v)
        return out
    
    for section, mapping in components.items():
        if isinstance(mapping, dict):
            for k, v in mapping.items():
                out[k] = _to_float(v)
        elif isinstance(mapping, list):
            for k in mapping:
                out[k] = out.get(k, 0) + 1.0
        else:
            out[str(mapping)] = out.get(str(mapping), 0) + 1.0
    return out

def _macros_from_flat(flat:Dict[str,float]) -> Dict[str,float]:
    totals = {"protein": 0.0, "carbs": 0.0, "fats": 0.0, "calories": 0.0}
    for item, mult in flat.items():
        info = COMPONENTS.get(item, {}) or {}
        macros = info.get("macros", {}) or {}
        try:
            m = float(mult)
        except Exception:
            m = 1.0
        for k in totals.keys():
            try:
                totals[k] += float(macros.get(k, 0.0)) * m
            except Exception:
                pass
    return totals

def get_component_info(name: str, servings: float = 1):
    """Retrieve nutrition and serving info for a given component."""
    item = COMPONENTS.get(name)
    if not item:
        return None
    return {
        "serving": f"{servings} x {item['serving'], ''}".strip(),
        "protein": item.get("protein",0) * servings,
        "carbs": item.get("carbs",0) * servings,
        "fats": item.get("fats",0) * servings,
        "calories": item.get("calories",0) * servings,
    }

def display_macros(components: Dict[str, Dict[str, float]]) -> str:
    """Display each component’s macro data and total macros."""
    total = {"protein": 0, "carbs": 0, "fats": 0, "calories": 0}
    lines = []
    for name, data in components.items():
        for k in total:
            total[k] += data.get(k, 0)
        lines.append(f"  • {name.title()} — {data.get('serving','')}, "
                     f"P: {round(data.get('protein',0),1)}g, C: {round(data.get('carbs',0),1)}g, "
                     f"F: {round(data.get('fats',0),1)}g, Cal: {round(data.get('calories',0),1)}")
    macro_summary = (f"  → TOTAL: {round(total['protein'],1)}g P, "
                     f"{round(total['carbs'],1)}g C, "
                     f"{round(total['fats'],1)}g F, "
                     f"{round(total['calories'],1)} kcal")
    return "\n".join(lines + [macro_summary])

def parse_serving_count(serving):
    try:
        return float(str(serving).split()[0])
    except Exception:
        return 1.0

# --- Base Meal Class ---

class BaseMeal:
    """Base for all meals. Provides id, serialization and ingredient access"""
    def __init__(self, name:str, components:Dict[str,any]=None, tags:List[str]=None, description:str=""):
        self.id = str(uuid.uuid4())[:8]
        self.name = name or "Unnamed Meal"
        self.components = components or {}
        self.tags = tags or {}
        self.description = description
        self._macro_cache = None

    def get_ingredients(self) -> Dict[str,Any]:
        """Return ingredient -> serving str or number"""
        flat = _flatten_components(self.components)
        return {k: str(v) if not isinstance(v, str) else v for k, v in flat.items()}

    def get_macros(self) -> Dict[str,float]:
        """Return macro totals using central helper (robust to legacy shapes)."""
        if self._macro_cache is not None:
            return self._macro_cache
        flat = _flatten_components(self.components)
        totals = _macros_from_flat(flat)
        self._macro_cache = totals
        return totals
    
    def describe_full(self) -> str:
        """Return a formatted string summary of meal name, components, and macros"""
        flat = _flatten_components(self.components)
        macros = self.get_macros()
        lines = [f"{self.name.upper()}"]
        if self.description:
            lines.append(self.description)
        for k, v in flat.items():
            lines.append(f"\n\t•   {k} — {v}")
        lines.append(f"\n\t→    {round(macros.get('protein',0),1)}g protein   |   {round(macros.get('carbs',0),1)}g carbs   |   {round(macros.get('fats',0),1)}g fats")
        return "\n".join(lines)
        
    def why_card(self, goals=None, profile=None):
        """Return dict with a concise explanation of why a meal was chosen, the macro adherence score, and positive benefits text"""
        rating = get_average_rating(self.it) or get_average_rating(self.name) or 0
        score = macro_score(self) if callable(macro_score) else None
        return {
            "name": self.name,
            "avg_rating": round(rating, 2) if rating is not None else None,
            "macro_score": round(score,2) if score is not None else None,
            "benefits": self.description or "",
            "tags": self.tags or [],
        }
    
    def to_dict(self):
        """Serialize meal for persistence"""
        return {
            "type": self.__class__.__name__, 
            "name": self.name, 
            "components": self.components,
            "tags": self.tags,
            "description": self.description,
        }
    
    @classmethod
    def from_dict(cls, d:Dict[str,Any]):
        """Restore Meal subclass from a dict"""
        t = d.get("type","")
        if t == "BreakfastMeal":
            return BreakfastMeal.from_serialized(d)
        if t == "SnackMeal":
            return SnackMeal.from_serialized(d)
        return DishMeal(d.get("name","Unnamed"), d.get("components",{}), tags=d.get("tags",[]))


# --- Meal Sublasses ---

@dataclass
class BreakfastMeal(BaseMeal):
    def __init__(self, protein:str="", dairy:str="", carb:str="", choice1:Optional[str]=None, choice2:Optional[str]=None, name:str=None):
        display_name = name or " + ".join([i for i in [protein, carb] if i]) or "Breakfast"
        comps = {"main": {}}
        for label in [protein, dairy, carb, choice1, choice2]:
            if label:
                comps["main"][label] = _to_float(1)
    
        super().__init__(display_name, comps, tags=["breakfast"])

        # keep slot preferences for UI
        self.protein = protein or ""
        self.dairy = dairy or ""
        self.carb = carb or ""
        self.choice1 = choice1 or ""
        self.choice2 = choice2 or ""

        # record adjustments
        self.adjustments = {}

    def get_ingredients(self):
        """Return 5-slot breakfast mapping (ensures keys exist when serializing)."""
        main = {}
        comps = getattr(self, "components", {}) or {}
        if isinstance(comps.get("main"), dict):
            main = {k: v for k, v in comps["main"].items()}
        # Ensure the five slots exist as names if present
        out = {}
        for k in [self.protein, self.dairy, self.carb, self.choice1, self.choice2]:
            if k:
                out[k] = str(main.get(k, 1))
        # Also include any other main components not in slots (fallback)
        for k, v in main.items():
            if k not in out:
                out[k] = str(v)
        return out

    def balance(self, goals: Dict[str, float] = None, inventory: Dict[str, float] = None):
        """Ensure breakfast has 5 slots and nudges macros toward target. Breakfast target share ~20% of daily goals."""
        goals = goals or load_goals() or {}
        if isinstance(goals, tuple) and len(goals) == 1:
            goals = goals[0]
        target = {}
        share = 0.20
        for k in ("calories","protein","carbs","fats"):
            target[k] = float(goals.get(k, 0) or 0) * share

        inv = inventory or {}
        main = self.components.setdefault("main", {})
        # ensure 5 distinct items
        req_slots = []
        for slot in [self.protein, self.dairy, self.carb, self.choice1, self.choice2]:
            if slot and slot.lower() != "none":
                req_slots.append(slot)
        # fallback to comps in COMPONENTS with 'breakfast' tag
        if len(req_slots) < 5:
            candidates = [name for name, info in COMPONENTS.items() if "breakfast" in (info.get("tags") or [])]
            # exclude already present comps
            for c in candidates:
                if c in req_slots:
                    continue
                req_slots.append(c)
                if len(req_slots) >=5:
                    break
        # ensure no more than 5 comps
        req_slots = req_slots[:5]

        # sync main map
        new_main = {}
        for item in req_slots:
            new_main[item] = main.get(item, 1)
        # keep extra items (but after)
        for item, val in main.items():
            if item not in new_main:
                new_main[item] = val
        self.components["main"] = {k: _to_float(v) for k, v in new_main.items()}

        # Nudge macros (compute & increase slightly if low)
        macros = self.get_macros()
        adjustments = {}
        # small increase cap per item (no more than +1 serving per item)
        for macro in ("protein","carbs","fats"):
            cur = macros.get(macro, 0)
            tgt = target.get(macro, 0)
            if tgt <= 0:
                continue
            if cur < 0.9 * tgt:
                # find main items that provide this macro, prefer ones already present
                candidates = sorted(
                    [(name, COMPONENTS.get(name, {}).get("macros", {}).get(macro, 0)) for name in self.components["main"].keys()],
                    key=lambda x: - (x[1] or 0)
                )
                increased = False
                for name, per_serv in candidates:
                    if not per_serv or per_serv <= 0:
                        continue
                    # try to add +1 serving limited by inventory
                    if inv.get(name, 0) > 0 or not inv:
                        prev = _to_float(self.components["main"].get(name, 1))
                        self.components["main"][name] = prev + 1
                        adjustments[macro] = adjustments.get(macro, []) + [f"increased {name} by 1"]
                        increased = True
                        break
                # if no present candidate, try to add a breakfast-suitable item that supplies the macro
                if not increased:
                    for name, info in COMPONENTS.items():
                        if macro in (info.get("macros") or {}) and ("breakfast" in (info.get("tags") or [])):
                            if inv.get(name, 0) > 0 or not inv:
                                self.components["main"].setdefault(name, 0)
                                self.components["main"][name] += 1
                                adjustments[macro] = adjustments.get(macro, []) + [f"added {name} x1"]
                                increased = True
                                break
        self.adjustments = adjustments
        # clear cache to recalc
        self._macro_cache = None
        self.adherence = {}
        new_mac = self.get_macros()
        for k in ("protein","carbs","fats","calories"):
            if target.get(k):
                self.adherence[k] = round((new_mac.get(k, 0) / (target[k] or 1)) * 100, 1)
        return self

    @classmethod
    def from_serialized(cls, d):
        ingredients = d.get("ingredients", {}) or d.get("components", {}) or {}
        main = {}
        if isinstance(ingredients, dict) and all(not isinstance(v, dict) for v in ingredients.values()):
            main = ingredients
        elif isinstance(ingredients, dict):
            main = (d.get("components") or {}).get("main", {})
        # heuristics for slots
        keys = list(main.keys())
        protein = keys[0] if len(keys) > 0 else ""
        carb = keys[1] if len(keys) > 1 else ""
        dairy = keys[2] if len(keys) > 2 else ""
        choice1 = keys[3] if len(keys) > 3 else ""
        choice2 = keys[4] if len(keys) > 4 else ""
        inst = cls(protein=protein, dairy=dairy, carb=carb, choice1=choice1, choice2=choice2, name=d.get("name"))
        inst.components = {"main": {k: _to_float(v) for k, v in main.items()}}
        return inst

class DishMeal(BaseMeal):
    def __init__(self, name:str, components:Dict[str,Any]=None, tags:List[str]=None, description:str=""):
        comps = components or {}
        if comps and all(not isinstance(v, dict) for v in comps.values()):
            comps = {"main": {k: v for k, v in comps.items()}}
        super().__init__(name or "Dish", comps, tags=tags or ["dish"], description=description)

    def from_serialized(cls, d:Dict[str,Any]):
        return cls(d.get("name","Dish"), d.get("components",{}), tags=d.get("tags",[]), description=d.get("description",""))


@dataclass
class BalancedMeal(DishMeal):
    def __init__(self, base_meal:DishMeal, goals:Dict[str,Any]=None):
        comps = dict(base_meal.components) if getattr(base_meal, "components", None) else {}
        name = f"{base_meal.name} (Balanced)"
        super().__init__(name, comps, tags=(base_meal.tags or []) + ["balanced"], description=base_meal.description)
        self.goals = goals or load_goals() or {}
        if isinstance(self.goals, tuple) and len(self.goals) == 1:
            self.goals = self.goals[0]
        self.adjustments = {}
    
    def balance(self, goals: Dict[str, float] = None, meal_type: str = None, inventory: Dict[str, float] = None):
        """Dynamically balance a meal’s macros according to user goals."""
        goals = goals or self.goals or load_goals() or {}
        if isinstance(goals, tuple) and len(goals) == 1:
            goals = goals[0]
        inv = inventory or {}

        # determine meal share base on type
        # breakfast 20%, lunch 30%, dinner 30%, snack combined 20% (each snack ~ 6.666%)
        share_map = {"breakfast": 0.20, "lunch": 0.25, "dinner": 0.25, "snack": 0.30}
        typ = (meal_type or "").lower()
        if not typ:
            for t in ("breakfast","lunch","dinner","snack"):
                if t in (self.tags or []):
                    typ = t
                    break
        if not typ:
            # fallback
            typ = "lunch"

        # per-meal share
        share = share_map.get(typ, 0.25)
        if typ == "snack":
            # assumes 3 snacks per day (each get 1/3 share)
            share = share_map["snack"] / 3.0

        # compute per-meal targets
        targets = {k: float(goals.get(k, 0) or 0) * share for k in ("calories","protein","carbs","fats")}
        flat = _flatten_components(self.components)
        cur_macros = _macros_from_flat(flat)

        def candidate_for_macro(macro, meal_tags=None, used=None, inventory=None, randomness=0.2):
            """quick helper: select best candidate component for macro that matches meal tags and inventory"""
            meal_tags = set([t.lower() for t in (meal_tags or [])])
            used = set(used or [])
            inventory = inventory or {}
            candidates = []

            for name, info in COMPONENTS.items():
                m = info.get("macros", {})
                val = float(m.get(macro, 0) or 0)
                if val <= 0 or name in used:
                    continue

                tags = set([t.lower() for t in info.get("tags", [])])
                overlap = len(meal_tags & tags)
                score = overlap * 3
                if inventory.get(name, 0) > 0:
                    score += 1
                
                score += random.uniform(0, randomness)
                candidates.append((score, val, name))

            random.shuffle(candidates)
            candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
            return [c[2] for c in candidates]
        
        added_new = 0
        adjustments = {}

        for macro in ("protein", "carbs", "fats"):
            tgt = targets.get(macro, 0)
            cur = cur_macros.get(macro, 0)
            if tgt <= 0:
                continue
            # within 85-115% -> ok
            lower = 0.85 * tgt
            upper = 1.15 * tgt

            if cur < lower:
                deficit = tgt - cur
                # try increasing servings of existing components that contribute most to macro
                candidates = sorted(
                    [(name, (COMPONENTS.get(name, {}).get("macros") or {}).get(macro, 0)) for name in flat.keys()],
                    key=lambda x: - (x[1] or 0)
                )
                increased = False
                for name, per_serv in candidates:
                    if not per_serv or per_serv <= 0:
                        continue
                    prev = _to_float(self.components.get("main", {}).get(name, flat.get(name, 1)))
                    # find conservative extra servings needed
                    needed = min(2, max(1, int(round(deficit / (per_serv or 1.0)))))
                    # check inventory
                    if inv and inv.get(name, 0) <= 0:
                        continue
                    self.components.setdefault("main", {})[name] = prev + needed
                    adjustments.setdefault("increased", []).append(f"{name} + {needed}")
                    increased = True
                    break

                # 2) if still not satisfied, add up to two new compatible items
                if not increased:
                    # add a new candidate that matches macro and meal type
                    pool = candidate_for_macro(macro, meal_tags=self.tags, used=flat.keys(), inventory=inv)
                    for cand in pool:
                        if added_new >= 2:
                            break
                        if cand in flat:
                            continue
                        if inv and inv.get(cand, 0) <= 0:
                            continue
                        self.components.setdefault("main", {})[cand] = 1
                        adjustments.setdefault("added", []).append(cand)
                        added_new += 1
                        flat = _flatten_components(self.components)
                        cur_macros = _macros_from_flat(flat)
                        if cur_macros.get(macro, 0) >= lower:
                            break

            elif cur > upper:
                # try to reduce an item contributing to this macro
                contributors = sorted(
                    [(name, (COMPONENTS.get(name, {}).get("macros") or {}).get(macro, 0)) for name in flat.keys()],
                    key=lambda x: - (x[1] or 0)
                )
                for name, per_serv in contributors:
                    for name, per_serv in contributors:
                        prev = _to_float(self.components.get("main", {}).get(name, flat.get(name, 1)))
                        if prev > 1:
                            self.components["main"][name] = max(1, prev - 1)
                            adjustments.setdefault("reduced", []).append(f"{name} -1")
                            break

        # Check calorie target. If low/high, try to add/remove neutral filler
        flat = _flatten_components(self.components)
        cur_macros = _macros_from_flat(flat)
        cur_cal = cur_macros.get("calories", 0)
        tgt_cal = targets.get("calories", 0)
        if tgt_cal and cur_cal < 0.90 * tgt_cal and added_new < 3:
            # add modest carb or fat
            pool = candidate_for_macro("carbs", meal_tags=self.tags, used=flat.keys(), inventory=inv) + candidate_for_macro("fats", meal_tags=self.tags, used=flat.keys(), inventory=inv)
            for cand in pool:
                if cand in flat:
                    continue
                if inv and inv.get(cand, 0) <= 0:
                    continue
                self.components.setdefault("main", {})[cand] = 1
                adjustments.setdefault("added", []).append(cand)
                added_new += 1
                break
        elif tgt_cal and cur_cal > 1.10 * tgt_cal:
            # try to reduce a carb by 1 serving
            contributors = sorted(
                [(name, (COMPONENTS.get(name, {}).get("macros") or {}).get("calories", 0)) for name in flat.keys()],
                key=lambda x: - (x[1] or 0)
            )
            for name, _ in contributors:
                if name in self.components.get("main", {}):
                    prev = _to_float(self.components.get("main", {}).get(name, flat.get(name, 1)))
                    if prev > 1:
                        self.components["main"][name] = max(1, prev - 1)
                        adjustments.setdefault("reduced", []).append(f"{name} -1")
                        break

        # finalize
        self.adjustments = adjustments
        self._macro_cache = None
        # compute adherence for % report
        new_macros = self.get_macros()
        adherence = {}
        for k in ("protein", "carbs", "fats", "calories"):
            t = targets.get(k, 0) or 1
            adherence[k] = round((new_macros.get(k, 0) / t) * 100, 1) if t else None
        self.adherence = adherence
        return self
    
    def describe_adjustments(self):
        if not getattr(self, "adjustments", None):
            return "No adjustments made."
        out = []
        for k, v in self.adjustments.items():
            out.append(f"{k}: {', '.join(v)}")
        if getattr(self, "adherence", None):
            out.append("Adherence: " + ", ".join(f"{k}={v}%" for k, v in self.adherence.items() if v is not None))
        return "\n".join(out)
    
@dataclass
class SnackMeal(BaseMeal):
    def __init__(self, name:str="Snack", items:Dict[str,Any]=None):
        comps = {}
        if items:
            if isinstance(items, dict):
                comps = {"main": items}
            elif isinstance(items, list):
                comps = {"main": {k: 1 for k in items}}
            else:
                comps = {"main": {str(items): 1}}
        super().__init__(name or "Snack", comps, tags=["snack"])

    def balance(self, goals: Dict[str, float] = None, inventory: Dict[str, float] = None):
        """Make a simple attempt to nudge a snack toward its per-snack share. This method is intentionally conservative: snacks are small and should not be changed drastically."""
        goals = goals or load_goals() or {}
        if isinstance(goals, tuple) and len(goals) == 1:
            goals = goals[0]
        inv = inventory or {}
        # each snack share (assume 3 snacks per day)
        share = 0.30 / 3.0
        target = {k: float(goals.get(k, 0) or 0) * share for k in ("calories","protein","carbs","fats")}
        flat = _flatten_components(self.components)
        cur_macros = _macros_from_flat(flat)
        adjustments = {}
        # if calories are very low, add a small calorie-dense snack (nuts, nut butter) matching snack tags
        if target.get("calories",0) and cur_macros.get("calories",0) < 0.9 * target["calories"]:
            # prefer snack-tagged components providing fats or carbs
            for name, info in COMPONENTS.items():
                tags = set([t.lower() for t in (info.get("tags") or [])])
                if "snack" in tags or "snackable" in tags or "nut" in tags:
                    if inv and inv.get(name,0) <= 0:
                        continue
                    self.components.setdefault("main", {})[name] = self.components.get("main", {}).get(name, 0) + 1
                    adjustments.setdefault("added", []).append(name)
                    break
        self.adjustments = adjustments
        self._macro_cache = None
        return self

    @classmethod
    def from_serialized(cls, d:Dict[str,Any]):
        return cls(d.get("name","Snack"), d.get("components",{}) or d.get("items",{}))