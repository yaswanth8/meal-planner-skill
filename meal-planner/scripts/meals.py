#!/usr/bin/env python3
"""Meal planner helper: check a week's plan, and turn it into a costed grocery list.

Usage:
  python3 meals.py new --start 2026-12-07 [--settings settings.json]
      Prints an empty week doc (Monday to Sunday containing --start) with the household
      settings copied in: people, budget, currency, diet, allergies, dislikes, pantry.
  python3 meals.py check week.json [--settings settings.json]
      Checks every meal against the allergies, diet and dislikes (by ingredient and meal name),
      weeknight cooking time, repeats, perishables late in the week, and the budget.
      Prints {"ok": bool, "problems": [...], "warnings": [...], "stats": {...}}.
      "problems" must be fixed (an allergen or diet clash); "warnings" are advice.
  python3 meals.py list week.json [--settings settings.json] [--md] [--prices prices.json]
      Merges every meal's ingredients (scaled to servings, units converted, leftovers skipped),
      takes out what is in the pantry, groups by aisle, and estimates the cost from
      assets/prices.json, counting whole packs ("trip") and the share used ("used").
      Prints the grocery JSON, or a Markdown checklist with --md.
      Food already in the fridge goes in the week's "on_hand" list ([{"item", "qty", "unit", "use_by"}]):
      its amount is taken off the list, and check warns when an on-hand item with a use_by date is
      not used, or is used after that date.
  python3 meals.py prep week.json [--md]
      A prep plan: grains to cook once for several meals, what to chop ahead and for which meals,
      and meat or fish for later in the week to freeze on shopping day and thaw the night before.
  python3 meals.py ideas weeks.json [--today 2026-12-10] [--md]
      From past weeks (a list of week docs, or {"<id>": week}): favorites (rating 4-5 or "loved")
      not cooked in the last 3 weeks, and meals rated 1-2 or "no" to leave out.
      A meal's rating is set when the user says how it went.
  python3 meals.py cook weeks.json --have "eggs, rice, spinach" [--mins 30] [--settings settings.json] [--md]
      What can be cooked now: past recipes ranked by how few things are missing. Pantry items and
      kitchen staples count as had; sauces and spices are listed to check. Allergy or diet clashes and meals rated 1-2 are left out.
      --have also takes a JSON file: a list of names, or an on_hand list.
  python3 meals.py swap week.json --meal m3 --weeks weeks.json [--settings settings.json] [--md]
      Past recipes that could replace one meal (id, name or date): what each adds to or drops from the grocery
      list and the change in cost, fewest new items first. Allergy and diet clashes are left out.
  python3 meals.py use-first week.json [--today 2026-12-10] [--md]
      Fresh food by how soon it goes off (use-by dates on hand, typical fridge life for groceries ticked as
      bought since "shop_day") and whether a meal still to be cooked uses it in time.
  python3 meals.py learn receipt.json [--settings settings.json] [--md]
      Learns real prices from a receipt: [{"item": "eggs", "price": 4.29, "qty": 1, "pack": [12, "ea"]}]
      ("price" is the line total; "pack" is optional when the table knows the usual pack).
      Prints {"prices", "changed", "skipped"}; save "prices" as settings.prices and "list" uses it.

Week doc: {"start": "2026-12-07", "people": 2, "budget": 120, "currency": "USD",
  "meals": [{"id": "m1", "day": "2026-12-07", "slot": "dinner", "name": "Chickpea curry",
             "servings": 4, "mins": 30, "ingredients": [{"item": "chickpeas", "qty": 2, "unit": "can"}]},
            {"id": "m2", "day": "2026-12-08", "slot": "lunch", "name": "Chickpea curry (leftovers)",
             "leftover_of": "m1"}]}
A grocery line may carry "est" (a price the user or a store gave); it wins over the table.
Standard library only. All output is JSON on stdout unless --md.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PRICES = os.path.join(HERE, "..", "assets", "prices.json")

MASS = {"g": 1, "gram": 1, "kg": 1000, "oz": 28.35, "ounce": 28.35, "lb": 453.6, "pound": 453.6}
VOLUME = {"ml": 1, "l": 1000, "liter": 1000, "litre": 1000, "tsp": 4.93, "teaspoon": 4.93, "tbsp": 14.79,
          "tablespoon": 14.79, "cup": 236.6, "fl oz": 29.57, "pt": 473.2, "pint": 473.2, "qt": 946.4,
          "quart": 946.4, "gal": 3785, "gallon": 3785}
COUNT = {"", "ea", "each", "whole", "piece", "pc", "small", "medium", "large", "x"}
SKIP_UNITS = {"pinch", "dash", "to taste", "splash", "handful"}

ALLERGENS = {
    "milk": ["milk", "cheese", "butter", "cream", "yogurt", "yoghurt", "whey", "ghee", "paneer", "buttermilk",
             "mozzarella", "parmesan", "cheddar", "feta", "ricotta", "custard", "ice cream", "casein", "mascarpone", "halloumi",
             "brie", "gouda", "gruyere", "provolone", "burrata", "camembert", "pecorino", "kefir", "half-and-half", "half and half",
             "creme fraiche", "alfredo", "queso", "raita", "lassi", "khoya", "curd", "labneh", "tzatziki"],
    "egg": ["egg", "eggs", "mayonnaise", "mayo", "meringue", "egg noodles", "aioli", "hollandaise", "omelet", "omelette",
            "frittata", "quiche", "shakshuka", "carbonara"],
    "peanut": ["peanut", "peanuts", "satay", "groundnut"],
    "tree nut": ["almond", "cashew", "walnut", "pecan", "pistachio", "hazelnut", "macadamia", "pine nut",
                 "brazil nut", "pesto", "praline", "marzipan", "nutella", "frangipane", "nougat", "mixed nuts", "nut butter"],
    "soy": ["soy", "soya", "tofu", "edamame", "tempeh", "miso", "tamari", "natto", "teriyaki", "hoisin"],
    "wheat": ["wheat", "flour", "bread", "pasta", "spaghetti", "penne", "noodle", "noodles", "tortilla", "couscous",
              "pita", "bun", "naan", "breadcrumbs", "panko", "seitan", "cracker", "soy sauce", "roti", "chapati",
              "lasagna", "lasagne", "macaroni", "linguine", "fettuccine", "tagliatelle", "rigatoni", "fusilli", "orzo", "gnocchi",
              "ravioli", "tortellini", "ramen", "udon", "semolina", "bulgur", "farro", "spelt", "baguette", "sourdough", "ciabatta",
              "focaccia", "croissant", "bagel", "pizza", "pancake", "waffle", "dumpling", "wonton", "gyoza", "filo", "phyllo", "crouton",
              "paratha", "puri", "suji", "rava", "maida", "atta", "teriyaki", "hoisin"],
    "fish": ["fish", "salmon", "tuna", "cod", "tilapia", "anchovy", "anchovies", "sardine", "trout", "halibut",
             "fish sauce", "worcestershire", "mackerel", "haddock", "snapper", "sea bass", "catfish", "mahi", "swordfish", "herring",
             "pollock", "flounder", "sole", "bonito", "dashi", "caviar", "surimi", "caesar dressing"],
    "shellfish": ["shrimp", "prawn", "prawns", "crab", "lobster", "scallop", "clam", "mussel", "oyster", "squid", "crawfish",
                  "crayfish", "calamari", "octopus", "langoustine", "oyster sauce", "shrimp paste"],
    "sesame": ["sesame", "tahini", "hummus", "halva", "za'atar", "gomasio", "baba ganoush"],
}
ALLERGENS["gluten"] = ALLERGENS["wheat"] + ["barley", "rye", "malt", "beer"]
ALLERGENS["seafood"] = ALLERGENS["fish"] + ALLERGENS["shellfish"]
ALLERGENS["nuts"] = ALLERGENS["tree nut"] + ALLERGENS["peanut"]  # "allergic to nuts": assume peanuts too
ALLERGEN_ALIASES = {"dairy": "milk", "lactose": "milk", "eggs": "egg", "peanuts": "peanut", "nut": "nuts",
                    "tree nuts": "tree nut", "soya": "soy", "celiac": "gluten", "coeliac": "gluten"}
PRODUCE_DAYS = {"spinach": 4, "mixed greens": 4, "lettuce": 6, "berries": 3, "basil": 4, "cilantro": 6, "parsley": 7, "mushroom": 5,
                "avocado": 3, "salmon": 2, "white fish": 2, "shrimp": 2, "fish": 2, "ground beef": 2, "ground turkey": 2, "chicken": 2,
                "beef": 4, "pork": 4, "tofu": 5, "zucchini": 6, "bell pepper": 8, "broccoli": 6, "cauliflower": 7, "tomato": 6,
                "cucumber": 6, "green onion": 7, "asparagus": 4, "green bean": 6, "corn": 3, "kale": 6, "yogurt": 10, "milk": 7}
# Phrases that look like an allergen word but are not that allergen.
SAFE = {
    "milk": ["coconut milk", "oat milk", "almond milk", "soy milk", "rice milk", "cashew milk", "peanut butter",
             "almond butter", "nut butter", "apple butter", "cocoa butter", "sunflower butter", "cream of tartar",
             "dairy-free", "vegan", "butter bean", "butter lettuce", "butterhead", "butternut", "bean curd", "tofu curd", "cashew cream", "coconut cream"],
    "egg": ["eggplant", "egg-free"],
    "tree nut": ["coconut", "nutmeg", "butternut", "water chestnut"],
    "wheat": ["gluten-free", "rice noodle", "rice noodles", "corn tortilla", "buckwheat", "rice flour",
              "almond flour", "coconut flour", "chickpea flour", "besan", "tapioca flour", "cauliflower crust", "tamari", "gf "],
    "soy": ["soy-free"],
}
MEAT = ["chicken", "beef", "pork", "lamb", "turkey", "bacon", "ham", "sausage", "steak", "veal", "duck", "goat",
        "mutton", "prosciutto", "salami", "pepperoni", "chorizo", "gelatin", "lard", "anchovy", "anchovies", "fish sauce"]
FISH = ALLERGENS["fish"] + ALLERGENS["shellfish"]
DIETS = {
    "vegetarian": MEAT + FISH,
    "vegan": MEAT + FISH + ALLERGENS["milk"] + ["egg", "eggs", "honey", "mayonnaise", "mayo"],
    "pescatarian": MEAT,
    "halal": ["pork", "bacon", "ham", "lard", "prosciutto", "salami", "pepperoni", "chorizo", "gelatin", "wine",
              "beer", "rum", "mirin"],
    "no beef": ["beef", "steak", "veal", "ground beef"],
    "no pork": ["pork", "bacon", "ham", "lard", "prosciutto", "salami", "pepperoni", "chorizo"],
    "gluten-free": ALLERGENS["wheat"] + ["barley", "rye"],
    "dairy-free": ALLERGENS["milk"],
}
SAFE["gluten"] = SAFE["wheat"]
SAFE["nuts"] = SAFE["tree nut"]
DIET_SAFE = {"vegan": SAFE["milk"] + ["egg-free", "eggplant", "vegan"], "dairy-free": SAFE["milk"],
             "gluten-free": SAFE["wheat"], "vegetarian": ["vegetable broth", "veggie", "plant-based", "meatless", "vegan"],
             "pescatarian": ["vegetable broth", "plant-based", "meatless"], "halal": ["halal"]}
CARBS = ["rice", "pasta", "spaghetti", "noodle", "noodles", "bread", "potato", "potatoes", "tortilla", "sugar",
         "flour", "couscous", "oats", "bun", "pita", "naan", "honey"]
# Ingredients that hide an allergen or animal product: (applies to these allergies/diets, advice)
HIDDEN = {
    "curry paste": ({"shellfish", "fish", "vegetarian", "vegan", "pescatarian"}, "Thai curry pastes often contain shrimp paste; buy one labelled vegetarian"),
    "parmesan": ({"vegetarian", "vegan"}, "real Parmesan is made with animal rennet; use a vegetarian hard cheese if they're strict"),
    "worcestershire": ({"vegetarian", "vegan", "fish"}, "contains anchovies; use a vegan Worcestershire"),
    "oyster sauce": ({"vegetarian", "vegan", "shellfish"}, "made from oysters; use mushroom 'oyster' sauce"),
    "pesto": ({"tree nut", "milk", "vegan"}, "has pine nuts and Parmesan; make it nut-free or check the jar"),
    "broth": ({"vegetarian", "vegan"}, "say vegetable broth on the list"),
    "stock": ({"vegetarian", "vegan"}, "say vegetable stock on the list"),
    "naan": ({"milk", "egg", "vegan"}, "naan usually has yogurt or egg"),
    "mayonnaise": ({"egg", "vegan"}, "contains egg"),
    "caesar": ({"fish", "egg", "vegetarian", "vegan"}, "Caesar dressing has anchovy and egg"),
    "kimchi": ({"shellfish", "fish", "vegetarian", "vegan"}, "often made with fish sauce or shrimp"),
    "marshmallow": ({"vegetarian", "vegan", "halal"}, "contains gelatin"),
}
PERISHABLE = ["salmon", "white fish", "shrimp", "fish", "spinach", "mixed greens", "lettuce", "berries", "basil",
              "cilantro", "mushroom", "avocado"]


def load(path):
    if not path:
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def word_hit(text, words, safe=()):
    t = " " + re.sub(r"\s+", " ", text.lower()) + " "
    for s in safe:
        t = t.replace(s, " ")
    for w in words:
        if re.search(r"(?<![a-z])" + re.escape(w) + r"(?:e?s)?(?![a-z])", t):
            return w
    return None


def norm_allergen(a):
    a = a.strip().lower()
    return ALLERGEN_ALIASES.get(a, a)


def norm_diet(d):
    d = d.strip().lower().replace("_", " ")
    return {"veg": "vegetarian", "veggie": "vegetarian", "plant-based": "vegan", "gluten free": "gluten-free",
            "dairy free": "dairy-free", "keto": "low-carb", "low carb": "low-carb", "no-pork": "no pork",
            "no-beef": "no beef", "hindu": "no beef", "jain": "vegetarian"}.get(d, d)


def as_list(v):
    if not v:
        return []
    return [v] if isinstance(v, str) else list(v)


def household(week, settings):
    keys = ("people", "budget", "currency", "diet", "allergies", "dislikes", "pantry", "units", "cook_mins", "shop_day")
    h = {k: settings.get(k) for k in keys}
    h.update({k: week[k] for k in keys if week.get(k) not in (None, "", [])})
    h["people"] = h.get("people") or 2
    h["currency"] = h.get("currency") or "USD"
    h["cook_mins"] = h.get("cook_mins") or 40
    return h


# ---------------------------------------------------------------- check

def meal_texts(m):
    yield m.get("name", "")
    for i in m.get("ingredients") or []:
        yield i.get("item", "") if isinstance(i, dict) else str(i)


def check(week, settings):
    h = household(week, settings)
    meals = week.get("meals") or []
    allergies = [norm_allergen(a) for a in as_list(h.get("allergies"))]
    diets = [norm_diet(d) for d in as_list(h.get("diet"))]
    dislikes = [d.lower() for d in as_list(h.get("dislikes"))]
    problems, warnings = [], []
    ids = {m.get("id") for m in meals}

    for m in meals:
        label = f"{m.get('day', '?')} {m.get('slot', 'meal')}: {m.get('name', '?')}"
        if m.get("leftover_of"):
            if m["leftover_of"] not in ids:
                warnings.append(f"{label} is leftovers of {m['leftover_of']}, which is not in the plan")
            if not m.get("ingredients"):
                continue
            warnings.append(f"{label} is leftovers but lists ingredients: they are not on the grocery list")
        if not m.get("ingredients"):
            warnings.append(f"{label} has no ingredients, so it will be missing from the grocery list")
        for text in meal_texts(m):
            for a in allergies:
                words = ALLERGENS.get(a, [a])
                hit = word_hit(text, words, SAFE.get(a, ()))
                if hit:
                    problems.append(f"{label}: '{text}' contains {a} ({hit}); someone is allergic")
            for d in diets:
                if d == "low-carb":
                    hit = word_hit(text, CARBS)
                    if hit:
                        warnings.append(f"{label}: '{text}' is high-carb ({hit}) for a low-carb plan")
                    continue
                hit = word_hit(text, DIETS.get(d, []), DIET_SAFE.get(d, ()))
                if hit:
                    problems.append(f"{label}: '{text}' is not {d} ({hit})")
            low = text.lower()
            for key, (who, advice) in HIDDEN.items():
                if key in low and who & (set(allergies) | set(diets)) and "vegetable" not in low and "vegan" not in low and "vegetarian" not in low:
                    warnings.append(f"{label}: {text}: {advice}")
            hit = word_hit(text, dislikes) if dislikes else None
            if hit:
                warnings.append(f"{label}: '{text}' has {hit}, which is on the dislike list")
        try:
            weekday = dt.date.fromisoformat(m.get("day", "")).weekday()
        except ValueError:
            weekday = None
        if m.get("mins") and weekday is not None and weekday < 5 and m["mins"] > h["cook_mins"]:
            warnings.append(f"{label} takes {m['mins']} min on a weeknight (limit {h['cook_mins']}); move it to the weekend or swap it")

    # de-duplicate (one meal can name the same allergen through several ingredients)
    problems = list(dict.fromkeys(problems))
    warnings = list(dict.fromkeys(warnings))

    names = {}
    for m in meals:
        if not m.get("leftover_of"):
            key = re.sub(r"\(.*?\)", "", m.get("name", "")).strip().lower()
            names[key] = names.get(key, 0) + 1
    for n, c in names.items():
        if c > 2:
            warnings.append(f"'{n}' is cooked {c} times; vary it or plan it as leftovers")

    start = week.get("start")
    if start:
        try:
            s = dt.date.fromisoformat(start)
            for m in meals:
                if m.get("leftover_of"):
                    continue
                d = (dt.date.fromisoformat(m["day"]) - s).days if m.get("day") else 0
                if d >= 4:
                    late = [i.get("item") for i in m.get("ingredients") or []
                            if isinstance(i, dict) and word_hit(i.get("item", ""), PERISHABLE)]
                    if late:
                        warnings.append(f"{m.get('day')} {m.get('name')}: {', '.join(late)} will be {d} days old; "
                                        "cook it earlier in the week, use frozen, or plan a second shop")
        except (ValueError, KeyError):
            pass

    for oh in as_list(week.get("on_hand")):
        if not isinstance(oh, dict) or not oh.get("use_by"):
            continue
        uses = [m for m in meals if not m.get("leftover_of")
                and any(word_hit(t, [oh.get("item", "").lower()]) for t in meal_texts(m))]
        if not uses:
            warnings.append(f"on hand: {oh['item']} (use by {oh['use_by']}) is in no meal; build one around it")
        elif min(m.get("day") or "9999" for m in uses) > oh["use_by"]:
            warnings.append(f"on hand: {oh['item']} is used {min(m.get('day') for m in uses)}, after its use-by {oh['use_by']}; move that meal earlier")

    g = grocery(week, settings)
    budget = h.get("budget")
    if budget and g["total"]["trip"] > budget:
        warnings.append(f"estimated groceries {g['total']['trip']:.2f} are over the {budget} budget by "
                        f"{g['total']['trip'] - budget:.2f}; swap the priciest items: "
                        + ", ".join(f"{x['item']} ({x['trip']:.2f})" for x in g["top"][:3]))

    cooked = [m for m in meals if not m.get("leftover_of")]
    produce = [x for x in g["items"] if x["aisle"] == "Produce"]
    shared = [x for x in produce if len(x["meals"]) > 1]
    stats = {
        "meals": len(meals), "cooked": len(cooked), "leftovers": len(meals) - len(cooked),
        "trip": g["total"]["trip"], "used": g["total"]["used"], "budget": budget,
        "per_serving": round(g["total"]["used"] / max(1, sum(m.get("servings") or h["people"] for m in cooked)), 2),
        "produce_reuse": f"{len(shared)} of {len(produce)} produce items go into 2+ meals",
    }
    return {"ok": not problems, "problems": problems, "warnings": warnings, "stats": stats}


# ---------------------------------------------------------------- grocery list

def table(prices_path):
    p = load(prices_path or PRICES)
    return p.get("items", {}), p.get("aliases", {}), set(p.get("staples", []))


def canon(name, items, aliases):
    n = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 \-]", " ", name.lower())).strip()
    n = re.sub(r"^(fresh|chopped|diced|sliced|minced|grated|shredded|cooked|dried|large|small|medium|boneless|skinless) ", "", n)
    for cand in (n, aliases.get(n), n[:-1] if n.endswith("s") else None, n[:-2] if n.endswith("es") else None,
                 n[:-3] + "y" if n.endswith("ies") else None):
        if cand and cand in items:
            return cand
        if cand and cand in aliases:
            return aliases[cand]
    return n


def unit_of(u):
    u = (u or "").strip().lower().rstrip(".")
    u = {"tablespoons": "tbsp", "teaspoons": "tsp", "cups": "cup", "cans": "can", "cloves": "clove", "lbs": "lb",
         "ounces": "oz", "grams": "g", "pounds": "lb", "bunches": "bunch", "heads": "head", "slices": "slice",
         "fillets": "fillet", "stalks": "stalk", "inches": "inch", "sticks": "stick", "blocks": "block",
         "strips": "strip", "pieces": "piece", "T": "tbsp", "t": "tsp", "c": "cup", "dozen": "dozen"}.get(u, u)
    return "ea" if u in COUNT else u


def family(u):
    if u in MASS:
        return "mass", MASS[u]
    if u in VOLUME:
        return "volume", VOLUME[u]
    return u, 1


def to_unit(qty, unit, target, entry, depth=0):
    """Convert qty of unit into target unit for this item, or None."""
    if unit == "dozen":
        qty, unit = qty * 12, "ea"
    if unit == target:
        return qty
    fu, fu_k = family(unit)
    ft, ft_k = family(target)
    if fu == ft and fu in ("mass", "volume"):
        return qty * fu_k / ft_k
    conv = entry.get("units", {}).get(unit)
    if conv and depth < 2:  # the item's own rule ("1 cup spinach = 1 oz") beats a generic density
        return to_unit(qty * conv[0], conv[1], target, entry, depth + 1)
    gpm = entry.get("g_per_ml", 1.0)
    if fu == "volume" and ft == "mass":
        return qty * fu_k * gpm / ft_k
    if fu == "mass" and ft == "volume":
        return qty * fu_k / gpm / ft_k
    if depth < 2:
        if unit == "ea" and entry.get("each"):
            e = entry["each"]
            return to_unit(qty * e[0], e[1], target, entry, depth + 1)
        if target == "ea" and entry.get("each"):  # bought by count, recipe in weight
            per = to_unit(entry["each"][0], entry["each"][1], unit, entry, depth + 1)
            if per:
                return qty / per
    return None


def nice_qty(q):
    if q >= 10:
        return str(round(q))
    r = round(q * 4) / 4
    whole, frac = int(r), r - int(r)
    f = {0.25: "¼", 0.5: "½", 0.75: "¾"}.get(frac, "")
    if not whole and not f:
        return f"{q:.2g}"
    return (str(whole) if whole else "") + f


def plural(u, q):
    if q > 1 and u in ("clove", "can", "bunch", "head", "cup", "slice", "fillet", "stalk", "stick", "block",
                       "strip", "piece", "inch", "rib", "jar", "pack", "bag", "loaf"):
        return u + ("es" if u.endswith(("ch", "sh")) else "s")
    return u


def show_amount(qty_by_unit, units_pref, entry=None):
    """qty_by_unit: {unit: qty} for one item. Keep a single unit as written; else convert by family."""
    if len(qty_by_unit) == 1:
        u, q = next(iter(qty_by_unit.items()))
        return (nice_qty(q) + (" " + plural(u, q) if u != "ea" else "")).strip()
    parts, mass, vol = [], 0.0, 0.0
    for u, q in qty_by_unit.items():
        f, k = family(u)
        if f == "mass":
            mass += q * k
        elif f == "volume":
            vol += q * k
        else:
            g = to_unit(q, u, "g", entry or {})
            if g is not None:  # "2 carrots" next to "300 g carrots": count them by weight
                mass += g
            else:
                parts.append(nice_qty(q) + (" " + plural(u, q) if u != "ea" else ""))
    if mass:
        if units_pref == "metric":
            parts.append(f"{mass / 1000:.2g} kg" if mass >= 1000 else f"{round(mass)} g")
        else:
            parts.append(f"{nice_qty(mass / 453.6)} lb" if mass >= 453.6 else f"{nice_qty(mass / 28.35)} oz")
    if vol:
        if units_pref == "metric":
            parts.append(f"{vol / 1000:.2g} l" if vol >= 1000 else f"{round(vol)} ml")
        else:
            parts.append(f"{nice_qty(vol / 236.6)} cup" if vol >= 59 else f"{nice_qty(vol / 14.79)} tbsp")
    return " + ".join(parts)


def grocery(week, settings, prices_path=None):
    items, aliases, staples = table(prices_path)
    overrides = settings.get("prices") or {}
    h = household(week, settings)
    pantry = {canon(p, items, aliases) for p in as_list(h.get("pantry"))}
    meals = week.get("meals") or []
    merged = {}
    for m in meals:
        if m.get("leftover_of"):
            continue
        scale = 1.0
        if m.get("recipe_servings") and m.get("servings"):
            scale = m["servings"] / m["recipe_servings"]
        for ing in m.get("ingredients") or []:
            if isinstance(ing, str):
                ing = {"item": ing}
            unit = unit_of(ing.get("unit"))
            name = canon(ing.get("item", ""), items, aliases)
            if not name:
                continue
            line = merged.setdefault(name, {"item": name, "qty": {}, "meals": [], "notes": set()})
            if m.get("id") and m["id"] not in line["meals"]:
                line["meals"].append(m["id"])
            if unit in SKIP_UNITS or ing.get("qty") in (None, ""):
                line["notes"].add("to taste")
                continue
            try:
                q = float(ing["qty"]) * scale
            except (TypeError, ValueError):
                line["notes"].add(str(ing["qty"]))
                continue
            line["qty"][unit] = line["qty"].get(unit, 0) + q

    on_hand = {}
    for oh in as_list(week.get("on_hand")):
        oh = oh if isinstance(oh, dict) else {"item": str(oh)}
        n = canon(oh.get("item", ""), items, aliases)
        if n:
            on_hand[n] = oh
    out, total_trip, total_used, unpriced = [], 0.0, 0.0, []
    for name, line in merged.items():
        entry = dict(items.get(name, {}))
        entry.update(overrides.get(name, {}))
        used_on_hand = False
        if name in on_hand:
            oh = on_hand[name]
            used_on_hand = True
            if oh.get("qty") in (None, ""):
                line["qty"], line["notes"] = {}, {"on hand"}
            else:
                left = float(oh["qty"])
                ou = unit_of(oh.get("unit"))
                for u in list(line["qty"]):
                    have = to_unit(left, ou, u, entry)
                    if have is None:
                        continue
                    take = min(have, line["qty"][u])
                    line["qty"][u] -= take
                    back = to_unit(take, u, ou, entry)
                    left -= back if back is not None else left
                    if line["qty"][u] <= 1e-6:
                        del line["qty"][u]
                if not line["qty"]:
                    line["notes"] = {"on hand"}
        aisle = entry.get("aisle") or guess_aisle(name)
        rec = {"item": name, "amount": show_amount(line["qty"], h.get("units"), entry) or "some", "aisle": aisle,
               "meals": line["meals"], "have": name in pantry, "staple": name in staples and name not in pantry,
               "packs": None, "pack": None, "trip": 0.0, "used": 0.0, "priced": False}
        if line["notes"] and not line["qty"]:
            rec["amount"] = "on hand" if "on hand" in line["notes"] else "to taste"
        if used_on_hand:
            rec["on_hand"] = True
            if not line["qty"]:
                rec["have"] = True
        given = next((i.get("est") for m in meals for i in (m.get("ingredients") or [])
                      if isinstance(i, dict) and i.get("est") and canon(i.get("item", ""), items, aliases) == name), None)
        if given is not None:
            rec.update(trip=float(given), used=float(given), priced=True)
        elif not line["qty"]:
            pass  # "to taste" only: nothing to buy by amount, so no price
        elif entry.get("pack") and entry.get("price") and (h["currency"] == "USD" or name in overrides):
            pq, pu = entry["pack"][0], unit_of(entry["pack"][1])
            need = 0.0
            ok = bool(line["qty"])
            for u, q in line["qty"].items():
                c = to_unit(q, u, pu, entry)
                if c is None:
                    ok = False
                    break
                need += c
            packs = max(1, math.ceil(need / pq - 0.05)) if ok else 1
            same = len(line["qty"]) == 1 and next(iter(line["qty"])) == pu
            exact = ok and abs(need - packs * pq) < 0.05 * pq
            label = f"pack of {nice_qty(pq)}" if pu == "ea" else f"{nice_qty(pq)} {plural(pu, pq)}"
            rec.update(packs=packs, pack=label,
                       pack_show=not (same and exact) and not (pu == "ea" and pq == 1),
                       trip=round(packs * entry["price"], 2),
                       used=round(min(need / pq, packs) * entry["price"], 2) if ok else round(entry["price"], 2),
                       priced=True)
            if not ok:
                rec["approx"] = True
        else:
            unpriced.append(name)
        if not rec["have"] and not rec["staple"]:
            total_trip += rec["trip"]
            total_used += rec["used"]
        out.append(rec)

    order = ["Produce", "Meat & seafood", "Dairy & eggs", "Bakery", "Grains & pasta", "Canned & dry goods",
             "Baking", "Oils, sauces & spices", "Frozen", "Other"]
    out.sort(key=lambda r: (order.index(r["aisle"]) if r["aisle"] in order else 99, r["item"]))
    buy = [r for r in out if not r["have"] and not r["staple"]]
    return {
        "currency": h["currency"],
        "items": out,
        "total": {"trip": round(total_trip, 2), "used": round(total_used, 2),
                  "leftover_value": round(total_trip - total_used, 2), "lines": len(buy)},
        "budget": h.get("budget"),
        "top": sorted(buy, key=lambda r: -r["trip"])[:5],
        "unpriced": unpriced,
        "note": "Estimates from rough US store-brand prices; real totals vary by store and region."
                if h["currency"] == "USD" else
                "The price table is in USD. Give each grocery line an 'est' in the local currency instead.",
    }


def guess_aisle(name):
    rules = [("Meat & seafood", MEAT + FISH), ("Dairy & eggs", ALLERGENS["milk"] + ["egg", "tofu"]),
             ("Frozen", ["frozen"]), ("Bakery", ["bread", "bun", "tortilla", "naan", "pita", "roll"]),
             ("Grains & pasta", ["rice", "pasta", "noodle", "quinoa", "oats", "couscous", "barley"]),
             ("Canned & dry goods", ["can", "canned", "beans", "lentil", "broth", "stock", "sauce", "jar"]),
             ("Oils, sauces & spices", ["oil", "vinegar", "spice", "powder", "seasoning", "paste", "masala",
                                       "cinnamon", "seed", "ketchup", "mustard", "mayo"]),
             ("Produce", ["lettuce", "pepper", "squash", "greens", "herb", "fruit", "leaf", "leaves", "root",
                          "bok choy", "eggplant", "okra", "pea", "corn", "mint", "dill", "mango", "orange"])]
    for aisle, words in rules:
        if word_hit(name, words, SAFE.get("milk", ()) if aisle == "Dairy & eggs" else ()):
            return aisle
    return "Other"


def markdown(g):
    sym = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹", "CAD": "C$", "AUD": "A$"}.get(g["currency"], g["currency"] + " ")
    lines, aisle = [], None
    for r in g["items"]:
        if r["have"] or r["staple"]:
            continue
        if r["aisle"] != aisle:
            aisle = r["aisle"]
            lines.append(f"\n**{aisle}**")
        cost = f" · ~{sym}{r['trip']:.2f}" if r["priced"] else ""
        pack = ""
        if r.get("packs") and r.get("pack_show"):
            pack = f" (buy {r['packs']} × {r['pack']})" if r["packs"] > 1 or not r["pack"].startswith("pack") else f" (buy a {r['pack']})"
        lines.append(f"- [ ] {r['item'].capitalize()}: {r['amount']}{pack}{cost}")
    have = [r["item"] for r in g["items"] if r["have"] or r["staple"]]
    if have:
        lines.append("\n**Check you have:** " + ", ".join(have))
    t = g["total"]
    lines.append(f"\n{t['lines']} items · about {sym}{t['trip']:.2f} at the store"
                 + (f" of your {sym}{g['budget']} budget" if g.get("budget") else "")
                 + (f" ({sym}{t['leftover_value']:.2f} of it is leftover pantry stock)" if t["leftover_value"] >= 1 else ""))
    return "\n".join(lines).strip()


# ---------------------------------------------------------------- prep plan and ideas

GRAINS = ["rice", "quinoa", "farro", "barley", "lentils", "couscous", "bulgur"]
CHOP = ["onion", "red onion", "garlic", "bell pepper", "carrot", "celery", "ginger", "green onion", "scallion",
        "cilantro", "parsley", "zucchini", "broccoli", "cauliflower", "cabbage", "mushroom", "mushrooms"]


def prep(week):
    meals = [m for m in week.get("meals") or [] if not m.get("leftover_of")]
    try:
        start = dt.date.fromisoformat(week.get("start") or "")
    except ValueError:
        start = None
    grains, chop, freeze = {}, {}, []
    for m in sorted(meals, key=lambda m: m.get("day", "")):
        day = m.get("day", "")
        for i in m.get("ingredients") or []:
            i = i if isinstance(i, dict) else {"item": str(i)}
            name = i.get("item", "").lower()
            g = word_hit(name, GRAINS)
            if g and not word_hit(name, ["vinegar", "flour", "noodle", "noodles", "paper", "wine"]):
                grains.setdefault(g, []).append(f"{day} {m.get('name')}")
            c = word_hit(name, CHOP)
            if c and "powder" not in name and "dried" not in name:
                chop.setdefault(c, []).append(day)
            if start and day and word_hit(name, MEAT + FISH) and "frozen" not in name and "canned" not in name \
                    and word_hit(name, ["tuna", "sardine", "anchovy"]) is None:
                d = dt.date.fromisoformat(day)
                if (d - start).days >= 3:
                    freeze.append({"item": i.get("item"), "meal": m.get("name"), "day": day,
                                   "thaw": (d - dt.timedelta(days=1)).isoformat()})
    batch = [{"task": f"Cook {g} once for {len(w)} meals", "for": w} for g, w in grains.items() if len(w) > 1]
    chops = [{"task": f"Chop {c} for {len(set(d))} days", "days": sorted(set(d))} for c, d in chop.items() if len(set(d)) > 1]
    return {"shopping_day": batch + chops + [{"task": f"Freeze {f['item']} for {f['meal']} ({f['day']})"} for f in freeze],
            "night_before": [{"date": f["thaw"], "task": f"Move {f['item']} from freezer to fridge for {f['meal']}"} for f in freeze]}


def prep_markdown(p):
    if not p["shopping_day"]:
        return "No prep ahead needed this week."
    out = ["**Shopping day prep (about 30-45 min)**"] + [f"- {t['task']}" for t in p["shopping_day"]]
    if p["night_before"]:
        out += ["", "**Night before**"] + [f"- {t['date']}: {t['task']}" for t in p["night_before"]]
    return "\n".join(out)


def rating_of(m):
    r = m.get("rating")
    if isinstance(r, str):
        return {"loved": 5, "liked": 4, "ok": 3, "meh": 2, "no": 1}.get(r.lower())
    return r if isinstance(r, (int, float)) else None


def ideas(weeks, today):
    weeks = list(weeks.values()) if isinstance(weeks, dict) else list(weeks)
    last, best, avoid = {}, {}, {}
    for w in weeks:
        for m in w.get("meals") or []:
            if m.get("leftover_of"):
                continue
            key = re.sub(r"\(.*?\)", "", m.get("name", "")).strip()
            k = key.lower()
            if m.get("cooked") or m.get("rating") is not None:
                last[k] = max(last.get(k, ""), m.get("day", ""))
            r = rating_of(m)
            if r is not None and r >= 4:
                best[k] = (key, m)
            if r is not None and r <= 2:
                avoid[k] = key
    cutoff = (today - dt.timedelta(days=21)).isoformat()
    fav = [{"name": key, "last_cooked": last.get(k), "mins": m.get("mins"), "ingredients": m.get("ingredients")}
           for k, (key, m) in best.items() if k not in avoid and (last.get(k) or "") < cutoff]
    recent = [k for k, d in last.items() if d >= (today - dt.timedelta(days=7)).isoformat()]
    return {"favorites_due": sorted(fav, key=lambda x: x["last_cooked"] or ""), "avoid": sorted(avoid.values()),
            "cooked_last_7_days": sorted(recent)}


def have_list(arg):
    """--have: a comma list, or a JSON file holding names or an on_hand list."""
    if arg and os.path.isfile(arg):
        arg = load(arg)
    if isinstance(arg, dict):
        arg = arg.get("on_hand") or []
    if isinstance(arg, str):
        arg = [x.strip() for x in arg.split(",")]
    return [x.get("item", "") if isinstance(x, dict) else str(x) for x in arg or [] if x]


def cook(weeks, have, settings, mins=None, prices_path=None):
    weeks = list(weeks.values()) if isinstance(weeks, dict) and "meals" not in weeks else \
        [weeks] if isinstance(weeks, dict) else list(weeks)
    items, aliases, staples = table(prices_path)
    got = {canon(h, items, aliases) for h in have} | {canon(p, items, aliases) for p in as_list(settings.get("pantry"))}
    avoid = {n.lower() for n in ideas(weeks, dt.date.max)["avoid"]}
    recipes = {}
    for w in weeks:
        for m in w.get("meals") or []:
            name = re.sub(r"\(.*?\)", "", m.get("name", "")).strip()
            if m.get("leftover_of") or not m.get("ingredients") or name.lower() in avoid:
                continue
            old = recipes.get(name.lower())
            if not old or (rating_of(m) or 0, m.get("day", "")) >= (rating_of(old[1]) or 0, old[1].get("day", "")):
                recipes[name.lower()] = (name, m, w)
    out = []
    for name, m, w in recipes.values():
        if mins and (m.get("mins") or 0) > mins:
            continue
        rules = {k: settings.get(k) or w.get(k) for k in ("diet", "allergies", "dislikes")}
        if check({"start": m.get("day") or "2026-01-05", "meals": [dict(m, day=m.get("day") or "2026-01-05")], **rules}, settings)["problems"]:
            continue
        need = []
        for i in m["ingredients"]:
            n = canon(i if isinstance(i, str) else i.get("item", ""), items, aliases)
            if n and n not in staples and n not in need:
                need.append(n)
        lacking = [n for n in need if n not in got]
        # a sauce or spice is usually in the cupboard: ask about it, don't count it as a shopping trip
        maybe = [n for n in lacking if (items.get(n, {}).get("aisle") or guess_aisle(n)) == "Oils, sauces & spices"]
        missing = [n for n in lacking if n not in maybe]
        used = [n for n in need if n in got]
        if used or not missing:
            out.append({"name": name, "mins": m.get("mins"), "missing": missing, "check": maybe, "uses": used,
                        "rating": rating_of(m), "meal": m})
    out.sort(key=lambda r: (len(r["missing"]), -(r["rating"] or 3), -len(r["uses"]), r["mins"] or 999))
    return {"now": [r for r in out if not r["missing"]], "almost": [r for r in out if 0 < len(r["missing"]) <= 3],
            "note": "Matched by ingredient name, not amount: check there is enough."}


def cook_markdown(r):
    def line(x):
        bits = [f"{x['mins']} min"] if x["mins"] else []
        bits.append("need " + ", ".join(x["missing"]) if x["missing"] else "uses " + ", ".join(x["uses"]))
        if x["check"]:
            bits.append("check you have " + ", ".join(x["check"]))
        return f"- {x['name']} ({'; '.join(bits)})"
    out = []
    if r["now"]:
        out += ["**Cook now**"] + [line(x) for x in r["now"][:5]]
    if r["almost"]:
        out += ([""] if out else []) + ["**Missing a thing or two**"] + [line(x) for x in r["almost"][:5]]
    return "\n".join(out + ["", r["note"]]) if out else "No saved recipe fits what's on hand."


def learn(receipt, settings, prices_path=None):
    items, aliases, _ = table(prices_path)
    book = {k: dict(v) for k, v in (settings.get("prices") or {}).items()}
    changed, skipped = [], []
    for r in receipt.get("items", []) if isinstance(receipt, dict) else receipt:
        name = canon(r.get("item", ""), items, aliases)
        entry = {**items.get(name, {}), **book.get(name, {})}
        pack = r.get("pack") or entry.get("pack")
        try:
            price = round(float(r["price"]) / float(r.get("qty") or 1), 2)
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            price = 0
        if not name or price <= 0 or not pack:
            skipped.append({"item": r.get("item"), "why": "no price" if price <= 0 else "pack size unknown: add \"pack\""})
            continue
        was = entry.get("price")
        # compare like with like: the old price scaled to this pack size
        if was and entry.get("pack") and entry["pack"] != pack:
            n = to_unit(pack[0], unit_of(pack[1]), unit_of(entry["pack"][1]), entry)
            was = round(was * n / entry["pack"][0], 2) if n else None
        book[name] = {**book.get(name, {}), "price": price, "pack": pack}
        if "aisle" not in entry:
            book[name]["aisle"] = guess_aisle(name)
        changed.append({"item": name, "price": price, "pack": pack, "was": was})
    return {"prices": book, "changed": changed, "skipped": skipped}


def swap(week, meal_id, weeks, settings, prices_path=None):
    """Past recipes that could replace one meal, by what they add to the shopping list and the bill."""
    meals = week.get("meals") or []
    old = next((m for m in meals if m.get("id") == meal_id or m.get("name", "").lower() == str(meal_id).lower() or m.get("day") == meal_id), None)
    if not old:
        sys.exit(f"no meal {meal_id!r} in this week")
    weeks = list(weeks.values()) if isinstance(weeks, dict) and "meals" not in weeks else [weeks] if isinstance(weeks, dict) else list(weeks)
    plan = lambda m: {**week, "meals": [m if x is old else x for x in meals]}
    buy = lambda g: {x["item"] for x in g["items"] if not x["have"] and not x["staple"]}
    base = grocery(week, settings, prices_path)
    had, now = buy(base), {re.sub(r"\(.*?\)", "", x.get("name", "")).strip().lower() for x in meals}
    avoid, out, seen = {n.lower() for n in ideas(weeks, dt.date.max)["avoid"]}, [], set()
    for w in weeks:
        for r in w.get("meals") or []:
            name = re.sub(r"\(.*?\)", "", r.get("name", "")).strip()
            if r.get("leftover_of") or not r.get("ingredients") or name.lower() in avoid | now | seen:
                continue
            seen.add(name.lower())
            m = {**r, "id": old.get("id"), "day": old.get("day"), "slot": old.get("slot"), "cooked": False, "rating": None}
            if old.get("servings") and r.get("servings") and not r.get("recipe_servings"):
                m.update(recipe_servings=r["servings"], servings=old["servings"])
            trial = plan(m)
            before = set(check(week, settings)["problems"])
            if [p for p in check(trial, settings)["problems"] if p not in before]:
                continue
            g = grocery(trial, settings, prices_path)
            out.append({"name": name, "mins": r.get("mins"), "rating": rating_of(r), "add": sorted(buy(g) - had), "drop": sorted(had - buy(g)),
                        "cost": round(g["total"]["trip"] - base["total"]["trip"], 2), "meal": m})
    out.sort(key=lambda x: (len(x["add"]), x["cost"], -(x["rating"] or 3)))
    return {"replacing": old.get("name"), "options": out[:5]}


def swap_markdown(r):
    if not r["options"]:
        return "No saved recipe fits here. Suggest a new one built from what is already on the list."
    out = [f"Instead of {r['replacing']}:"]
    for x in r["options"]:
        cost = "same cost" if abs(x["cost"]) < 0.5 else f"{'+' if x['cost'] > 0 else '-'}{abs(x['cost']):.2f}"
        out.append(f"- {x['name']} ({', '.join(b for b in (str(x['mins']) + ' min' if x['mins'] else '', cost) if b)}): "
                   + (f"add {', '.join(x['add'])}" if x["add"] else "nothing new to buy") + (f"; drop {', '.join(x['drop'])}" if x["drop"] else ""))
    return "\n".join(out)


def use_first(week, settings, today):
    """Fresh food by how soon it goes off: what's on hand with a use-by date, and bought items from typical fridge life."""
    items, aliases, _ = table(None)
    h = household(week, settings)
    shop = dt.date.fromisoformat(str(h.get("shop_day") or week.get("start") or today)[:10])
    meals = [m for m in week.get("meals") or [] if not m.get("leftover_of") and not m.get("cooked")]
    rows = {}
    for oh in as_list(week.get("on_hand")):
        if isinstance(oh, dict) and oh.get("use_by"):
            rows[canon(oh["item"], items, aliases)] = (dt.date.fromisoformat(oh["use_by"][:10]), "use-by date")
    groceries = week.get("groceries")
    bought = [x["item"] for x in (groceries.get("items") if isinstance(groceries, dict) else None) or [] if x.get("bought")]
    for name in bought:
        life = next((n for k, n in PRODUCE_DAYS.items() if word_hit(name, [k])), None)
        if life and name not in rows and "frozen" not in name and "canned" not in name:
            rows[name] = (shop + dt.timedelta(days=life), "typical fridge life")
    out = []
    for name, (by, why) in rows.items():
        used = sorted(m.get("day") or "9999" for m in meals if any(word_hit(t, [name]) for t in meal_texts(m)) and (m.get("day") or "9999") >= today.isoformat())
        plan = "no meal left uses it" if not used else f"planned {used[0]}" + (", too late" if used[0] > by.isoformat() else "")
        out.append({"item": name, "by": by.isoformat(), "days": (by - today).days, "from": why, "plan": plan, "act": not used or used[0] > by.isoformat()})
    return sorted(out, key=lambda x: (x["days"], x["item"]))


