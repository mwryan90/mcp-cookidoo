import pytest
from cookidoo_api import Cookidoo
from pydantic import ValidationError

from guided import format_time, from_raw, readable, render, to_instruction
from schemas import CustomRecipe, Step

INGREDIENTS = ["1 oignon", "500 g de farine"]


def step(text, *settings, ingredients=()):
    return Step(text=text, settings=list(settings), ingredients=list(ingredients))


def wire(instruction):
    """The step as cookidoo-api sends it to Cookidoo."""
    return Cookidoo._process_recipe_steps([instruction], INGREDIENTS)[0]


def test_format_time():
    assert format_time(5) == "5 sec"
    assert format_time(90) == "1 min 30 sec"
    assert format_time(5400) == "1 h 30 min"
    assert format_time(3600) == "60 min"
    assert format_time(0.5) == "0.5 sec"


@pytest.mark.parametrize(
    ("settings", "french", "english"),
    [
        (
            {"time": 1200, "temperature": "100", "speed": "soft", "reverse": True},
            "20 min/100°C/sens inverse/vitesse mijotage",
            "20 min/100°C/\ue003/speed \ue002",
        ),
        ({"time": 1200, "temperature": "varoma", "speed": "1"}, "20 min/Varoma/vitesse 1", None),
        ({"mode": "dough", "time": 120}, "Pétrin/2 min", "Dough \ue001/2 min"),
        (
            {"mode": "browning", "time": 300, "temperature": "160", "power": "intense"},
            "Rissolage/5 min/160°C/intense",
            "Browning \ue026/5 min/160°C/intense",
        ),
        (
            {"mode": "steaming", "time": 1200, "speed": "1", "accessory": "simmering_basket"},
            "Cuisson vapeur/20 min/panier cuisson/vitesse 1",
            "Steaming \ue008/20 min/simmering basket/speed 1",
        ),
        (
            {"mode": "turbo", "time": 0.5, "pulses": 3},
            "Turbo/0.5 sec/3 fois",
            "Turbo \ue00b/0.5 sec/3 times",
        ),
        ({"mode": "rice_cooker"}, "Rice cooker", "Rice Cooker \ue00d"),
        (
            {"mode": "warm_up", "temperature": "65", "speed": "soft"},
            "Réchauffage/65°C/vitesse mijotage",
            "Warm Up \ue019/65°C/speed \ue002",
        ),
        (
            {"mode": "blend", "time": 60, "speed": "10"},
            "Mixage/1 min/vitesse 10",
            "Blend \ue01e/1 min/speed 10",
        ),
    ],
)
def test_render(settings, french, english):
    parsed = step("{settings}", settings).settings[0]
    assert render(parsed, "fr-FR") == french
    if english:
        assert render(parsed, "en-GB") == english


