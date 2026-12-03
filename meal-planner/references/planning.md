# Planning a week of meals

Read before the first plan in a conversation.

## The shape of a good week

- **5 cooked nights, 2 leftover nights** by default. One cooked meal makes 4 servings for 2 people, and the leftovers become lunch or a later dinner. For 1 person, 4 cooked nights; for 4+, cook bigger and keep 1 leftover night.
- **Sunday is clear-the-fridge night**: fried rice, frittata, grain bowl, quesadillas or soup from whatever is left. It soaks up skipped meals and stops waste.
- **Weeknights within the time limit** (default 40 minutes, hands-on plus cooking). Longer cooks (roasts, braises, big batch chili) go on the weekend and feed a weeknight too.
- **Vary the protein and the cuisine**: no protein more than twice in a row, no two neighbouring nights from the same cuisine unless asked.

## Low waste

- **Every perishable is used up or planned.** If a meal uses half a bunch of cilantro, another meal uses the other half. Herbs, spinach, cream, tortillas and half-cans are the usual leftovers: plan the second use on purpose.
- **Buy by the pack.** `meals.py list` shows the pack you must buy ("buy a pack of 12"); if most of a pack is left, use more of it in another meal or swap to a smaller format (frozen, canned, bulk bin).
- **Cook extra on purpose.** Double rice on Monday for Thursday's fried rice; roast a whole chicken Sunday for wraps on Monday and soup on Tuesday.
- **Freshness order** after a shop: days 1–2 fish, seafood, berries, soft herbs, salad greens, mushrooms; days 3–4 chicken (or freeze it on day 1), spinach, zucchini, peppers; days 5–7 root veg, cabbage, eggs, frozen, canned and dry goods.

## Cheaper without feeling cheap

Biggest wins first:
1. **Swap the protein**: chicken thighs for breasts, ground turkey for beef, eggs, canned beans, lentils, tofu. Two meatless nights a week cut most budgets by a fifth.
2. **Frozen and canned** for vegetables out of season, berries, peas, corn and fish: same nutrition, no waste.
3. **Store brand** on staples (rice, pasta, canned goods, dairy, spices).
4. **Cheap stretchers**: rice, potatoes, oats, pasta, cabbage, carrots, onions, bananas.
5. **Use what's on sale** if the user mentions a flyer or deal; build one or two meals around it.

Over budget? Replace the single priciest line first (`meals.py list` → `top`), not a little bit everywhere. Example: salmon ($10.99) → canned tuna cakes ($2.58) saves more than trimming ten produce lines.

## Diet swaps

| Diet / allergy | Out | Good swaps |
|---|---|---|
| Vegetarian | meat, fish, fish sauce, gelatin, meat broth | beans, lentils, eggs, paneer, tofu, vegetable broth |
| Vegan | the above plus dairy, eggs, honey | tofu, tempeh, chickpeas, coconut milk, nutritional yeast, maple syrup |
| Pescatarian | meat | fish, shrimp, eggs, beans |
| Halal | pork, alcohol, non-halal meat | halal-certified meat, or vegetarian meals |
| Hindu / no beef | beef | chicken, lamb, paneer, lentils |
| Gluten-free | wheat, barley, rye, regular soy sauce, most bread, pasta, couscous | rice, potatoes, corn tortillas, rice noodles, tamari, gluten-free pasta |
| Dairy-free | milk, cheese, butter, cream, yogurt, ghee | olive oil, coconut milk, oat milk, dairy-free yogurt |
| Nut allergy | peanuts and/or tree nuts, pesto, satay, many Asian sauces and granolas | seeds (sunflower, pumpkin) if safe, nut-free pesto |
| Low-carb | rice, pasta, bread, potatoes, sugar | cauliflower rice, zucchini noodles, lettuce wraps, extra veg |

Hidden sources: soy sauce (wheat), Worcestershire (anchovy), curry and kimchi pastes (shrimp, fish), Parmesan (animal rennet), pesto (pine nuts, cheese), naan (yogurt, egg), Caesar dressing (anchovy, egg), marshmallows (gelatin). `meals.py check` warns about these.

## The meal record

```json
{"id": "m3", "day": "2026-12-09", "slot": "dinner", "name": "Black bean tacos", "servings": 2, "mins": 20,
 "ingredients": [{"item": "black beans", "qty": 1, "unit": "can"}, {"item": "corn tortillas", "qty": 6},
                 {"item": "avocado", "qty": 1}, {"item": "cumin", "qty": 1, "unit": "tsp"}, {"item": "salt", "unit": "to taste"}],
 "steps": ["Warm beans with cumin and a splash of water, mash half", "Char tortillas in a dry pan", "Fill with beans, avocado, salsa"],
 "cooked": false}
```

- `item`: the everyday name you'd see on a shelf ("chicken thighs", "baby spinach", "canned chickpeas"), no prep words needed.
- `qty` + `unit`: amounts for this meal's `servings`. Units: g, kg, oz, lb, ml, l, tsp, tbsp, cup, can, clove, bunch, head, slice, fillet, or none for a count ("2 carrots"). "to taste" for seasoning.
- If the recipe is written for a different number of servings, add `recipe_servings` and `meals.py` scales it.
- `slot`: breakfast, lunch, dinner or snack. Plan only the slots they asked for.
- `est` on an ingredient: a price the user gave or a store showed, in their currency; it wins over the table.
- Steps: 3–6, each one action, with times where they matter. Not a blog post.
