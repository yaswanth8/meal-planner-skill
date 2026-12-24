---
name: meal-planner
description: Plans a week of meals around the household's diet, allergies, cooking time, grocery budget and what's already in the fridge, turns it into one grocery list by aisle with a cost estimate that learns from their real receipts, a prep plan and thaw reminders, says what they can cook right now, remembers which meals they loved, and keeps it on a private Meal Planner dashboard. Finds the cheapest store for the priciest items. Use whenever the user wants a meal plan, weekly menu, dinner ideas, meal prep, a grocery list from meals or recipes, to use up food before it goes off, to eat cheaper, asks "what can I make with this" or "what's for dinner tonight", shares a grocery receipt to improve estimates, swaps or rates a meal, or asks where groceries are cheapest, even if they never say "meal planner". Not for a single recipe question, calorie counting or medical diets.
---

# Meal Planner

Version: 1.2.0 · Source and updates: https://github.com/yaswanth8/meal-planner-skill

Rules:
- **Allergies are hard rules.** Never put an allergen or diet-breaking food in a plan, not even "optional". Check hidden ones (soy sauce has wheat, pesto has nuts, fish sauce is fish, many curry pastes have shrimp). If allergies are unknown, ask once (section 2).
- **Cheap means low waste.** Use what's already in the fridge first, share ingredients across meals, cook once and eat twice, use perishables early.
- **Ask little.** At most one round of questions.

**Update check** (once per conversation): run `python3 scripts/check_update.py`, or without code fetch `https://raw.githubusercontent.com/yaswanth8/meal-planner-skill/main/meal-planner/VERSION`. If newer than the Version line, end with: "A newer Meal Planner (vX.Y.Z) is out: download https://github.com/yaswanth8/meal-planner-skill/raw/main/dist/meal-planner.zip and upload it again in Customize → Skills." Otherwise say nothing.

## 1. Pick the job (don't ask)

- **Plan** (default): "plan my meals", "dinners for the week", "meal prep". Sections 2-5.
- **Cook now**: "what can I make with eggs, rice and spinach?". With past weeks and code, `python3 scripts/meals.py cook weeks.json --have "eggs, rice, spinach" [--mins 30] --settings settings.json --md` ranks their own recipes by how little is missing and leaves out allergens and meals they disliked. Give 2 or 3, adding a new idea if few fit. It matches names, not amounts.
- **Use it up** over the week: plan around those items (section 3, step 1).
- **Grocery receipt**: "this is what I paid". Section 4, real prices.
- **Grocery list**: section 4 from the current plan or the recipes given.
- **Tonight / check-in / rate**: "what's for dinner", "we cooked the curry, loved it". Section 7.
- **Change**: "swap Thursday", "make it cheaper". Section 7, then re-run the list.
- **Cheapest store**: section 6.

Week = Monday to Sunday. Friday to Sunday means next week; mid-week covers the days left.

## 2. Ask only if you must

Load `meta/settings` (or earlier chat) first. Then one message, at most two questions, skipping any answered:
1. **Who's eating, and any allergies or foods to avoid?** Never skip while allergies are unknown. Save "none" so you never ask again.
2. **Rough grocery budget for the week?** Skip if given or they said "cheap".

Defaults, stated in one line: 2 people, dinners only, 5 cooked + 2 leftover nights, weeknights 40 min or less, basic pantry (salt, pepper, oil, sugar, flour). Optional extra line: "Anything in the fridge to use up?"

## 3. Build the plan

Read `references/planning.md` before the first plan in a conversation. Then:

1. **Start from what's on hand.** Food they mention having goes in the week's `on_hand` (`[{"item": "spinach", "qty": 2, "unit": "cup", "use_by": "2026-12-08"}]`); build early meals around anything that expires. Run `meals.py ideas weeks.json` on past weeks when there are any: bring back 1-2 **favorites** not cooked in 3 weeks, and never plan a meal rated "not again".
2. **Pick meals** that fit diet, allergies, dislikes and time. Vary protein and cuisine; repeat only as planned leftovers.
3. **Share ingredients**: most produce in two or more meals.
4. **Order by freshness**: fish, leafy greens, herbs, berries, mushrooms in the first 3 days.
5. **Write each meal** as a record (shape in section 5): ingredients with amounts, minutes, 3-6 short steps. Leftover nights use `leftover_of` and no ingredients.
6. **Check it**: `python3 scripts/meals.py check week.json`. Fix every `problems` item (allergen or diet clash); act on `warnings` (budget, slow weeknights, late perishables, on-hand food unused or used after its use-by). Without code, check every ingredient by hand.

Show the plan compactly:

```
Week of Dec 7 · 2 people · vegetarian, no peanuts · budget $90

Mon  Chickpea spinach curry with rice (30 min, makes 4) · uses your spinach
Tue  Leftover curry
Wed  Black bean tacos (20 min) · a favorite
Thu  Veggie fried rice (25 min, uses Monday's extra rice)
Fri  Mushroom & spinach pasta (25 min)
Sat  Shakshuka with crusty bread (30 min)
Sun  Leftover-anything bowl: clear the fridge

Groceries about $54 of your $90 (≈ $4.50 a serving); $8 saved by what you already have.
```

