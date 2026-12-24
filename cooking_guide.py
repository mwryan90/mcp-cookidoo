"""
Cooking Guide

Which time, temperature and speed to use for what, and what is unsafe, for the model that writes
a recipe. Facts only, in our own words. Where they come from: docs/cooking-settings.md.
"""

from devices import Device

SETTINGS = """\
WHICH SETTINGS TO USE
Read as time/temperature/speed; R is reverse. Too little can be fixed, too much can't: take the \
lower time and say what done looks like and what to add ("chop 3 more seconds if needed"). For \
food safety it is the other way round: see SAFETY. Time depends on amount, size and ripeness. \
Doubling the amount does not double the time: chop, mill, whip and brown in batches instead; \
heating a fuller bowl takes longer. About 1 litre from cold needs 10 to 12 min to reach 100, and \
the time runs from the start: add that, or use hot liquid.
For anything not listed, or a dish you are unsure of, don't guess: search_recipes for two or \
three similar recipes, read them with get_recipe_details and use the settings they agree on for a \
similar amount.

Chop and grate (dry bowl first, wet later; scrape down after)
- Onion, halved: 100 to 350 g 3 to 5 s/5; 400 to 500 g quartered 5 to 6 s/5. Longer is mush.
- Garlic, ginger, chilli alone, up to 20 g: 3 s/7 or 8, scrape down, repeat; 25 to 70 g 3 s/5. \
Herbs, dry leaves: 10 to 25 g 4 to 6 s/6.
- Carrot and other firm vegetables in 3 to 4 cm pieces: 200 to 450 g 4 to 6 s/5. Potato 200 to \
500 g 4 to 7 s/5. Celery, capsicum 3 to 5 s/5. Mushrooms 400 g 4 to 5 s/5.
- Cabbage in pieces, no core, 200 to 400 g 2 to 4 s/5 coarse, 6 to 8 s/5 fine. Slaw 400 g 3 s/4, \
check, repeat. Cauliflower florets to rice 300 to 500 g 3 to 5 s/5.
- Parmesan and other hard cheese, no rind, pieces of 1.5 cm at most: 50 to 100 g 10 s/10, 150 g \
15 s/10; more in batches. Cheddar, Gruyère 70 to 300 g in 3 cm pieces, cold: 5 to 10 s/7. \
Mozzarella 100 to 300 g, torn, 3 to 5 s/5.
- Fresh breadcrumbs, 100 g bread in 3 cm pieces: 5 to 10 s/6 coarse, 10 to 20 s/7 fine.
- Nuts, 100 to 200 g. Coarse: almonds, hazelnuts 3 to 5 s/6; cashews, peanuts 3 to 5 s/5; \
walnuts, pecans 2 to 5 s/4. Meal: 6 to 10 s/7, walnuts 4 to 7 s/6; longer turns to paste.
- Chocolate in pieces, 70 to 200 g: coarse 3 s/7; fine, dark 10 s/8, milk or white 6 s/8.
- Raw meat, no sinew, 3 cm cubes, partly frozen (firm, not solid), 300 g a batch: beef, lamb 10 \
to 13 s/8; pork 8 to 10 s/6; chicken 5 to 6 s/6. Tender cooked chicken, drained, to shred: 500 g \
3 to 4 s/R/4; cooked pork 6 s/R/3.
Mill and crush (bowl completely dry)
- Sugar to icing sugar: 100 g 12 s/10, 200 g 18 s/10. Citrus zest with 100 g sugar 10 to 15 s/10.
- Whole spices 20 to 30 g 20 to 60 s/9. Grain or pulses to flour, at most 250 g: 50 s to 1 \
min/10; rice 100 to 150 g 90 s/10.
- Ice cubes, separate, 200 to 500 g 3 to 8 s/5. Sorbet from frozen fruit: recipes differ too \
much, follow a Cookidoo one, softened 5 to 10 min first, in stages, scraping down with the \
machine stopped. Frozen berries eaten uncooked: see SAFETY.
Mix, whip, knead
- Whip cream: cold, butterfly whisk, speed 3, 200 to 600 g: preset 20 to 30 s, then a few seconds \
at a time to the peaks wanted, usually 30 to 90 s in all. Say to watch it: it becomes butter.
- 4 egg whites: spotless dry bowl, butterfly whisk, 3 to 5 min/3.5, meringue at 37. Stop at the \
peaks wanted.
- Soft butter and sugar 1 to 2 min/4, scrape down halfway. Cake batter: once flour is in, 10 to \
20 s/4 to 5, no longer, or it turns tough; fold flour into a whisked sponge 5 s/3, then by hand. \
Pancake batter 10 to 20 s/5.
- Shortcrust: cold butter and flour 10 s/6 to crumbs, then water 5 to 10 s/4 or 5, until it just \
clumps. Scones: crumbs, then dough mode 20 to 30 s.
- Yeast in liquid 2 min/37/1, never hotter. Dough mode: bread and pizza (500 g flour) 2 to 3 min, \
soft enriched dough such as brioche 5 to 10 min, pasta 2 min. At most 1 kg of dough, about 600 g \
flour.
- Mayonnaise, 1 egg and 250 g oil: 90 s to 2 min/4, the oil poured slowly onto the closed lid. \
Dressing 20 s/5.
Cook
- Soften onion in 20 to 30 g fat: 3 min/120/1; with more vegetables 5 min. Golden onions 10 to 15 \
min/120/R/1. Spices in the fat 1 to 2 min/120/1.
- Vegetable soup, 2 to 3 cm pieces: with 500 g water or more 20 min/100/1. Tender first, then \
blend (see SAFETY).
- Sauce or curry with 500 to 800 g chicken in 3 cm pieces: 15 to 20 min/100/R/soft or 1; 8 to 10 \
min when the sauce is hot already. Reverse does not save small or tender pieces: use speed \
"soft", large pieces, or cook them in the simmering basket or Varoma.
- Mince: up to 400 g 5 to 6 min/120/R/soft, break up, then in sauce 15 to 20 min/100/R/1. For \
coarse mince cook it in the simmering basket.
- Tough cuts at 98/R/soft, covered with liquid, until a fork goes in easily: stewing beef (chuck) \
in 3 to 4 cm cubes 1 h 30 to 2 h; cheeks, shin, short rib, pork shoulder 3 to 4 h. One setting is \
99 min at most: use two or three settings and have the liquid checked in between.
- Risotto, 320 g Arborio rice: rice in the fat 3 min/120/R/1, wine 1 min/100/R/1, 700 to 750 g \
hot stock 13 to 15 min/100/R/1, scrape the base first, rest 2 min.
- White rice in the simmering basket, 300 to 350 g rinsed, 1000 g water: 18 to 20 min/100/4. \
Pasta, 300 g: 1200 g water 12 min/100/1 until it boils, then packet time/100/R/soft or 1.
- Red lentils in a soup or curry 12 to 15 min/100/R/1 once it is hot. Brown lentils 250 g, soaked \
2 h, 780 g water: 30 min/100/R/soft. Porridge, 80 g rolled oats, 430 g milk and water: 12 \
min/90/R/2.
- White sauce, 500 g milk, 40 g butter, 40 g flour: 7 min/90/4. Custard, 500 g milk, 2 eggs, 30 g \
cornflour: 7 min/90/4. Eggs without starch (curd, hollandaise): 80 at most, or they scramble.
- Melt chocolate, chopped first: 200 g 3 to 4 min/50/2, bowl dry. Milk to 80 to 85 at speed 2 or \
3; it boils over easily.
- Jam at 100, bowl at most half full, a tested ratio of fruit and sugar.
Steam (speed 1; count from cold water)
- 500 g water lasts 30 min; add 250 g for each further 15 min or part of it. Leave some slits \
open.
- Varoma: broccoli florets 400 to 800 g 15 to 22 min, cauliflower florets 400 to 900 g 20 to 25, \
whole green beans 400 to 800 g 15 to 30, zucchini in 1 cm slices 600 to 800 g 20 to 25, carrot in \
5 mm slices 550 to 800 g 25 to 30, potato in 2 to 3 cm pieces 700 to 1000 g 20 to 35.
- Fish fillets, 2 or 3 of 150 g, 2 to 2.5 cm thick: 12 to 18 min, frozen 5 more. Chicken breasts, \
2 or 3, 500 g in all, 15 to 20; 4 or 5, 800 g on two levels, 20 to 25; thigh fillets 800 g 20 to \
22. Meatballs the size of an apricot, 500 g, 20. Dumplings with raw filling 17 to 20. Eggs from \
the fridge, up to 6 large in the simmering basket: 10 to 11 soft, 14 to 15 hard.
"""

