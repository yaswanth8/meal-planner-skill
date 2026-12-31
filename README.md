# Meal planner: a Claude skill

Version 1.3.0 · [Changelog](CHANGELOG.md)

Tell Claude who's eating and what you want to spend. It plans a week of meals around your diet, allergies and cooking time, turns it into one grocery list grouped by aisle with a cost estimate, and keeps both on a private dashboard you can tick in the store.

```
/meal-planner dinners for 2, vegetarian, no peanuts, under $80, 30 minutes on weeknights
make a grocery list for these three recipes
what's for dinner tonight?
where are these groceries cheapest?
```

You don't need to type the skill name: "plan our meals this week" or "make me a shopping list" works too. It asks at most two quick questions, and only when it must: who's eating with any allergies, and your budget.

## What you get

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

```
Produce
- [ ] Garlic: 7 cloves (buy 1 × 1 head) · ~$0.69
- [ ] Spinach: 6 cups (buy 2 × 5 oz) · ~$5.98
Dairy & eggs
- [ ] Egg: 7 (buy a pack of 12) · ~$3.29
...
Check you have: rice, cumin, salt
```

- **Swap without waste.** "Swap Thursday" picks one of your own meals that needs the least extra shopping.
- **What to eat first.** Which fresh food goes off soonest, and whether its meal comes in time.
- **What can I cook now?** Tell it what's in the fridge and it picks from meals you've made, with the fewest things missing.
- **Estimates that learn.** Share a grocery receipt and the next list uses the prices you really pay.
- **Safe by default.** Allergies and diets are hard rules, checked on every ingredient, including hidden ones: wheat in soy sauce, shrimp in Thai curry paste, anchovy in Worcestershire, rennet in Parmesan.
- **Cheap because nothing is wasted.** Ingredients are shared across meals, one cook feeds two nights, fish and greens come early in the week, and Sunday clears the fridge. The list shows what you must buy in whole packs and how much of it stays in your pantry.
- **One merged grocery list.** Amounts scaled to your household, units converted (3 cloves + 2 cloves = 1 head of garlic), pantry items moved to "check you have", grouped by aisle.
- **Fridge first.** Tell it what you already have and when it goes off: the plan uses it early and the list only asks for what's missing.
- **Prep plan and thaw reminders.** A short shopping-day prep list (cook the rice once for three meals, chop the onions for the week, freeze the Thursday chicken) and a reminder the night before to thaw it.
- **Remembers favorites.** Thumbs up or down a meal; loved meals come back every few weeks and "not again" meals never do.
- **A private dashboard.** On plans with artifacts, everything lands on one **Meal Planner** page: tonight's dinner with steps, seven day cards with recipes, a grocery checklist by aisle and a budget meter. Tick items in the store and mark meals cooked; Claude sees it.
- **Cheapest store.** It checks only the few lines where stores differ by dollars and recommends one store for the trip. With the [price-watch skill](https://github.com/yaswanth8/price-watch-skill) installed it uses that for the checks and can watch items you buy every week. It never orders without your yes.
- **Day to day.** "What's for dinner?", "swap Thursday", "we ate out tonight" (the fresh food moves to another night), "make it cheaper".

Works on any Claude plan that has skills, including Free. Without a dashboard, the plan and list are messages you can paste back later. Not for medical diets or calorie counting.

![Meal Planner dashboard](docs/dashboard.png)

## Install

- **Claude.ai, any plan including Free**:
  1. Download [`dist/meal-planner.zip`](dist/meal-planner.zip).
  2. In Settings → Capabilities, turn on **Code execution and file creation** (called **Create and edit files** in newer layouts).
  3. Upload the zip in **Customize → Skills**.
- **Claude Code**: copy the `meal-planner/` folder into `~/.claude/skills/`.

## Inside

```
meal-planner/
├── SKILL.md                    the workflow: questions, planning, grocery list, saving, day to day
├── assets/meal-planner.html    the Meal Planner dashboard (an artifact with a small private database)
├── assets/prices.json          rough US store-brand prices and pack sizes for the estimate
├── scripts/meals.py            new week, plan check (allergens, diet, time, freshness, budget), grocery list
├── scripts/check_update.py     tells you when a newer version is on GitHub
├── VERSION                     the installed version
└── references/
    ├── planning.md             low-waste and budget rules, diet swaps, the meal record
    ├── shopping.md             cheapest store, price-watch handoff, online orders
    └── scheduling.md           optional Saturday planning and daily dinner nudges
```

## Updates

Once per chat the skill reads this repo's `meal-planner/VERSION` file (a few bytes). If a newer version is out, it adds one line to its reply with the download link; re-upload the new zip to update. Nothing else is sent anywhere, and your plans stay in your own Claude account.

## Development

```
python3 -m unittest discover tests   # script tests
python3 tools/build.py               # rebuild dist/ after any change in meal-planner/
python3 tools/build.py --check       # CI: VERSION, SKILL.md, CHANGELOG and dist agree
```

`evals/evals.json` holds test prompts with the expected behaviour; `evals/files/week.json` is a sample week.

To release: bump `meal-planner/VERSION` and the `Version:` line in `SKILL.md`, add a CHANGELOG entry, run `tools/build.py`, and push.

Prices are rough estimates for planning; real totals vary by store and region. Not medical or nutrition advice.

## License

MIT
