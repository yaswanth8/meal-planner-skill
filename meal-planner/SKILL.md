---
name: meal-planner
description: Plans a week of meals around the household's diet, allergies, cooking time and grocery budget, turns it into one merged grocery list grouped by aisle with a cost estimate, keeps both on a private Meal Planner dashboard, and can find the cheapest store for the priciest items (handing off to the price-watch skill when installed). Use whenever the user wants a meal plan, weekly menu, dinner ideas for the week, meal prep plan, a grocery or shopping list from meals or recipes, to eat cheaper or on a budget, to know "what's for dinner tonight", to swap a meal, or where groceries are cheapest, even if they never say "meal planner". Not for a single recipe question, calorie counting or medical diets.
---

# Meal Planner

Version: 1.0.0 · Source and updates: https://github.com/yaswanth8/meal-planner-skill

Plan a week of meals a household will actually cook and eat, buy everything in one trip at a price that fits the budget, and waste little.

Three rules shape everything:
- **Allergies are hard rules.** Never put an allergen or a food that breaks a stated diet into a plan, not even "optional". Check every ingredient, including hidden ones (soy sauce has wheat, pesto has nuts, fish sauce is fish, many curry pastes have shrimp). If you don't know whether anyone has an allergy, ask once (section 2).
- **Cheap means low waste.** Reuse ingredients across meals, cook once and eat twice, use perishables early. A bunch of cilantro used in one meal and thrown out is money in the bin.
- **Ask little.** At most one round of questions; good defaults cover the rest.

**Update check** (once per conversation, a few bytes): with code, run `python3 scripts/check_update.py`; without code, fetch `https://raw.githubusercontent.com/yaswanth8/meal-planner-skill/main/meal-planner/VERSION`. If it is higher than the Version line above, end your reply with one line: "A newer Meal Planner (vX.Y.Z) is out: download https://github.com/yaswanth8/meal-planner-skill/raw/main/dist/meal-planner.zip and re-upload it in Customize → Skills." If the check fails, say nothing about it.

## Quick start

`/meal-planner <anything>`: read the text as this week's wishes (diet, budget, people, meals they want), ask only what section 2 allows, build the plan (section 3), make the grocery list (section 4), save (section 5).

## 1. What do they want?

Decide without asking:
- **Plan** (default): "plan my meals", "dinners for the week", "meal prep", "cheap meals this week". Sections 2–5.
- **Grocery list**: "shopping list for these recipes", "what do I need to buy". Section 4 from the current plan, or from the recipes they gave.
- **Tonight / check-in**: "what's for dinner", "we cooked the curry", "we ate out tonight". Section 7.
- **Change**: "swap Thursday", "no fish this week", "make it cheaper". Section 7, then re-run the list.
- **Cheapest store**: "where is this cheapest", "Walmart or Aldi?", "compare prices". Section 6.

Which week: Monday to Sunday. Planning on Friday to Sunday means next week; mid-week covers the days left, today included.

## 2. Ask only if you must

Load saved settings first (dashboard `meta/settings`, or what they told you earlier in the chat). Then one message, at most two questions (AskUserQuestion when it exists), skipping any already answered:
1. **Who's eating, and any allergies or foods to avoid?** Ask this whenever allergies are unknown; it is the one question you must not skip. "None" is an answer: save it so you never ask again.
2. **Rough grocery budget for the week?** Skip if they gave one, or said "cheap" (then aim low and report the total).

Defaults, said in one line, never asked: 2 people, dinners only, 7 nights with 5 cooked and 2 leftover nights, weeknight cooking 40 minutes or less, a stocked basic pantry (salt, pepper, oil, sugar, flour). Never ask about cuisines, stores, units or tools up front.

## 3. Build the plan

Before the first plan in a conversation, read `references/planning.md` (budget moves, low-waste rules, diet swaps, the meal record). The short version:

1. **Pick meals** that fit diet, allergies, dislikes and time. Vary the protein and cuisine across the week; repeat a meal only as planned leftovers.
2. **Share ingredients**: aim for most produce to appear in two or more meals (spinach in the curry and the pasta; half the onion bag across four meals). Build on what's already in the pantry or left from last week.
3. **Order by freshness**: fish, leafy greens, herbs, berries and mushrooms in the first 3 days after shopping; sturdy veg, frozen, canned and dry goods later.
4. **Write each meal** as a record with ingredients and amounts for its servings, minutes and 3–6 short steps (shape in section 5). Leftover nights point at the meal they reuse (`leftover_of`) and have no ingredients.
5. **Check it**: with code, save the week JSON and run `python3 scripts/meals.py check week.json`. Fix every item in `problems` (allergen or diet clash) and act on `warnings` (over budget, slow weeknight meals, perishables late in the week). Without code, check each ingredient against the allergies and diet yourself, by hand.

**Show the plan** in one compact message: a line per day, then the estimated cost. Example:

```
Week of Dec 7 · 2 people · vegetarian, no peanuts · budget $90

Mon  Chickpea spinach curry with rice (30 min, makes 4)
Tue  Leftover curry
Wed  Black bean tacos (20 min)
Thu  Veggie fried rice (25 min, uses Monday's extra rice)
Fri  Mushroom & spinach pasta (25 min)
Sat  Shakshuka with crusty bread (30 min)
Sun  Leftover-anything bowl: clear the fridge

Groceries about $62 of your $90 (≈ $5 a serving). 21 items, 1 trip.
```

End with one line: "Want changes, or shall I make the grocery list and save it?" unless they already asked for the list, then go straight on.