def use_first_markdown(rows):
    if not rows:
        return "Nothing fresh to rush. Mark groceries as bought, or add use-by dates to what's on hand."
    when = lambda n: "past its date" if n < 0 else "today" if n == 0 else "tomorrow" if n == 1 else f"in {n} days"
    return "\n".join(["**Use first**"] + [f"- {'**' if x['act'] else ''}{x['item']}{'**' if x['act'] else ''}: {when(x['days'])} ({x['plan']})" for x in rows[:8]]
                     + ["", "Fridge times are typical ones: look and smell first, and when in doubt throw it out."])


def new(start, settings):
    d = dt.date.fromisoformat(start)
    monday = d - dt.timedelta(days=d.weekday())
    iso = monday.isocalendar()
    h = household({}, settings)
    return {"week": f"{iso[0]}-W{iso[1]:02d}", "start": monday.isoformat(),
            "end": (monday + dt.timedelta(days=6)).isoformat(),
            "days": [(monday + dt.timedelta(days=i)).isoformat() for i in range(7) if monday + dt.timedelta(days=i) >= d],
            **{k: h.get(k) for k in ("people", "budget", "currency", "diet", "allergies", "dislikes", "pantry")},
            "meals": [], "groceries": [], "status": "draft"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["new", "check", "list", "prep", "ideas", "cook", "learn", "swap", "use-first"])
    ap.add_argument("--meal")
    ap.add_argument("--weeks")
    ap.add_argument("week", nargs="?")
    ap.add_argument("--start")
    ap.add_argument("--settings")
    ap.add_argument("--prices")
    ap.add_argument("--md", action="store_true")
    ap.add_argument("--today")
    ap.add_argument("--have", default="")
    ap.add_argument("--mins", type=int)
    a = ap.parse_args()
    settings = load(a.settings)
    if a.cmd == "new":
        print(json.dumps(new(a.start or dt.date.today().isoformat(), settings), indent=1))
        return
    if not a.week:
        sys.exit("give the week JSON file")
    week = load(a.week)
    if a.cmd == "ideas":
        r = ideas(week, dt.date.fromisoformat(a.today) if a.today else dt.date.today())
        if a.md:
            print(("Favorites due again: " + ", ".join(f"{f['name']} (last {f['last_cooked'] or 'a while ago'})" for f in r["favorites_due"]) + "."
                   if r["favorites_due"] else "No favorites due yet.") + (f" Leave out: {', '.join(r['avoid'])}." if r["avoid"] else ""))
        else:
            print(json.dumps(r, indent=1, ensure_ascii=False))
        return
    if a.cmd == "cook":
        r = cook(week, have_list(a.have), settings, a.mins, a.prices)
        print(cook_markdown(r) if a.md else json.dumps(r, indent=1, ensure_ascii=False))
        return
    if a.cmd == "learn":
        r = learn(week, settings, a.prices)
        if a.md:
            out = [f"- {c['item']}: {c['price']:.2f}" + (f" (was {c['was']:.2f})" if c["was"] and c["was"] != c["price"] else "") for c in r["changed"]]
            out += [f"- {s['item']}: skipped, {s['why']}" for s in r["skipped"]]
            print("\n".join(out) or "Nothing to learn from this receipt.")
        else:
            print(json.dumps(r, indent=1, ensure_ascii=False))
        return
    if a.cmd in ("swap", "use-first"):
        if a.cmd == "swap":
            if not (a.meal and a.weeks):
                sys.exit("swap needs --meal ID and --weeks weeks.json")
            r, show = swap(week, a.meal, load(a.weeks), settings, a.prices), swap_markdown
        else:
            r, show = use_first(week, settings, dt.date.fromisoformat(a.today) if a.today else dt.date.today()), use_first_markdown
        print(show(r) if a.md else json.dumps(r, indent=1, ensure_ascii=False))
        return
    if a.cmd == "prep":
        p = prep(week)
        print(prep_markdown(p) if a.md else json.dumps(p, indent=1, ensure_ascii=False))
        return
    if a.cmd == "check":
        print(json.dumps(check(week, settings), indent=1, ensure_ascii=False))
    else:
        g = grocery(week, settings, a.prices)
        print(markdown(g) if a.md else json.dumps(g, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
