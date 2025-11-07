from typing import Dict, Any, List
from planner.rating_engine import load_ratings
from utils.persistence import load_weekly_plan
from planner.profiles import load_profiles
from meal_classes import BaseMeal

PLAN_FILE = "data/weekly_plan.json"

def top_liked_foods(n:int=10) -> List[Dict[str,Any]]:
    """Return top-n meals by average rating"""
    ratings = load_ratings()
    scored = []
    for meal_id, entries in (ratings or {}).items():
        if isinstance(entries, list):
            avg = sum(entries) / len(entries) if entries else 0
            count = len(entries)
        elif isinstance(entries, dict) and "rating" in entries:
            avg = entries.get("rating", 0)
            count = 1
        else:
            try:
                avg = float(entries)
                count = 1
            except Exception:
                avg = 0
                count = 0
        scored.append({"meal_id": meal_id, "avg": avg, "count": count})
    scored.sort(key=lambda x: x["avg"], reverse=True)
    return scored[:n]

def most_frequent_foods(plan=None, days:int=None, n:int=10) -> List[Dict[str,Any]]:
    """Find the most common meal names in recent plans."""
    if isinstance(plan, int) and days is None:
        days = int(plan)
        plan = None

    if days is not None and isinstance(days, int):
        try:
            all_plans = _filter_recent_plans(days)
            plan = []
            for week in all_plans:
                if isinstance(week, list):
                    plan.extend(week)
        except Exception:
            plan = None

    if plan is None:
        try:
            plan = load_weekly_plan()
        except Exception:
            plan = []

    counts = {}
    for day in plan or []:
        if not isinstance(day, list):
            continue
        for m in day:
            if isinstance(m, dict):
                name = m.get("name") or m.get("type") or str(m)
            else:
                name = getattr(m, "name", str(m))
            counts[name] = counts.get(name, 0) + 1
    items = [{"meal_name": k, "count": v} for k, v in counts.items()]
    items.sort(key=lambda x: x["count"], reverse=True)
    return items[:n]

def _filter_recent_plans(days):
    plans = load_weekly_plan()
    # assumes 1 plan = 1 week, backwards
    if not plans: 
        return []
    weeks = max(1, days // 7)
    return plans[-weeks:] if len(plans) >= weeks else plans


def macro_averages(days:int=1) -> Dict[str,Any]:
    """Compute macro averages across all meals in a given range."""
    goals = {}

    try:
        profs = load_profiles()
        active = profs.get("active_profile")
        if active:
            goals = profs.get("profiles", {}).get(active, {}).get("macros", {}) or {}
    except Exception:
        goals = {}

    plan = load_weekly_plan()
    all_macros = {"calories":0,"protein":0,"carbs":0,"fats":0}
    count = 0
    for day in (plan or []):
        if not isinstance(day, list):
            continue
        for m in day:
            try:
                if isinstance(m, dict):
                    meal_obj = BaseMeal.from_dict(m)
                    macros = meal_obj.get_macros() if meal_obj else {}
                else :
                    macros = m.get_macros() if getattr(m, "get_macros", None) else {}
            except Exception:
                macros = {}
            if macros:
                for k in all_macros.keys():
                    all_macros[k] += macros.get(k, 0.0)
                count += 1
    avg = {}
    if count > 0:
        avg = {k: round(all_macros[k] / count, 1) for k in all_macros}
    pct = {}
    if goals:
        for k in ("protein", "carbs", "fats", "calories"):
            goal = goals.get(k, 0) or 0
            if goal:
                pct[k] = round((avg.get(k, 0) / goal) * 100, 1)
            else:
                pct[k] = None
    return {"average_macros": avg, "percent_of_goal":pct}

def rating_trends(days:int=60) -> Dict[str,Any]:
    """Lightweight trend analyzer on global rating history"""
    ratings = load_ratings()
    if not ratings:
        return {"average": 0, "trend": "No data"}
    avgs = []
    for k, v in (ratings or {}).items():
        if isinstance(v, list) and v:
            avgs.append(sum(v) / len(v))
        elif isinstance(v, dict) and "rating" in v:
            avgs.append(v.get("rating", 0))
    if not avgs:
        return {"average": 0, "trend": "No data"}
    mean_all = round(sum(avgs) / len(avgs), 2)

    recent = avgs[-min(len(avgs), 10):]
    if len(recent) > 2:
        trend = "↑ improving" if recent[-1] > recent[0] else "↓ declining"
    else:
        trend = "steady"
    return {"average": mean_all, "trend": trend}

# --- UI Helpers ---

def meal_completion_rate(session_state:dict=None) -> Dict[str,Any]:
    """Compute % of planned meals eaten"""
    if session_state is None:
        try:
            import streamlit as st
            session_state = st.session_state
        except Exception:
            session_state = {}
    
    data = session_state.get("meal_progress", {}) or {}
    total = len(data)
    done = sum(1 for v in data.values() if v)
    rate = round((done / total) * 100, 1) if total > 0 else 0
    return {"completed": done, "total": total, "rate": rate}

def meal_streak_tracker(session_state:dict=None) -> Dict[str,int]:
    """Compute current streak of fully completed days"""
    if session_state is None:
        try:
            import streamlit as st
            session_state = st.session_state
        except Exception:
            session_state = {}
    
    progress = session_state.get("meal_progress", {}) or {}
    day_done = {}
    for key, done in progress.items():
        if done:
            prefix = str(key).split("_")[0]
            day_done[prefix] = True
    days_order = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    streak = 0
    longest = 0
    for d in days_order:
        if day_done.get(d, False):
            streak += 1
            if streak > longest:
                longest = streak
        else:
            streak = 0
    return {"streak": streak, "longest": longest}