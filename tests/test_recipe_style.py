"""The recipe style: amounts, completed ingredient links and the review of a recipe."""

import json

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

import server
from recipe_guide import GUIDE, example
from recipe_style import amount_annotations, as_settings, review, tidy, typed_settings
from schemas import CustomRecipe


def recipe(ingredients, *steps, **fields):
    return CustomRecipe(name="x", ingredients=ingredients, steps=list(steps), **fields)


def links(checked):
    return [
        {link.text: link.ingredient for link in getattr(step, "ingredients", [])}
        for step in checked.steps
    ]


@pytest.mark.parametrize(
    ("text", "length", "data"),
    [
        ("40 g Parmesan cheese", 4, {"amount": 40, "unit": "g", "unitText": "g"}),
        ("200g flour", 4, {"amount": 200, "unit": "g", "unitText": "g"}),
        ("1 - 2 tbsp oil", 10, {"amount": 1, "amountMax": 2, "unit": "tbsp", "unitText": "tbsp"}),
        ("1 ½ tsp salt", 7, {"amount": 1.5, "unit": "tsp", "unitText": "tsp"}),
        ("1/2 tsp salt", 7, {"amount": 0.5, "unit": "tsp", "unitText": "tsp"}),
        ("2 teaspoons salt", 11, {"amount": 2, "unit": "teaspoon", "unitText": "teaspoons"}),
        ("1,000 g water", 7, {"amount": 1000, "unit": "g", "unitText": "g"}),
        ("0,5 l Wasser", 5, {"amount": 0.5, "unit": "l", "unitText": "l"}),
        ("2 garlic cloves", 1, {"amount": 2}),
        ("1.000 g Mehl", 7, {"amount": 1000, "unit": "g", "unitText": "g"}),
        ("1.500 kg beef", 8, {"amount": 1.5, "unit": "kg", "unitText": "kg"}),
        ("1\u202f000 g farine", 7, {"amount": 1000, "unit": "g", "unitText": "g"}),
        ("2 EL Öl", 1, {"amount": 2}),
        ("2 c. à soupe d'huile", 1, {"amount": 2}),
    ],
)
def test_amounts(text, length, data):
    position = {"offset": 0, "length": length}
    assert amount_annotations(text) == [{"type": "VOLUME", "position": position, "data": data}]


@pytest.mark.parametrize(
    "text",
    [
        "1 400 g tin tomatoes",
        "1-1/2 cups flour",
        "salt",
        "2 cm piece fresh ginger",
        "1 x 400 g tin tomatoes",
        "70% chocolate",
        "2-minute noodles",
    ],
)
def test_no_amount(text):
    assert amount_annotations(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "Chop 5 sec/speed 5.",
        "Cook 20 min / 100°C / reverse / speed 1.",
        "Mix for 20 seconds on speed 4.",
        "Steam 20 min/Varoma.",
        "Mixer 10 sec/vitesse 5.",
        "Dünsten 3 Min./120°C/Stufe 1.",
        "Rühren 5 Min./90°C/Linkslauf/Sanftrührstufe.",
        "Chop Turbo/1 sec.",
        "Mixer 10 secondes/vitesse 5.",
        "10 Sekunden/Stufe 5 zerkleinern.",
        "Bake in the oven later. Mix 5 sec/speed 5.",
    ],
)
def test_typed_settings_are_found(text):
    assert typed_settings(text)


@pytest.mark.parametrize(
    "text",
    [
        "Bake for 25 minutes (180°C) or until golden.",
        "Bake 20 min/160°C.",
        "Backen 60 Min./160°C Umluft.",
        "Prove 1 h/37°C in the oven.",
        "Microwave 30 sec/1 min until melted.",
        "Whip cream with a hand mixer on speed 3 for 2 minutes.",
        "Auf dem Herd auf Stufe 6 etwa 10 Minuten kochen.",
        "1" * 20000,
        "Fry 5 min/side.",
        "Chill for 2 hours and/or overnight.",
        "Cook Slow Cook \ue018/7 h/80°C.",  # copied from Cookidoo: no custom recipe can hold it
    ],
)
def test_other_times_are_not_settings(text):
    assert typed_settings(text) is None


def test_typed_settings_error_gives_the_settings():
    problems, _ = review(recipe(["1 onion"], "Cook onion 3 min/120°C/reverse/speed 1."), new=False)
    assert '{"time": 180, "temperature": "120", "speed": "1", "reverse": true}' in problems[0]