@pytest.mark.parametrize(
    ("settings", "annotation"),
    [
        (
            {"time": 180, "temperature": "120", "speed": "1"},
            {
                "type": "TTS",
                "data": {"time": 180, "temperature": {"value": "120", "unit": "C"}, "speed": "1"},
            },
        ),
        (
            {"time": 1200, "temperature": "varoma", "speed": "soft", "reverse": True},
            {
                "type": "TTS",
                "data": {
                    "time": 1200,
                    "temperature": {"value": "varoma"},
                    "speed": "soft",
                    "direction": "CCW",
                },
            },
        ),
        ({"mode": "dough", "time": 120}, {"type": "MODE", "name": "dough", "data": {"time": 120}}),
        (
            {"mode": "browning", "time": 300, "temperature": "140", "power": "gentle"},
            {
                "type": "MODE",
                "name": "browning",
                "data": {
                    "time": 300,
                    "temperature": {"value": "140", "unit": "C"},
                    "power": "Gentle",
                },
            },
        ),
        (
            {
                "mode": "steaming",
                "time": 1200,
                "speed": "1",
                "reverse": True,
                "accessory": "varoma_and_simmering_basket",
            },
            {
                "type": "MODE",
                "name": "steaming",
                "data": {
                    "time": 1200,
                    "speed": "1",
                    "direction": "CCW",
                    "accessory": "VaromaAndSimmeringBasket",
                },
            },
        ),
        (
            {"mode": "turbo", "time": 0.5, "pulses": 3},
            {"type": "MODE", "name": "turbo", "data": {"time": 0.5, "pulseCount": 3}},
        ),
        ({"mode": "rice_cooker"}, {"type": "MODE", "name": "rice_cooker", "data": {}}),
        (
            {"mode": "warm_up", "temperature": "65", "speed": "2"},
            {
                "type": "MODE",
                "name": "warm_up",
                "data": {"temperature": {"value": "65", "unit": "C"}, "speed": "2"},
            },
        ),
        (
            {"mode": "blend", "time": 60, "speed": "10"},
            {"type": "MODE", "name": "blend", "data": {"time": 60, "speed": "10"}},
        ),
    ],
)
def test_wire_format_and_round_trip(settings, annotation):
    original = step("Puis {settings}.", settings)
    sent = wire(to_instruction(original, "fr-FR"))
    slot = render(original.settings[0], "fr-FR")
    assert sent["text"] == f"Puis {slot}."
    assert sent["annotations"] == [{**annotation, "position": {"offset": 5, "length": len(slot)}}]
    assert from_raw(sent) == original


def test_plain_steps():
    assert to_instruction("Servir chaud.", "fr-FR") == "Servir chaud."
    assert from_raw("Servir chaud.") == "Servir chaud."
    assert from_raw({"type": "STEP", "text": "Servir chaud."}) == "Servir chaud."


def test_several_settings_and_ingredient_links():
    original = step(
        "Mettre l'oignon, mixer {settings}, puis faire revenir {settings}.",
        {"time": 5, "speed": "5"},
        {"time": 180, "temperature": "120", "speed": "1"},
        ingredients=[{"text": "l'oignon", "ingredient": "1 oignon"}],
    )
    instruction = to_instruction(original, "fr-FR")
    assert instruction.text == (
        "Mettre l'oignon, mixer 5 sec/vitesse 5, puis faire revenir 3 min/120°C/vitesse 1."
    )
    sent = wire(instruction)
    assert sent["annotations"][2] == {
        "type": "INGREDIENT",
        "data": {
            "description": {
                "text": "1 oignon",
                "annotations": [
                    {
                        "type": "VOLUME",
                        "position": {"offset": 0, "length": 1},
                        "data": {"amount": 1},
                    }
                ],
            }
        },
        "position": {"offset": 7, "length": 8},
    }
    assert from_raw(sent) == original


def test_reads_ingredients_as_cookidoo_stores_them():
    stored = {
        "type": "STEP",
        "text": "Ajouter la farine et pétrir Pétrin/2 min.",
        "annotations": [
            {
                "type": "INGREDIENT",
                "position": {"offset": 8, "length": 9},
                "data": {"description": {"text": "500 g de farine", "annotations": []}},
            },
            {
                "type": "MODE",
                "name": "dough",
                "position": {"offset": 28, "length": 12},
                "data": {"time": 120},
            },
        ],
    }
    assert from_raw(stored) == step(
        "Ajouter la farine et pétrir {settings}.",
        {"mode": "dough", "time": 120},
        ingredients=[{"text": "la farine", "ingredient": "500 g de farine"}],
    )


def test_positions_count_utf16_units():
    stored = {
        "type": "STEP",
        "text": "🔥 Hacher 5 sec/vitesse 5.",
        "annotations": [
            {
                "type": "TTS",
                "position": {"offset": 10, "length": 15},
                "data": {"time": 5, "speed": "5"},
            }
        ],
    }
    assert from_raw(stored) == step("🔥 Hacher {settings}.", {"time": 5, "speed": "5"})


