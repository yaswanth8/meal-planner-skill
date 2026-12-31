# Changelog

## 1.3.0 (2026-12-31)
- **Swap a meal**: `swap` ranks your own recipes by what each adds to the list and what it saves.
- **Use first**: `use-first` lists fresh food by days left and warns when its meal comes too late.
- **Fixed**: **allergy checks missed real dangers**: a seafood allergy let salmon through, a nut allergy let peanuts through, and gluten missed barley, rye, malt and beer. Udon, lasagna, aioli, halloumi and calamari are known now, and butter beans are no longer called dairy. Leftovers are checked too.
- Shorter instructions; 4 back-test cases in `tests/test_backtest.py`, 1 new eval.

## 1.2.0 (2026-12-24)
- **Cook now**: `meals.py cook --have "eggs, rice, spinach"` ranks your own past meals by how little is missing, skipping allergens and meals you disliked.
- **Real prices**: `meals.py learn receipt.json` learns what you actually pay, and grocery estimates use it from then on.
- 2 new tests, 1 new eval.

## 1.1.0 (2026-12-10)
- **Fridge first**: the week's `on_hand` list (with optional `use_by`) is subtracted from the grocery list; `check` warns when on-hand food is unused or used after its use-by date.
- **Prep plan**: `meals.py prep` gives a shopping-day prep list (grains cooked once for several meals, chopping ahead, meat or fish to freeze) and night-before thaw reminders.
- **Favorites**: meals carry a `rating`; `meals.py ideas` brings back loved meals not cooked in 3 weeks and lists "not again" meals to leave out. Thumbs up/down on cooked meals in the dashboard.
- SKILL.md tightened; 3 new tests, 2 new evals.

## 1.0.0 (2026-12-03)
- `/meal-planner <wishes>`: plans a Monday-to-Sunday menu around who's eating, allergies, diet, dislikes, weeknight cooking time and a grocery budget, with planned leftover nights and ingredients shared across meals.
- One merged grocery list: amounts scaled and units converted, pantry items moved to "check you have", grouped by aisle, priced in whole packs with a note of how much stays in the pantry.
- Safety checks: allergens (including hidden ones like wheat in soy sauce or shrimp in curry paste), diets (vegetarian, vegan, pescatarian, halal, no beef or pork, gluten-free, dairy-free, low-carb), slow weeknight meals, perishables late in the week, budget.
- Private **Meal Planner** dashboard artifact: tonight's dinner, seven day cards with recipes, a grocery checklist by aisle and a budget meter.
- Cheapest store for the priciest lines, handing off to the price-watch skill when installed; never orders without a yes.
- Optional Saturday planning and daily dinner nudges.
- Scripts: `meals.py` (`new`, `check`, `list`), `check_update.py`; price table in `assets/prices.json`. Tests in `tests/`, evals in `evals/`.