End with "Want changes, or shall I make the grocery list and save it?" unless they already asked for the list.

## 4. Grocery list and prep plan

`python3 scripts/meals.py list week.json --md` merges ingredients (scaled, units converted, leftovers skipped), subtracts `on_hand` amounts and pantry items ("Check you have" line), groups by aisle, and prices whole packs from `assets/prices.json` (rough US store-brand prices). The JSON form is what you save; `top` is the five priciest lines. Without code, merge by hand.

Show checkboxes by aisle, then one line: items, estimate vs budget, and how much is pantry stock that outlasts the week. Outside the US or with user prices, put `est` on each ingredient and say the total is their numbers.

**Real prices**: from a receipt, write `[{"item", "price", "qty", "pack": [12, "ea"]}]` (line total; `pack` when the size shows) and run `meals.py learn receipt.json --settings settings.json`. Save its `prices` in `meta/settings`; later lists use them instead of the table. Mention only prices that moved a lot.

Over budget: swap the costliest line (planning.md has swaps), re-run, say what changed in one line.

Then `python3 scripts/meals.py prep week.json --md` for a short **shopping-day prep plan**: grains to cook once for several meals, what to chop ahead, meat or fish for later in the week to freeze, and the night-before thaw reminders. Add it under the list in 3-6 lines; skip it when it says no prep is needed.

## 5. Save it

**A. Dashboard** (artifacts that can save data): find **Meal Planner** (list by title); if none, publish `assets/meal-planner.html` unchanged with `capabilities: {"db": {}, "user": {}}`, icon `recipe`. Write the week to `weeks/<ISO week>` (e.g. `weeks/2026-W50`):

```json
{"week": "2026-W50", "start": "2026-12-07", "end": "2026-12-13", "status": "active", "people": 2, "budget": 90,
 "currency": "USD", "diet": ["vegetarian"], "allergies": ["peanut"],
 "on_hand": [{"item": "spinach", "qty": 2, "unit": "cup", "use_by": "2026-12-08"}],
 "meals": [{"id": "m1", "day": "2026-12-07", "slot": "dinner", "name": "Chickpea spinach curry", "servings": 4, "mins": 30,
            "ingredients": [{"item": "chickpeas", "qty": 2, "unit": "can"}], "steps": ["..."], "cooked": false, "rating": null},
           {"id": "m2", "day": "2026-12-08", "slot": "dinner", "name": "Leftover curry", "leftover_of": "m1"}],
 "groceries": {"items": [{"item": "chickpeas", "amount": "2 cans", "aisle": "Canned & dry goods", "trip": 2.18, "bought": false}],
               "total": {"trip": 54.10, "used": 40.80, "lines": 19}},
 "prep": {"shopping_day": [], "night_before": []}, "updated": "2026-12-05T18:00:00Z"}
```

`groceries` is `meals.py list` JSON with `bought: false` per item; `prep` is `meals.py prep` JSON. `meals.py new --start DATE --settings settings.json` prints an empty week. `meta/settings`: `{"people", "diet", "allergies", "dislikes", "budget", "currency", "units", "cook_mins", "pantry", "prices", "stores", "zip", "tz"}`; save what the user tells you. Give the dashboard link in one line.

**B. No dashboard**: the plan and list are the record; add "Paste this back next time and I'll pick up from it."

**Schedule** (offer once, only with a scheduler): a weekend "plan next week" nudge, a "tonight's dinner" note, and the thaw reminders on their nights. See `references/scheduling.md`.

## 6. Cheapest store

Read `references/shopping.md`. Never price-check the whole list: take the `top` 3-5 lines, check them at the 2-3 stores the user can reach, recommend one store (a second only if it saves more than about $5). With **price-watch** installed, follow its search budget and use it to watch weekly staples. Never place an online order or book a slot without the user's live yes after seeing total, fees and slot.

## 7. Day to day

Load the current week (`weeks/<ISO week>` or the pasted plan).
- **"What's for dinner?"**: tonight's meal, steps and time, plus a heads-up if tomorrow needs thawing or soaking.
- **"We cooked X"**: `cooked: true`. If they say how it went, set `rating` (5 = loved, 4 liked, 2 meh, 1 not again). One line back.
- **Ate out / skipped**: mark it skipped, move its perishables into a later meal or Sunday's clear-the-fridge night, say which.
- **Swap**: one replacement using ingredients already on the list; re-run `check` and `list`; report only the list change ("drop salmon, add 1 lb chicken thighs, −$5.50"). After shopping, prefer swaps that need nothing new.
- **Dashboard ticks**: read `bought` and `rating` before answering. Read, change, write right away.

## Not this skill's job

Medical diets (kidney, diabetes, eating disorders, infant feeding): general ideas only, suggest a dietitian. Severe allergy: add "check packaged labels for 'may contain'". No calorie or macro promises.

## Files

| File | When |
|---|---|
| `references/planning.md` | before the first plan in a conversation |
| `references/shopping.md` | cheapest store, price-watch, online orders |
| `references/scheduling.md` | weekly or daily nudges |
| `scripts/meals.py` | `new`, `check`, `list`, `prep`, `ideas`, `cook`, `learn` |
| `assets/prices.json` | price table for `list` |