@pytest.mark.parametrize(
    ("typed", "settings"),
    [
        ("5 sec/speed 5", {"time": 5, "speed": "5"}),
        ("1 h 30 min/100°C/speed 1", {"time": 5400, "temperature": "100", "speed": "1"}),
        ("2 min 30 sec/speed 4", {"time": 150, "speed": "4"}),
        ("20 min/Varoma/speed 1", {"time": 1200, "temperature": "varoma", "speed": "1"}),
        ("1 Std./90°C/Linkslauf/Stufe 0,5",
         {"time": 3600, "temperature": "90", "speed": "0.5", "reverse": True}),
        ("5 min/250°F/speed 1", None),
        ("5 min/130°C/speed 1", None),
        ("1 min/speed 5-9", None),
        ("20 seconds on speed 4", None),
    ],
)  # fmt: skip
def test_suggested_settings_are_right_or_absent(typed, settings):
    assert typed_settings(f"Do {typed}.") == typed
    assert as_settings(typed) == settings


def test_copied_settings_no_preset_can_hold_do_not_block_an_update():
    problems, suggestions = review(recipe(["1 onion"], "Blend 1 min/speed 5-9."), new=False)
    assert not problems and "typed as text" in suggestions[0]


@pytest.mark.parametrize(
    ("ingredient", "step", "language"),
    [
        ("1 Ei, Größe M", "Ein Backblech mit Backpapier auslegen.", "de"),
        ("120 g butter", "Butter a cake tin.", "en"),
        ("1 onion cut in half", "Keep half of the stock.", "en"),
        ("200 g butter at room temperature", "Bring eggs to room temperature.", "en"),
        ("1 feuille de laurier", "Couvrir d'une feuille de papier cuisson.", "fr"),
        ("100 g milk", "Add coconut milk.", "en"),
        ("100 g butter", "Serve with peanut butter.", "en"),
        ("1 tsp salt", "Serve with salad.", "en"),
        ("100 g sugar", "Add 30 g sugar snap peas.", "en"),
        ("1 onion", "Add onion powder.", "en"),
    ],
)
def test_look_alikes_are_not_linked(ingredient, step, language):
    assert links(tidy(recipe([ingredient], step), language)) == [{}]


@pytest.mark.parametrize(
    ("ingredients", "step", "language", "found"),
    [
        (["1 pincée de sel", "1 gousse d'ail", "2 c. à soupe d'huile"],
         "Ajouter le sel, l'ail et l'huile.", "fr", ["sel", "ail", "huile"]),
        (["500 g Mehl Type 405", "2 EL Öl", "3 Äpfel"],
         "Mehl, Öl und Apfel zugeben.", "de", ["Mehl", "Öl", "Apfel"]),
        (["2 Zwiebeln, halbiert"], "Zwiebel zerkleinern.", "de", ["Zwiebel"]),
        (["120 g butter", "2 eggs"], "Butter a tin. Add butter and egg.", "en", ["butter", "egg"]),
        (["200 g blueberries", "2 bay leaves"],
         "Add bay leaves and blueberries.", "en", ["bay leaves", "blueberries"]),
    ],
)  # fmt: skip
def test_ingredients_are_found_in_each_language(ingredients, step, language, found):
    checked = tidy(recipe(ingredients, step), language)
    assert list(links(checked)[0]) == found
    assert review(checked, new=True)[0] == []


def test_a_link_to_another_food_is_not_changed():
    step = {
        "text": "Add red wine.",
        "ingredients": [{"text": "red wine", "ingredient": "red wine"}],
    }
    checked = tidy(recipe(["1 red onion"], step))
    assert links(checked) == [{"red wine": "red wine"}]
    problems, _ = review(checked, new=True)
    assert "'red wine' is not in" in problems[0] and "1 red onion" in problems[1]


def test_part_of_a_compound_ingredient():
    step = {"text": "Mehl zugeben.", "ingredients": [{"text": "Mehl", "ingredient": "100 g Mehl"}]}
    assert review(tidy(recipe(["300 g Weizenmehl"], step), "de"), new=True)[0] == []


def test_every_written_amount_is_linked_at_once():
    checked = tidy(recipe(["100 g sugar"], "Mix 40-50 g sugar, then 20 g sugar."))
    assert links(checked) == [{"40-50 g sugar": "40-50 g sugar", "20 g sugar": "20 g sugar"}]
    assert tidy(checked) == checked


