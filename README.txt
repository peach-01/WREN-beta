W.R.E.N. (Wellness Rectifying E_ Nutritionist) V1.0

Goal: Create a simple nutrition planner that can...
    - Take meal variety inputs
    - Compile weekly meal plans (6 meals/day)
    - Create grocery lists
    - Weigh the likability of the meals
    - Use meal ratings to impact occurances in plans
    - Emphasize variability and balance
    - Match components (2-3-2-1)
    - Provide recipes + how-to-makes
    - Keep track of tendencies
    - Offer choices and alternatives for meals (2-3)
    - Time sorted snack (e.g., cookies + milk @ night)

Later Versions:
    - Bring in more variety (searches internet for new recipe ideas based on liked foods)
    - Tracks & monitors calorie + water expenditure
    - Shapes meal plan to sustain expenditures
    - Provide direct accountability
    - Utilize TAGS (for components: "comfort", )

Structure:
    - separate food components 
        -> 5 dicts 
        -> carbs = {carb_ex: quantity (for a single component)}

    - combine components into meals + dishes 
        -> dict of dicts
        -> meal_ex = {c1:{carb}, c2:{carb}, p1:{protein}, f1:{fat}, f2:{fat}, g:{green}}

    - categorize meals
        -> list of dict of dicts
        -> lunch_opts = [meal_ex, ...]

        -> later: categorize by food area (e.g. mexican, asian, american, etc)
        -> use only 1-2 per category per week
        -> lunch_opts = {mex:{meal_ex, ...}, ...}

Smaller Details
    - no meals back to back
    - avoid repeating a meal in a week
    - look into cross-components that can be multiple at once