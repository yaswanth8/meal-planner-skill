# Cheapest store and online orders

Grocery prices differ most on a few lines and barely at all on the rest. Checking every item burns the user's searches and messages to save cents, so check only what matters.

## Which lines to check

Take the `top` list from `meals.py list` (the five priciest lines) and keep the ones over about $4 that vary by store: meat and fish, cheese, oils, coffee, nuts, baby and pet items, big packs. Skip produce and store-brand staples unless the user asks: they are close everywhere and change weekly.

## Which stores

The ones the user can reach: `stores` and `zip` in `meta/settings`, or a store they mention. If neither is known, compare the big US ones that publish online prices (Walmart, Kroger family, Target, Aldi, Costco; Amazon Fresh or Whole Foods if they order online) and ask at the end, in one line, which ones are near them so next time is sharper. Outside the US use the country's biggest chains (UK: Tesco, Sainsbury's, Aldi, Lidl, Asda; India: BigBasket, Blinkit, Zepto, DMart, Amazon Fresh; Canada: Walmart, No Frills, Costco).

## How

**With the price-watch skill installed** (it appears in the skills list): for each chosen line, follow price-watch's search budget and rules (pin the exact item and size, two searches, confirm at most three pages, never report an undated snippet as today's price). One line per item, not a full price-watch report.

**Without it**: one search per line, `<item> <size> price <store1> <store2> <month year>`, and read prices only from dated results or the store's own page.

Grocery prices online often depend on the store location and change weekly. Say "online price, <date>", never "in-store price".

## The answer

One recommendation, not a matrix:

```
Cheapest for this list: Aldi, about $54 (vs ~$63 at Kroger, ~$61 at Walmart).
The difference is mostly salmon ($7.49 vs $10.99) and olive oil ($5.29 vs $7.99).
Costco only pays off for the olive oil and rice if you'd use the big packs within 2 months.
```

Suggest a second store only when it saves more than about $5 on this trip. For items they buy every week, offer once: "Want me to watch salmon and coffee and tell you when they drop?" and hand that to price-watch's watch flow (or note it in `meta/settings.watch` if price-watch isn't installed).

## Online orders

With a browser tool, you may fill a grocery cart from the list on a store site the user is signed in to. Before checkout always stop and show: store, every substitution, item count, subtotal, fees, tip, total, delivery slot and address. Place the order only after the user says yes to that summary in the chat. Never pick substitutions for an item that matters for an allergy; choose "no substitution" for those. Never enter or save card details yourself.