def test_missing_links_are_added_where_first_named():
    checked = tidy(
        recipe(
            ["1 brown onion, halved", "30 g olive oil", "2 tomatoes", "1 tsp onion powder"],
            "Boil a pot, then chop.",
            {
                "text": "Add oil and tomato {settings}, then onion powder.",
                "settings": [{"time": 5, "speed": "5"}],
            },
        )
    )
    # "onion" could be either ingredient: that is for the writer to say
    assert links(checked) == [
        {},
        {"oil": "30 g olive oil", "tomato": "2 tomatoes", "onion powder": "1 tsp onion powder"},
    ]
    assert tidy(checked) == checked
    problems, _ = review(checked, new=True)
    assert len(problems) == 1 and "1 brown onion, halved" in problems[0]


def test_garlic_cloves_are_called_garlic():
    checked = tidy(
        recipe(["2 garlic cloves", "3 cloves of ginger root"], "Chop garlic, then root.")
    )
    assert links(checked) == [{"garlic": "2 garlic cloves", "root": "3 cloves of ginger root"}]


def test_a_link_naming_the_ingredient_gets_its_amount():
    step = {
        "text": "Add flour and the rest of the spice mix.",
        "ingredients": [
            {"text": "flour", "ingredient": "flour"},
            {"text": "spice mix", "ingredient": "reserved spice mix"},
        ],
    }
    checked = tidy(recipe(["200 g plain flour"], step))
    assert links(checked) == [{"flour": "200 g plain flour", "spice mix": "reserved spice mix"}]
    assert review(checked, new=True) == ([], [])


def test_part_of_an_ingredient_can_be_linked():
    step = {"text": "Add water.", "ingredients": [{"text": "water", "ingredient": "30 g water"}]}
    checked = tidy(recipe(["530 g water"], step))
    assert links(checked) == [{"water": "30 g water"}]
    assert review(checked, new=True) == ([], [])


def test_an_amount_written_in_a_step_is_linked_as_that_part():
    first = {"text": "Add sugar.", "ingredients": [{"text": "sugar", "ingredient": "60 g sugar"}]}
    checked = tidy(recipe(["100 g sugar", "50 g oats"], first, "Mix oats and 40 g sugar."))
    assert links(checked) == [
        {"sugar": "60 g sugar"},
        {"oats": "50 g oats", "40 g sugar": "40 g sugar"},
    ]


def test_unknown_links_are_refused_only_in_new_recipes():
    step = {"text": "Add salt.", "ingredients": [{"text": "salt", "ingredient": "1 tsp salt"}]}
    checked = tidy(recipe(["1 onion"], step))
    problems, _ = review(checked, new=True)
    assert "not in the ingredient list" in problems[0] and "No step uses" in problems[1]
    problems, suggestions = review(checked, new=False)
    assert not problems and len(suggestions) == 2


def test_suggestions():
    checked = tidy(
        recipe(
            ["500 ml milk", "100 g sugar"],
            {
                "text": "Add sugar and mix {settings}, then add milk.",
                "settings": [{"time": 1200, "speed": "3"}],
            },
            prep_time=5,
            total_time=10,
        )
    )
    problems, suggestions = review(checked, new=True)
    text = " ".join(suggestions)
    assert not problems
    assert "in the order they are used" in text and "'500 ml milk'" in text and "20 min" in text


@pytest.mark.parametrize("device", ["TM5", "TM6", "TM7"])
async def test_the_example_of_the_guide_is_a_model_recipe(monkeypatch, device):
    def not_configured():
        raise ToolError("no account")

    monkeypatch.setattr(server, "_get_service", not_configured)
    async with Client(server.mcp) as client:
        recipe = {**example(device), "device": device}
        made = await client.call_tool("generate_recipe_structure", recipe)
        guide = await client.call_tool("get_recipe_guide", {"device": device})
    returned = json.loads(made.content[0].text)
    assert [s if isinstance(s, str) else s["text"] for s in returned["steps"]] == [
        s if isinstance(s, str) else s["text"] for s in example(device)["steps"]
    ]
    assert "closer to Cookidoo" not in made.content[1].text
    assert "Warning" not in made.content[1].text and "Fix before" not in made.content[1].text
    assert guide.content[0].text.startswith(GUIDE)
    assert f"Thermomix {device}" in guide.content[0].text
    assert f"SAFETY, on the {device}" in guide.content[0].text
    assert ("measuring cup" in json.dumps(example(device))) == (device != "TM7")


async def test_generate_refuses_settings_typed_as_text(monkeypatch):
    async with Client(server.mcp) as client:
        with pytest.raises(ToolError, match=r"typed as text(.|\n)*get_recipe_guide"):
            await client.call_tool(
                "generate_recipe_structure",
                {"name": "x", "ingredients": "1 onion", "steps": "Chop onion 5 sec/speed 5"},
            )
