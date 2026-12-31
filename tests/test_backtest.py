"""Back-test: everyday cases the 1.2.0 release got wrong, plus the commands added in 1.3.0."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILL_ROOT") or Path(__file__).resolve().parent.parent)
SCRIPTS = ROOT / "meal-planner" / "scripts"


def run(script, *args, stdin=None, **files):
    """Run a script in a fresh folder holding `files` (name__ext=content); return its text."""
    with tempfile.TemporaryDirectory() as d:
        for name, content in files.items():
            text = content if isinstance(content, str) else json.dumps(content)
            (Path(d) / name.replace("__", ".")).write_text(text)
        r = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], cwd=d, input=stdin,
                           capture_output=True, text=True)
        out = r.stdout + "".join(p.read_text() for p in Path(d).glob("*.ics"))
        return out if r.returncode in (0, 1) and out else out + r.stderr


def data(*args, **kw):
    return json.loads(run(*args, **kw))


class Allergens(unittest.TestCase):
    def problems(self, allergy, item):
        return data("meals.py", "check", "w.json", w__json={"start": "2027-01-04", "allergies": [allergy], "meals": [
            {"id": "m1", "day": "2027-01-04", "name": "x", "mins": 20, "ingredients": [{"item": item, "qty": 1}]}]})["problems"]

    def test_must_be_caught(self):
        for allergy, item in (("seafood", "salmon"), ("nuts", "peanuts"), ("gluten", "barley"), ("wheat", "udon"),
                              ("gluten", "lasagna sheets"), ("egg", "aioli"), ("dairy", "halloumi"), ("shellfish", "calamari")):
            with self.subTest(allergy=allergy, item=item):
                self.assertTrue(self.problems(allergy, item))

    def test_must_not_be_flagged(self):
        for allergy, item in (("dairy", "butter beans"), ("dairy", "coconut milk"), ("nuts", "nutmeg"),
                              ("gluten", "rice noodles"), ("egg", "eggplant")):
            with self.subTest(allergy=allergy, item=item):
                self.assertFalse(self.problems(allergy, item))


def meal(i, day, name, *items, **kw):
    return {"id": i, "day": day, "name": name, "servings": 2, "mins": 25, "ingredients": [{"item": x, "qty": q, "unit": u} for x, q, u in items], **kw}


WEEK = {"start": "2027-01-04", "people": 2, "allergies": ["peanut"], "shop_day": "2027-01-03",
        "on_hand": [{"item": "spinach", "qty": 2, "unit": "cup", "use_by": "2027-01-05"}],
        "groceries": {"items": [{"item": "salmon", "bought": True}, {"item": "mushroom", "bought": True}]},
        "meals": [meal("m1", "2027-01-04", "Salmon rice bowl", ("salmon", 1, "lb"), ("rice", 1, "cup")),
                  meal("m2", "2027-01-07", "Spinach pasta", ("pasta", 8, "oz"), ("spinach", 2, "cup"), ("mushroom", 8, "oz"))]}
PAST = [{"start": "2026-12-01", "meals": [
    meal("a", "2026-12-01", "Mushroom fried rice", ("rice", 1, "cup"), ("mushroom", 4, "oz"), rating=5),
    meal("b", "2026-12-02", "Satay noodles", ("peanut butter", 2, "tbsp"), ("noodles", 8, "oz"))]}]


class Features(unittest.TestCase):
    def test_swap_uses_their_recipes_and_respects_the_allergy(self):
        out = run("meals.py", "swap", "w.json", "--meal", "m1", "--weeks", "p.json", "--md", w__json=WEEK, p__json=PAST)
        self.assertIn("Mushroom fried rice", out)
        self.assertNotIn("Satay", out)

    def test_use_first_names_what_will_spoil_before_its_meal(self):
        out = run("meals.py", "use-first", "w.json", "--today", "2027-01-05", "--md", w__json=WEEK)
        self.assertRegex(out, r"spinach.*too late")
        self.assertLess(out.index("spinach"), out.index("mushroom"))


if __name__ == "__main__":
    unittest.main()
