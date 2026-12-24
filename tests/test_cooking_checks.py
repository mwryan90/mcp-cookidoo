"""Settings that would harm the machine, the cook or the food."""

import pytest

from cooking_checks import check_cooking
from schemas import CustomRecipe


def check(*steps, ingredients=("1 onion",), device="TM7", name="x"):
    made = [
        s
        if isinstance(s, str)
        else {
            "text": s[0],
            "settings": s[1],
            "ingredients": [{"text": i.split()[-1], "ingredient": i} for i in s[2:]],
        }
        for s in steps
    ]
    recipe = CustomRecipe.model_validate(
        {"name": name, "ingredients": list(ingredients), "steps": made}
    )
    return check_cooking(recipe, device)


COOK = {"time": 900, "temperature": "100", "speed": "1"}
FAST = {"time": 60, "speed": "8"}
TURBO = {"mode": "turbo", "time": 1}
WHIP = {"time": 60, "speed": "3"}


@pytest.mark.parametrize("after", [FAST, TURBO, {"mode": "dough", "time": 60}])
def test_the_butterfly_whisk_comes_out_first(after):
    whip = ("Insert butterfly whisk. Add cream and whip {settings}.", [WHIP], "200 g cream")
    assert "butterfly" in check(whip, ("Add onion, start {settings}.", [after]))[0][0]
    assert "butterfly" in check(("Insert butterfly whisk, whip {settings}.", [after]))[0][0]
    for out in ("Remove butterfly whisk.", "Transfer to a bowl. Clean mixing bowl."):
        assert not check(whip, out, ("Add onion, start {settings}.", [after]))[0]
        assert not check(whip, (f"{out} Add onion, start {{settings}}.", [after]))[0]


def test_the_whisk_in_other_languages():
    for text in (
        "Rühraufsatz einsetzen, {settings} rühren.",
        "Insérer le fouet, battre {settings}.",
    ):
        assert check((text, [FAST]))[0]
    assert not check(("Rühraufsatz entfernen, {settings} mixen.", [FAST]))[0]
    assert not check(("Battre au fouet à la main, puis mixer {settings}.", [FAST]))[0]


def test_turbo_and_high_speed_on_hot_food():
    soup = ("Add water and cook {settings}.", [COOK], "500 g water")
    assert "scald" in check(soup, ("Chop {settings}.", [TURBO]))[0][0]
    assert "gradually" in check(soup, ("Blend {settings}.", [FAST]))[1][0]
    assert check(soup, ("Blend {settings}.", [{"mode": "blend", **FAST}])) == ([], [])
    assert check(soup, "Transfer to a bowl.", ("Chop {settings}.", [TURBO])) == ([], [])
    # Words don't turn a preset speed 8 into a gradual start
    slowly = ("Blend {settings}, increasing speed gradually.", [FAST])
    assert "scald" in check(soup, slowly)[1][0]
    assert 'speed "4"' in check(soup, slowly, device="TM5")[1][0]


def test_food_stays_hot_until_it_leaves_the_bowl():
    soup = ("Add water and cook {settings}.", [COOK], "500 g water")
    chop = ("Chop {settings}.", [TURBO])
    stir = ("Stir {settings}.", [{"time": 10, "temperature": "37", "speed": "1"}])
    assert check(soup, "Meanwhile, drain beans and set aside.", chop)[0]
    assert check(soup, stir, chop)[0]
    assert check(("Add boiling stock and chop {settings}.", [TURBO], "500 g boiling stock"))[0]
    assert not check(soup, "Pour soup into a jug.", chop)[0]


@pytest.mark.parametrize("device", ["TM5", "TM6"])
def test_the_measuring_cup_is_never_in_the_lid_at_95_degrees(device):
    refused, _ = check(("Insert measuring cup and cook {settings}.", [COOK]), device=device)
    assert "recall" in refused[0]
    for text in (
        "Cook {settings}, placing simmering basket instead of measuring cup onto mixing bowl lid.",
        "Without measuring cup, cook {settings}.",
        "Remove measuring cup and cook {settings}.",
        "Cook {settings} with the lid opening free (no measuring cup).",
        "Cook {settings}, leaving the measuring cup out.",
        "Cook {settings}, leaving the measuring cup opening free.",
        "Messbecher entfernen und {settings} kochen.",
        "Ohne Messbecher {settings} kochen.",
    ):
        assert check((text, [COOK]), device=device) == ([], [])
    problems, warnings = check(("Cook {settings}.", [COOK]), device=device)
    assert not problems and "simmering basket" in warnings[0]
    for text in (
        "Insert measuring cup. Sauté {settings}.",
        "Reduce with measuring cup in place {settings}.",
        "Insert measuring cup and cook {settings}, then remove measuring cup.",
    ):
        assert check((text, [COOK]), device=device)[0]
    steam = {**COOK, "temperature": "varoma"}
    assert check(("Reduce with measuring cup in place {settings}.", [steam]), device="TM6")[0]
    rice = [{"mode": "rice_cooker"}]
    assert check(("Insert measuring cup and start {settings}.", rice), device="TM6")[0]
    earlier = ("Insert measuring cup. Chop {settings}.", [FAST])
    short = ("Sauté {settings}.", [{**COOK, "time": 180}])
    assert "simmering basket" in check(earlier, short, device=device)[1][0]
    low = {**COOK, "temperature": "90"}
    assert check(("Insert measuring cup and cook {settings}.", [low]), device=device) == ([], [])


def test_the_tm7_has_no_measuring_cup():
    problems, warnings = check(("Insert measuring cup and chop {settings}.", [FAST]))
    assert not problems and "no measuring cup" in warnings[0]


