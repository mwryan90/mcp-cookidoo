"""
Recipe Guide

How Cookidoo writes its own recipes, for the model that writes one: rules, and an example that
the tests put through generate_recipe_structure. The example is ours, not a Cookidoo recipe.
"""

import json

from cooking_guide import cooking_guide
from devices import Device

_EXAMPLE = {
    "name": "Tomato Soup with Parmesan Toasts",
    "ingredients": [
        "60 g Parmesan cheese, cut into pieces (1.5 cm)",
        "1 garlic clove",
        "1 brown onion, cut into halves",
        "30 g olive oil",
        "800 g ripe tomatoes, cut into quarters",
        "400 g water",
        "1 tsp salt",
        "2 pinches ground black pepper",
        "4 slices sourdough bread",
        "60 g cooking cream",
    ],
    "steps": [
        "Preheat oven to 200°C. Line a baking tray (30 x 40 cm) with baking paper and set aside.",
        {
            "text": "Place Parmesan cheese into mixing bowl and grate {settings}. Transfer into a "
            "bowl and set aside.",
            "settings": [{"time": 10, "speed": "10"}],
            "ingredients": [
                {
                    "text": "Parmesan cheese",
                    "ingredient": "60 g Parmesan cheese, cut into pieces (1.5 cm)",
                }
            ],
        },
        {
            "text": "Place garlic and onion into mixing bowl and chop {settings}. Scrape down "
            "sides of mixing bowl with spatula.",
            "settings": [{"time": 5, "speed": "5"}],
            "ingredients": [
                {"text": "garlic", "ingredient": "1 garlic clove"},
                {"text": "onion", "ingredient": "1 brown onion, cut into halves"},
            ],
        },
        {
            "text": "Add oil and sauté {settings}{lid}.",
            "settings": [{"time": 180, "temperature": "120", "speed": "1"}],
            "ingredients": [{"text": "oil", "ingredient": "30 g olive oil"}],
        },
        {
            "text": "Add tomatoes, water, salt and pepper and cook {settings}{lid}.",
            "settings": [{"time": 1200, "temperature": "100", "speed": "1"}],
            "ingredients": [
                {"text": "tomatoes", "ingredient": "800 g ripe tomatoes, cut into quarters"},
                {"text": "water", "ingredient": "400 g water"},
                {"text": "salt", "ingredient": "1 tsp salt"},
                {"text": "pepper", "ingredient": "2 pinches ground black pepper"},
            ],
        },
        {
            "text": "Meanwhile, place bread onto prepared tray and sprinkle with reserved "
            "Parmesan cheese. Bake for 8 minutes (200°C) or until golden and crisp.",
            "ingredients": [
                {"text": "bread", "ingredient": "4 slices sourdough bread"},
                {
                    "text": "reserved Parmesan cheese",
                    "ingredient": "reserved grated Parmesan cheese",
                },
            ],
        },
        {
            "text": "{cup}Add cream and blend {settings} until smooth.",
            "settings": [{"mode": "blend", "time": 60, "speed": "8"}],
            "ingredients": [{"text": "cream", "ingredient": "60 g cooking cream"}],
        },
        "Divide soup between bowls and serve hot with Parmesan toasts.",
    ],
    "servings": 4,
    "prep_time": 15,
    "total_time": 40,
    "hints": [
        "You will need: oven, baking tray (30 x 40 cm), baking paper and bowl.",
        "Store cooled soup in a sealable container in the refrigerator for up to 3 days.",
        "Use vegetable stock in place of the water for a fuller flavour.",
    ],
}

GUIDE = """\
How to write a recipe that looks and cooks like Cookidoo's own. Write it in the user's language, \
with the words Cookidoo uses there.

INGREDIENTS: everything the cook gathers before starting
- One per line, in the order the steps use them: amount, unit, name, then preparation after a \
comma: "1 brown onion, cut into halves", "40 g Parmesan cheese, cut into pieces (1.5 cm)".
- Grams for whatever is weighed into the bowl, liquids too ("500 g water", not ml or cups), so the \
cook can use the Thermomix scale. tsp, tbsp, pinch and counts for the rest.
- Put the cutting in the ingredient line and only what the Thermomix can't take whole; it chops.
- List water, oil for greasing and garnishes as well. An ingredient used in several places is one \
line with the total ("530 g water") or one line per use. Custom recipes have no section headings.

STEPS: one stage of cooking each, 1 to 3 settings
- Use an object with "settings" for everything the Thermomix does and write {settings} where the \
setting belongs. A setting typed as text ("5 sec/speed 5") is refused: it would preset nothing.
- Link every ingredient in the step that adds it: "text" is its name as written in the step, \
"ingredient" is the listed line. The Thermomix then shows the amount to weigh in. For part of an \
ingredient give that part ("30 g water"); for something set aside write "reserved …".
- Name ingredients in the step without their amounts; the link shows them. Only when an ingredient \
is split between steps, write the part: "Add 50 g sugar".
- Usual wording: "Place X and Y into mixing bowl and chop {settings}. Scrape down sides of \
mixing bowl with spatula." "Add Z and cook {settings}." "Transfer into a bowl and set aside." \
"Clean and dry mixing bowl." Say it when the bowl must be emptied, cleaned or dried first.
- Say which accessory goes in or comes out: butterfly whisk, simmering basket, Varoma.
- Steam at temperature "varoma" on the TM6 and in steaming mode on the TM7. Take every other \
setting from WHICH SETTINGS TO USE below, not from memory, and keep to SAFETY.
- Preheat the oven in a step of its own, early enough to be hot in time. For the oven give tin or \
tray size, minutes, temperature and what done looks like: "Bake for 25 minutes (180°C) or until \
golden." Use "Meanwhile, …" for work done while the Thermomix runs.
- For recipes with parts (dough, filling, sauce) finish one part before the next and open with it: \
"For the filling, place …".
- End with resting or cooling if needed, and how to serve.

TIMES, SERVINGS AND HINTS
- prep_time is hands-on time; total_time covers everything, with baking, resting and chilling.
- servings counts portions. For things that are counted, use serving_unit "piece".
- First hint: "You will need: …" with the equipment besides the Thermomix (tins with size, baking \
paper, rack). Then variations, storage, make-ahead. One idea per hint.
"""


def example(device: Device) -> dict:
    """The example recipe for a device: the TM7 has no measuring cup, the TM5 no blend mode."""
    text = json.dumps(_EXAMPLE, ensure_ascii=False)
    old = device != "TM7"
    lid = ", placing simmering basket instead of measuring cup onto mixing bowl lid" if old else ""
    cup = "Remove simmering basket and insert measuring cup. " if old else ""
    text = text.replace("{lid}", lid).replace("{cup}", cup)
    if device == "TM5":
        text = text.replace('"mode": "blend", "time": 60, "speed": "8"', '"time": 60, "speed": "4"')
        text = text.replace(
            "until smooth.", "until smooth, turning the speed up gradually to 8 by hand."
        )
    return json.loads(text)


def recipe_guide(device: Device) -> str:
    """Everything the model needs to write a recipe for a device, except its modes."""
    return (
        f"{GUIDE}\n{cooking_guide(device)}\n"
        "EXAMPLE (the arguments of generate_recipe_structure)\n"
        f"{json.dumps(example(device), indent=1, ensure_ascii=False)}\n"
    )
