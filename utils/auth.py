import json, os, hashlib, uuid

USER_FILE = "data/users.json"

def load_users():
    """Load users safely from JSON."""
    if not os.path.exists(USER_FILE):
        return {}
    try:
        with open(USER_FILE, "r") as f:
            content = f.read().strip()
            if not content:
                return {}
            return json.loads(content)
    except Exception:
        return {}

def save_users(users):
    os.makedirs(os.path.dirname(USER_FILE), exist_ok=True)
    with open(USER_FILE, "w") as f:
        json.dump(users, f, indent=2)

def hash_password(password:str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def signup(name:str, email:str, password:str, weight:float, goal:float, height:float, gender:str, activity:str, age:float, profiles_module):
    """Register a new user and automatically create a profile."""
    users = load_users()
    if email in users:
        return False, "Email already exists."

    user_id = str(uuid.uuid4())
    profile_id = profiles_module.create_profile(name=name, email=email, weight_lbs=weight, goal_change_lbs=goal, height=height, gender=gender, activity=activity, age=age)
    users[email] = {
        "id": user_id,
        "password": hash_password(password),
        "profile_id": profile_id
    }
    save_users(users)
    return True, f"Account created for {email}."

def login(email: str, password: str):
    """Validate user credentials and return profile id if successful."""
    users = load_users()
    if email not in users:
        return False, "Account not found."
    stored_hash = users[email].get("password")
    if stored_hash != hash_password(password):
        return False, "Incorrect password."
    return True, users[email]["profile_id"]

def get_profile_id(email:str):
    users = load_users()
    if email in users:
        return users[email].get("profile_id")
    return None