def test_unsupported_annotations_keep_the_text():
    stored = {
        "type": "STEP",
        "text": "Cuire sous vide 1 h/60°C.",
        "annotations": [
            {
                "type": "MODE",
                "name": "sous_vide",
                "position": {"offset": 16, "length": 8},
                "data": {"time": 3600},
            },
            {
                "type": "TTS",
                "position": {"offset": 0, "length": 5},
                "data": {"time": 5, "speed": "12"},
            },
        ],
    }
    assert from_raw(stored) == "Cuire sous vide 1 h/60°C."


def test_same_settings_twice_in_a_step_is_rejected():
    twice = step(
        "Mixer {settings}, puis {settings}.", {"time": 5, "speed": "5"}, {"time": 5, "speed": "5"}
    )
    with pytest.raises(ValueError, match="split the step"):
        to_instruction(twice, "fr-FR")


@pytest.mark.parametrize(
    "settings",
    [
        {"time": 10, "speed": "12"},
        {"time": 10, "speed": "4", "temperature": "130"},
        {"time": 0, "speed": "4"},
        {"time": 360000, "speed": "4"},
        {"time": 10, "speed": "4", "power": "high"},
        {"mode": "browning", "time": 300, "temperature": "120", "power": "gentle"},
        {"mode": "browning", "time": 2700, "temperature": "150", "power": "gentle"},
        {"mode": "steaming", "time": 600, "speed": "6"},
        {"mode": "turbo", "time": 3},
        {"mode": "turbo", "time": 1, "pulses": 11},
        {"mode": "warm_up", "temperature": "65", "speed": "1", "time": 600},
        {"mode": "sous_vide", "time": 3600},
    ],
)
def test_invalid_settings_are_rejected(settings):
    with pytest.raises(ValidationError):
        step("{settings}", settings)


def test_step_checks():
    with pytest.raises(ValidationError, match="placeholder"):
        step("Mixer.", {"time": 10, "speed": "4"})
    with pytest.raises(ValidationError, match="settings or ingredients"):
        step("Mixer.")
    with pytest.raises(ValidationError, match="not in the step text"):
        step("Mixer.", ingredients=[{"text": "farine", "ingredient": "500 g de farine"}])
    with pytest.raises(ValidationError, match="step object"):
        CustomRecipe(name="x", ingredients=["a"], steps=["Mixer {settings}."])


@pytest.mark.parametrize(
    ("stored", "words"),
    [
        ("Cook 20 min/100°C/\ue003/speed \ue002.", "Cook 20 min/100°C/reverse/stirring speed."),
        ("Knead Dough \ue001/2 min.", "Knead Dough/2 min."),
        ("Cook Slow Cook \ue018/7 h/80°C.", "Cook Slow Cook/7 h/80°C."),
        ("Fry 13 min/100°C/\ue003/\ue002.", "Fry 13 min/100°C/reverse/stirring speed."),
        ("Then \uf123.", "Then [?]."),
        ("Mix and/or stir .", "Mix and/or stir ."),
    ],
)
def test_icons_are_readable_in_the_chat(stored, words):
    assert readable(stored, "en-AU") == words


def test_links_are_placed_on_the_ingredient_not_inside_another_word():
    text = "Boil the water, add oil, then more water {settings}."
    original = step(
        text,
        {"time": 5, "speed": "5"},
        ingredients=[
            {"text": "water", "ingredient": "500 g water"},
            {"text": "oil", "ingredient": "20 g oil"},
            {"text": "water", "ingredient": "30 g water"},
        ],
    )
    sent = wire(to_instruction(original, "en-GB"))
    offsets = [a["position"]["offset"] for a in sent["annotations"][1:]]
    assert offsets == [text.index("water"), text.index("oil,"), text.rindex("water")]
    assert from_raw(sent) == original


def test_shared_links_of_a_copied_recipe_can_be_saved_again():
    shared = step(
        "Add salt and pepper.",
        ingredients=[
            {"text": "salt and pepper", "ingredient": "1 tsp salt"},
            {"text": "salt and pepper", "ingredient": "1 pinch pepper"},
        ],
    )
    sent = wire(to_instruction(shared, "en-GB"))
    assert [a["position"]["offset"] for a in sent["annotations"]] == [4, 4]
    assert from_raw(sent) == shared