def test_amounts():
    assert "2.2 litres" in check(("Add water, cook {settings}.", [COOK], "2.6 l water"))[0][0]
    assert not check(("Put potatoes into Varoma, cook {settings}.", [COOK], "2.6 kg potatoes"))[0]
    # Later additions count, also in litres written out
    fill = ("Add water, cook {settings}.", [COOK], "1.7 litres water")
    assert "2.2 litres" in check(fill, ("Add stock, cook {settings}.", [COOK], "1 kg stock"))[1][0]
    assert check(("Add water, cook {settings}.", [COOK], "2 x 1.5 l water"))[0]
    knead = [{"mode": "dough", "time": 180}]
    assert (
        "two batches"
        in check(("Add flour and water, knead {settings}.", knead, "900 g flour", "600 g water"))[
            1
        ][0]
    )
    assert not check(("Add flour, knead {settings}.", knead, "500 g flour"))[1]
    brown = [{"mode": "browning", "time": 300, "temperature": "160", "power": "intense"}]
    assert "per batch" in check(("Add beef, brown {settings}.", brown, "500 g beef"))[1][0]


def test_steaming_does_not_boil_dry():
    steam = [{"mode": "steaming", "time": 2700, "speed": "1"}]
    text = "Add water. Place Varoma into position and steam {settings}."
    assert "boil dry" in check((text, steam, "500 g water"))[1][0]
    assert check((text, steam, "750 g water")) == ([], [])
    short = [{"mode": "steaming", "time": 900, "speed": "1"}]
    assert "boil dry" in check((text, short, "50 g water"))[1][0]


def test_the_tm7_cooks_soup_unlocked():
    for change in ({"speed": "4"}, {"temperature": "120"}):
        soup = ("Add stock, cook {settings}.", [{**COOK, **change}], "500 g stock")
        problems, _ = check(soup, name="Tomato soup")
        assert problems
        assert not check(soup, name="Tomato soup", device="TM6")[0]
    white = {"time": 420, "temperature": "90", "speed": "4"}
    assert check(("Add milk, cook {settings}.", [white], "500 g milk")) == ([], [])


def test_hot_fat():
    brown = [{"mode": "browning", "time": 300, "temperature": "160", "power": "intense"}]
    assert (
        "100 ml" in check(("Add beef and oil {settings}.", brown, "200 g beef", "150 g oil"))[0][0]
    )
    whisk = ("Insert butterfly whisk. Add beef {settings}.", brown, "200 g beef")
    assert "100°C" in check(whisk)[0][0]
    fry = {"time": 120, "temperature": "120", "speed": "1"}
    assert "only oil" in check(("Heat oil {settings}.", [fry], "20 g oil"))[1][0]
    assert check(("Add onion and oil, sauté {settings}.", [fry], "1 onion", "20 g oil"))[1] == []


def test_hard_batches():
    grate = [{"time": 15, "speed": "10"}]
    assert "150 g" in check(("Grate Parmesan {settings}.", grate, "400 g Parmesan"))[1][0]
    assert check(("Grate Parmesan {settings}.", grate, "100 g Parmesan")) == ([], [])


def test_poultry_and_mince_are_checked():
    cook = ("Add chicken, cook {settings}.", [COOK])
    raw = ("500 g chicken breast",)
    assert "75°C" in check(cook, ingredients=raw)[1][0]
    done = "Check that the thickest piece has reached 75°C for 30 seconds."
    assert check(cook, done, ingredients=raw) == ([], [])
    assert check(cook, ingredients=("1 tbsp chicken stock paste",)) == ([], [])


def test_the_whisk_and_other_words():
    whip = ("Insert butterfly whisk. Add cream and whip {settings}.", [WHIP], "200 g cream")
    assert not check(whip, "Remove whisk. Transfer to a bowl.", ("Mill {settings}.", [FAST]))[0]
    assert check(whip, "Wash the strawberries.", ("Mill {settings}.", [FAST]))[0]


def test_unusual_settings_are_questioned():
    stew = ("Add water and beef, cook {settings}.", [{**COOK, "temperature": "120"}])
    assert "100°C" in check((*stew, "500 g water", "300 g beef"))[1][0]
    assert "motor" in check(("Blend {settings}.", [{"time": 600, "speed": "10"}]))[1][0]
    assert "while heating" in check(("Cook {settings}.", [{**COOK, "speed": "6"}]))[1][0]


def test_dried_kidney_beans_are_boiled():
    beans = ("200 g dried red kidney beans",)
    assert "poisonous" in check("Soak beans overnight.", ingredients=beans)[0][0]
    assert not check("Soak beans, drain, then boil for 10 minutes.", ingredients=beans)[0]
    for tinned in ("400 g tinned kidney beans, drained", "400 g canned kidney beans, patted dry"):
        assert not check("Add beans.", ingredients=(tinned,))[0]


def test_reaching_the_boil_is_not_boiling():
    beans = ("200 g dried kidney beans",)
    soak = "Soak beans for 8 hours. Drain and discard the water."

    def at(seconds, temperature="100"):
        cook = {"time": seconds, "temperature": temperature, "speed": "1"}
        return ("Add beans and water, cook {settings}.", [cook], "800 g water")

    assert check(soak, at(600), ingredients=beans)[0]
    assert not check(soak, at(1500), ingredients=beans)[0]
    assert check(at(1500), ingredients=beans)[0]  # not soaked
    assert check(soak, at(3600, "90"), "Boil the kettle for tea.", ingredients=beans)[0]
    assert check(soak, at(3600, "90"), at(1500), ingredients=beans)[0]
    simmer = "Add boiling water and simmer for 60 minutes."
    assert check(soak, simmer, ingredients=beans)[0]
