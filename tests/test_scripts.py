"""Tests for the meal-planner scripts. Run: python3 -m unittest discover tests -v"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "meal-planner" / "scripts"
WEEK = ROOT / "evals" / "files" / "week.json"


def run(*args):
    return subprocess.run([sys.executable, "-I", str(SCRIPTS / "meals.py"), *map(str, args)],
                          capture_output=True, text=True, check=True).stdout


def week_file(week):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump(week, f)
    f.close()
    return f.name


def meal(mid, day, name, ingredients, **kw):
    return {"id": mid, "day": day, "slot": "dinner", "name": name, "servings": 2, "mins": 25,
            "ingredients": [{"item": i, "qty": 1} if isinstance(i, str) else i for i in ingredients], **kw}


class Check(unittest.TestCase):
    def check(self, meals, **week):
        return json.loads(run("check", week_file({"start": "2026-12-07", "meals": meals, **week})))

    def test_sample_week_is_clean(self):
        r = json.loads(run("check", WEEK))
        self.assertTrue(r["ok"], r["problems"])
        self.assertEqual(r["stats"]["leftovers"], 1)

    def test_allergen_found_hidden_and_plural(self):
        r = self.check([meal("m1", "2026-12-07", "Stir fry", ["peanuts", "soy sauce"])], allergies=["peanut", "gluten"])
        self.assertFalse(r["ok"])
        text = " ".join(r["problems"])
        self.assertIn("peanut", text)
        self.assertIn("wheat (soy sauce)", text)

    def test_lookalikes_are_not_allergens(self):
        r = self.check([meal("m1", "2026-12-07", "Squash curry",
                             ["butternut squash", "coconut milk", "eggplant", "nutmeg", "peanut butter"])],
                       allergies=["milk", "egg", "tree nut"])
        self.assertTrue(r["ok"], r["problems"])

    def test_diets(self):
        meals = [meal("m1", "2026-12-07", "Pasta", ["bacon", "spaghetti"]),
                 meal("m2", "2026-12-08", "Tofu bowl", ["tofu", "vegetable broth", "rice noodles", "tamari"])]
        r = self.check(meals, diet=["vegetarian", "gluten-free"])
        text = " ".join(r["problems"])
        self.assertIn("bacon", text)
        self.assertIn("spaghetti", text)
        self.assertNotIn("Tofu bowl", text)

    def test_hidden_ingredient_warning(self):
        r = self.check([meal("m1", "2026-12-07", "Thai curry", ["red curry paste"])], diet=["vegetarian"])
        self.assertTrue(any("shrimp paste" in w for w in r["warnings"]))

    def test_slow_weeknight_late_fish_and_budget(self):
        meals = [meal("m1", "2026-12-08", "Roast", ["whole chicken"], mins=90),
                 meal("m2", "2026-12-12", "Salmon", [{"item": "salmon", "qty": 2, "unit": "lb"}])]
        r = self.check(meals, budget=10)
        w = " ".join(r["warnings"])
        self.assertIn("90 min on a weeknight", w)
        self.assertIn("5 days old", w)
        self.assertIn("over the 10 budget", w)

    def test_missing_leftover_source(self):
        r = self.check([{"id": "m2", "day": "2026-12-08", "name": "Leftovers", "leftover_of": "m9"}])
        self.assertTrue(any("not in the plan" in w for w in r["warnings"]))


class Groceries(unittest.TestCase):
    def test_merge_convert_and_packs(self):
        g = json.loads(run("list", WEEK))
        items = {x["item"]: x for x in g["items"]}
        self.assertEqual(items["garlic"]["amount"], "7 cloves")
        self.assertEqual(items["garlic"]["packs"], 1)
        self.assertEqual(items["spinach"]["packs"], 2)            # 6 cups = 6 oz -> two 5 oz bags
        self.assertEqual(items["tortilla"]["item"], "tortilla")    # "corn tortillas" folded in
        self.assertEqual(items["egg"]["pack"], "pack of 12")
        self.assertTrue(items["rice"]["have"])                     # pantry
        self.assertTrue(items["salt"]["staple"])
        self.assertEqual(sorted(items["onion"]["meals"]), ["m1", "m3"])
        self.assertNotIn("m2", sum((x["meals"] for x in g["items"]), []))  # leftovers buy nothing

    def test_totals_skip_pantry_and_staples(self):
        g = json.loads(run("list", WEEK))
        buy = [x for x in g["items"] if not x["have"] and not x["staple"]]
        self.assertAlmostEqual(g["total"]["trip"], round(sum(x["trip"] for x in buy), 2), places=2)
        self.assertLess(g["total"]["used"], g["total"]["trip"])
        self.assertEqual(g["top"][0]["trip"], max(x["trip"] for x in buy))

    def test_scaling_mixed_units_and_given_price(self):
        week = {"start": "2026-12-07", "units": "metric", "currency": "EUR", "meals": [
            meal("m1", "2026-12-07", "Soup", [{"item": "carrots", "qty": 300, "unit": "g"},
                                              {"item": "carrot", "qty": 2},
                                              {"item": "saffron", "qty": 1, "unit": "pinch", "est": 4.5}],
                 servings=4, recipe_servings=2)]}
        g = json.loads(run("list", week_file(week)))
        items = {x["item"]: x for x in g["items"]}
        self.assertEqual(items["carrot"]["amount"], "884 g")   # (300 g + 2 x 2.5 oz) x 2
        self.assertEqual(items["saffron"]["trip"], 4.5)
        self.assertIn("in USD", g["note"])
        self.assertEqual(items["carrot"]["trip"], 0)            # no USD table prices on a EUR list
        self.assertEqual(g["total"]["trip"], 4.5)

    def test_markdown(self):
        md = run("list", WEEK, "--md")
        self.assertIn("**Produce**", md)
        self.assertIn("- [ ] Egg: 3 (buy a pack of 12)", md)
        self.assertIn("Check you have:", md)
        self.assertIn("of your $90 budget", md)

    def test_new(self):
        w = json.loads(run("new", "--start", "2026-12-09"))
        self.assertEqual(w["start"], "2026-12-07")
        self.assertEqual(w["week"], "2026-W50")
        self.assertEqual(w["days"][0], "2026-12-09")
        self.assertEqual(w["people"], 2)


class Update(unittest.TestCase):
    def test_check_update_is_quiet_offline(self):
        out = subprocess.run([sys.executable, "-I", str(SCRIPTS / "check_update.py")], capture_output=True, text=True,
                             timeout=30, env={"HTTPS_PROXY": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9"})
        self.assertEqual(out.returncode, 0)
        self.assertEqual(out.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