def test_a_link_on_a_repeated_word_stays_where_it_is():
    text = "Chop 5 sec/speed 5. Discard the soaking water. Add water and salt."
    link = {"type": "INGREDIENT", "data": {"description": {"text": "500 g water"}}}
    link["position"] = {"offset": text.rindex("water"), "length": 5}
    chop = {
        "type": "TTS",
        "data": {"time": 5, "speed": "5"},
        "position": {"offset": 5, "length": 13},
    }
    read = from_raw({"type": "STEP", "text": text, "annotations": [chop, link]})
    assert [(i.text, i.ingredient) for i in read.ingredients] == [("Add water", "500 g water")]
    assert wire(to_instruction(read, "en-GB"))["annotations"][1]["position"]["offset"] == 47


def test_format_time_german():
    assert format_time(5, "de-DE") == "5 Sek."
    assert format_time(90, "de-DE") == "1 Min. 30 Sek."
    assert format_time(5400, "de-AT") == "1 Std. 30 Min."
    assert format_time(0.5, "de") == "0.5 Sek."


@pytest.mark.parametrize(
    ("settings", "german"),
    [
        ({"time": 180, "temperature": "120", "speed": "1"}, "3 Min./120°C/Stufe 1"),
        (
            {"time": 900, "temperature": "100", "speed": "1", "reverse": True},
            "15 Min./100°C/Linkslauf/Stufe 1",
        ),
        (
            {"time": 720, "temperature": "100", "speed": "soft", "reverse": True},
            "12 Min./100°C/Linkslauf/Sanftrührstufe",
        ),
        ({"time": 1200, "temperature": "varoma", "speed": "1"}, "20 Min./Varoma/Stufe 1"),
        ({"time": 10, "speed": "0.5"}, "10 Sek./Stufe 0,5"),
        ({"time": 90, "temperature": "90", "speed": "2.5"}, "1 Min. 30 Sek./90°C/Stufe 2,5"),
        ({"mode": "dough", "time": 120}, "Teig kneten/2 Min."),
        (
            {"mode": "browning", "time": 600, "temperature": "160", "power": "gentle"},
            "Anbraten/10 Min./160°C/Leicht",
        ),
        (
            {"mode": "steaming", "time": 1200, "speed": "1", "accessory": "simmering_basket"},
            "Dampfgaren/20 Min./im Gareinsatz/Stufe 1",
        ),
        ({"mode": "turbo", "time": 1, "pulses": 3}, "Turbo/1 Sek./3x"),
        ({"mode": "turbo", "time": 0.5}, "Turbo/0.5 Sek."),
        ({"mode": "rice_cooker"}, "Reis kochen"),
        ({"mode": "warm_up", "temperature": "65", "speed": "1"}, "Erwärmen/65°C/Stufe 1"),
        ({"mode": "blend", "time": 60, "speed": "8"}, "Pürieren/1 Min./Stufe 8"),
    ],
)
def test_render_german(settings, german):
    assert render(step("{settings}", settings).settings[0], "de-DE") == german


def test_german_round_trip_keeps_settings_and_links():
    original = step(
        "Die Zwiebel zerkleinern {settings}, dann dünsten {settings}.",
        {"time": 5, "speed": "5"},
        {"time": 180, "temperature": "120", "speed": "1", "reverse": True},
        ingredients=[{"text": "Zwiebel", "ingredient": "1 Zwiebel, halbiert"}],
    )
    instruction = to_instruction(original, "de-DE")
    assert instruction.text == (
        "Die Zwiebel zerkleinern 5 Sek./Stufe 5, dann dünsten 3 Min./120°C/Linkslauf/Stufe 1."
    )
    sent = Cookidoo._process_recipe_steps([instruction], ["1 Zwiebel, halbiert"])[0]
    assert from_raw(sent) == original