_SAFETY = """\
SAFETY, on the {device}. These override any recipe you copy from
- Bowl at most 2.2 litres with everything in it, later additions too; less for what foams (milk, \
pasta, pulses, jam).
- Soups, stews, casseroles and jams: 100 at most, speed 1 or 2, and nothing blocking the lid \
opening. Thick sauces and custard at speed 4 stay at 90. 120 is for frying in fat, not for \
liquids. No deep frying, and never heat an empty bowl or oil on its own: put the onion or garlic \
in with it.
- {blend}
- Never turbo on hot food. Let hot food cool, or take it out, before chopping above speed 6.
- Butterfly whisk: speed 4 at most, no dough, turbo or blend, 100°C at most, nothing hard or in \
chunks with it. Say when to insert it and when to remove it.
- {lid}
- Hard or frozen pieces no bigger than an ice cube. Batches: hard cheese 150 g, dates 200 g, \
grain 250 g{browning}. No bones, fruit stones or solidly frozen meat. Spatula only with the \
machine stopped.
- Chicken, turkey and anything with mince: say to check that the thickest part has reached 75°C \
for 30 seconds and to cook on if not; colour proves nothing. After raw meat, wash the bowl, blade \
and lid before anything eaten raw.
- Kidney beans: use tinned. Dried ones are poisonous until boiled: soak 5 h or more, discard the \
water, then boil briskly in fresh water for 10 min counted from a full boil, best on the stove; \
in the Thermomix 25 min/100 from cold. Never slow-cook or simmer them before that.
- Frozen berries eaten uncooked (sorbet, smoothie): New Zealand advises heating them first, over \
85°C for 1 min, or to the boil. Say so when eggs stay raw or runny. Leftovers: in the fridge \
within 2 hours, reheat once until piping hot.
- Modes that can't be preset (slow cook, sous vide, fermentation, sugar stages, thicken, open \
cooking): offer the manual equivalent if there is a safe one, otherwise point the user to a \
Cookidoo recipe. Never imitate caramel or high heat with manual settings.
"""