## 4. Grocery list

With code: `python3 scripts/meals.py list week.json --md` merges every ingredient (scaled, units converted, leftovers skipped), drops pantry items into a "Check you have" line, groups by aisle, and estimates cost in whole packs from `assets/prices.json` (rough US store-brand prices). The JSON form (no `--md`) is what you save; its `top` field is the five priciest lines. Without code, merge by hand: same item → one line, add up amounts, group by aisle.

Show the list as checkboxes by aisle, then one totals line: items, estimated cost against budget, and how much of it is pantry stock that outlasts the week (a 1 lb butter for 2 tbsp). Outside the US, or when the user gives store prices, put the local estimate on each ingredient as `est` and say the total is their numbers, not the table's.

If over budget, don't just report it: swap the costliest line for a cheaper one (planning.md has the swaps), re-run, and say what you changed in one line.

## 5. Save it

Pick the richest option the session has, quietly:

**A. Dashboard** (Claude with artifacts that can save data): one **Meal Planner** artifact holds every week. Find it first (Artifact tool `action: "list"`, title "Meal Planner"); if none, publish `assets/meal-planner.html` unchanged with `capabilities: {"db": {}, "user": {}}` and icon `recipe`. Write the week with the ArtifactData tool to `weeks/<ISO week>`, e.g. `weeks/2026-W50`:

```json
{"week": "2026-W50", "start": "2026-12-07", "end": "2026-12-13", "status": "active",
 "people": 2, "budget": 90, "currency": "USD", "diet": ["vegetarian"], "allergies": ["peanut"],
 "meals": [{"id": "m1", "day": "2026-12-07", "slot": "dinner", "name": "Chickpea spinach curry", "servings": 4, "mins": 30,
            "ingredients": [{"item": "chickpeas", "qty": 2, "unit": "can"}], "steps": ["Fry onion, garlic and paste 5 min", "..."], "cooked": false},
           {"id": "m2", "day": "2026-12-08", "slot": "dinner", "name": "Leftover curry", "leftover_of": "m1", "cooked": false}],
 "groceries": {"items": [{"item": "chickpeas", "amount": "2 cans", "aisle": "Canned & dry goods", "trip": 2.18, "have": false, "staple": false, "bought": false}],
               "total": {"trip": 62.10, "used": 44.80, "lines": 21}},
 "updated": "2026-12-05T18:00:00Z"}
```

`groceries` is the JSON from `meals.py list` with `bought: false` added to each item. With code, `python3 scripts/meals.py new --start 2026-12-07 --settings settings.json` prints an empty week to fill in. Household settings live in `meta/settings`: `{"people": 2, "diet": [], "allergies": [], "dislikes": [], "budget": 90, "currency": "USD", "units": "us", "cook_mins": 40, "pantry": ["rice"], "stores": ["Aldi", "Kroger"], "zip": "", "tz": ""}`; save what the user told you there so next week needs no questions. Tell them the dashboard link in one line: they can tick groceries in the store and mark meals cooked, and you will see it.

**B. No dashboard**: the plan and list messages are the record. Add one line: "Paste this back next time and I'll pick up from it."

**Schedule** (optional, offer once in one line, only if the session has a scheduler): a weekend "plan next week" nudge and a late-afternoon "tonight's dinner" note. See `references/scheduling.md`.

## 6. Cheapest store

Read `references/shopping.md` first. In brief: never price-check the whole list (it costs the user many searches for pennies). Take the `top` 3–5 lines (meat, cheese, oils, coffee: where stores differ by dollars), check those at the 2–3 stores the user can reach, and recommend one store for the trip, plus a second only when it saves more than about $5. When the **price-watch** skill is installed, follow its search budget and rules for each item, and use it to watch any item they buy every week. Never place an online grocery order or book a delivery slot without the user's live yes after they have seen the basket total, fees and slot.

## 7. Day to day

Load the current week (`ArtifactData get weeks/<ISO week>`, or the pasted plan).

- **"What's for dinner?"**: tonight's meal with its steps and time, plus a heads-up for tomorrow if it needs thawing or soaking. Nothing else.
- **"We cooked X"**: set `cooked: true`; one line back.
- **"We ate out" / skipped**: mark it skipped, then move its perishables into a later meal or the Sunday clear-the-fridge night, and say which in one line.
- **Swap or change**: suggest one replacement that uses ingredients already on the list, re-run `check`, then `list`, and tell them only what changed on the grocery list ("drop the salmon, add 1 lb chicken thighs, −$5.50"). If they already shopped, prefer swaps that need nothing new.
- **Groceries ticked on the dashboard**: read `bought` before telling them what's left to buy.

Write back with `ArtifactData update` right after reading (the user may tick on the dashboard at the same time): read, change, write.

## Not this skill's job

Medical diets (kidney, diabetes meal plans, eating disorders, infant feeding): give general ideas only and suggest a dietitian. For a severe allergy, add one line: check packaged food labels for "may contain", since recipes can't see factory cross-contact. Don't promise calorie or macro numbers.

## Files

| File | When |
|---|---|
| `references/planning.md` | before the first plan in a conversation |
| `references/shopping.md` | cheapest store, price-watch handoff, online orders |
| `references/scheduling.md` | setting up weekly or daily nudges |
| `scripts/meals.py` | `new`, `check` and `list` (code-capable sessions) |
| `scripts/check_update.py` | once-per-chat update check |
| `assets/prices.json` | price table used by `meals.py list` |
| `assets/meal-planner.html` | first dashboard publish |