_LIDS = {
    "TM7": "The lid cap stays on, except under the Varoma. The TM7 has no measuring cup or splash "
    "guard and nothing goes on the lid instead: leave such words out.",
    "TM6": "At 95 or hotter never leave the measuring cup in the lid (New Zealand recall, 2022: "
    'scalding). Write "placing simmering basket instead of measuring cup onto mixing bowl lid". '
    'That goes for frying too. With the basket in use inside: "without measuring cup". '
    "Measuring cup in for chopping and blending.",
}
_LIDS["TM5"] = (
    f"{_LIDS['TM6']}\n- The TM5 takes manual settings up to 120 only. Dough mode, turbo, blend "
    "mode and steaming can't be preset: write them as words for the cook to set by hand."
)


def cooking_guide(device: Device) -> str:
    """The settings and safety part of get_recipe_guide for a device."""
    blend = (
        "Blend hot soup with the measuring cup in: preset 1 min at speed 4 and tell the cook to "
        "turn the speed up gradually to 8 by hand. Never preset a high speed on hot food."
        if device == "TM5"
        else 'Blend hot soup in blend mode, {"mode": "blend", "time": 60, "speed": "8"}: it '
        "raises the speed gradually. Never start at a high manual speed."
    )
    return f"{SETTINGS}\n" + _SAFETY.format(
        device=device,
        blend=blend,
        lid=_LIDS[device],
        browning=", meat for browning mode 100 to 250 g with 10 to 50 g oil in a dry bowl"
        if device == "TM7"
        else "",
    )
