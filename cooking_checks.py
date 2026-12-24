"""
Cooking Checks

Finds settings that would harm the machine, the cook or the food. Limits come from Vorwerk's
manuals and the New Zealand recall of the TM6 measuring cup; docs/cooking-settings.md lists them.

A problem is refused, so it has to be certain from the recipe itself. Anything that depends on
judgement is a warning: 643 Cookidoo recipes were used to keep those rare.
"""

import re
from collections.abc import Iterator

from devices import Device
from recipe_style import amount_annotations
from schemas import (
    PLACEHOLDER,
    BlendSettings,
    BrowningSettings,
    CustomRecipe,
    DoughSettings,
    ManualSettings,
    RiceCookerSettings,
    SteamingSettings,
    Step,
    StepSettings,
    TurboSettings,
)

MAX_LIQUID = 2200  # g: the 2.2 litre mark
MAX_BOWL = 2500  # g of everything in one step; solids can be denser than water
MAX_WHISK_SPEED = 4
CUP_LIMIT = 95  # °C
MAX_DOUGH = 1300  # g: Vorwerk's limit is 1 kg, but some Cookidoo breads weigh 1.3 kg

_I = re.IGNORECASE
_REMOVE = (
    r"remov\w*|take\s+out|without|entfern\w*|(?:heraus|ab)nehmen|retire\w*|enlev\w*|ôte\w*|sans|"
    r"rimuov\w*|togli\w*|quit\w*|retira\w*|sin"
)
_WHISK = re.compile(
    r"butterfly|rühraufsatz|(?:insér\w*|install\w*|retir\w*|enlev\w*|ôte\w*)\s+le\s+fouet|"
    r"farfalla|mariposa|(?:remove|take\s+out)\s+(?:the\s+)?whisk",
    _I,
)
_CUP = re.compile(r"measuring\s+cup|messbecher|gobelet(?:\s+doseur)?|misurino|cubilete", _I)
_NO_CUP = re.compile(
    rf"(?:{_REMOVE}|\bno|\bnot|never|don't|do\s+not|ohne|kein\w*|pas\s+de|senza|non|instead\s+of|in\s+place\s+of|statt|anstelle|à\s+la\s+place|al\s+posto|en\s+lugar)"
    r"[^.;]{0,25}$",
    _I,
)
_CUP_OUT = re.compile(
    r"\s+(?:out\b|off\b|aside|opening|hole|entfernen|abnehmen|herausnehmen|weglassen)", _I
)
_EMPTIED = re.compile(
    r"transfer|set\s+aside|empty|clean|drain|divide|"
    r"pour\s+(?:[\w-]+\s+){0,3}?(?:in)?to\s+(?!(?:the\s+)?mixing\s+bowl)|"
    r"cool|stand|rest\b|remove\s+from|"
    r"umfüllen|umgießen|spülen|reinigen|leeren|abkühlen|transvas|vide[zr]|nettoy|rinc|refroidir|"
    r"réserve|trasferi|svuota|raffredda|vierte|vacía|limpia|enfriar",
    _I,
)
_MEANWHILE = re.compile(
    r"\b(?:meanwhile|in\s+the\s+meantime|währenddessen|pendant\s+ce\s+temps|nel\s+frattempo|mientras\s+tanto)\b[^.]*\.?",
    _I,
)
_CLEANED = re.compile(
    r"(?:clean|rinse|wash)\b[^.;]{0,30}\bbowl|spül|reinig|nettoy|rinc|lava|pulisc|limpia", _I
)
_BASKET = re.compile(r"basket|gareinsatz|garkörbchen|panier|cestello|cestillo", _I)
_HOLDER = re.compile(r"varoma|basket|gareinsatz|garkörbchen|panier|cestello|cestillo", _I)
_OTHER_BOWL = re.compile(
    r"\b(?:(?:an?|another|separate|small|large|heatproof)\s+(?:\w+\s+)?(?:bowl|jug)|"
    r"frying\s+pan|saucepan)\b",
    _I,
)
_ELSEWHERE = re.compile(r"varoma|basket|\bbowl\s+of|oven|frying\s+pan|saucepan|bag", _I)
_LIQUID = re.compile(
    r"\b(?:water|stock|broth|milk|cream|wine|tomato(?:es)?|passata|juice|wasser|brühe|milch|sahne|"
    r"eau|bouillon|lait|crème|acqua|brodo|latte|agua|caldo|leche)\b",
    _I,
)
_HOT_LIQUID = re.compile(
    r"\b(?:boiling|hot)\s+(?:\w+\s+)?(?:water|stock|broth|milk|cream)\b|"
    r"(?:kochende[sn]?|heiße[srn]?)\s+(?:wasser|brühe|milch)|"
    r"(?:eau|bouillon|lait|acqua|brodo|latte|agua|caldo|leche)\s+(?:bouillant|bollente|hirviendo)",
    _I,
)
_OIL = re.compile(r"\b(?:\w*öl|oil|huile|olio|aceite)\b", _I)
_HEAT_OIL = re.compile(r"\b(?:heat|erhitz|chauff|scald|calent)", _I)
_SOUP = re.compile(
    r"\b(?:soup|stew|casserole|jam|marmalade|chutney|\w*suppe|\w*eintopf|marmelade|konfitüre|soupe|"
    r"ragoût|confiture|zuppa|minestrone|marmellata|sopa|guiso|estofado|mermelada)s?\b",
    _I,
)
_HARD_CHEESE = re.compile(r"\b(?:parmesan|parmigiano|pecorino|grana)\b", _I)
_DATES = re.compile(r"\b(?:dates|datteln|dattes|datteri|dátiles)\b", _I)
_BEANS = re.compile(r"kidney\s*-?(?:beans?|bohnen?)|haricots\s+rouges", _I)
_DRIED = re.compile(r"\b(?:dry|dried|getrocknet\w*|secs)\b(?!\s*$)|\bdried\b|\bsecs\b", _I)
_TINNED = re.compile(r"\b(?:tin\w*|can\w*|cooked|jar|drained|dose\w*|boîte)\b", _I)
_SOAKED = re.compile(r"soak|einweich|eingeweicht|tremp|ammollo|remoj", _I)
_BOILED = re.compile(
    r"\b(?:boil(?!ing\s+(?:water|stock))\w*|\w*koch\w*|bouilli\w*|bolli\w*|herv\w*|hierv\w*)"
    r"[^.]{0,60}?(\d+)\s*min|(\d+)\s*min[^.]{0,30}\b(?:boil|koch|bouilli|bolli|herv)",
    _I,
)
_RAW = re.compile(
    r"\b(?:chicken|turkey|(?:beef|pork|lamb|veal)\s+mince|minced?\s+(?:beef|pork|lamb|veal|meat)|"
    r"mince|hähnchen\w*|pute\w*|hackfleisch|poulet|dinde|viande\s+hachée|pollo|tacchino|pavo)\b",
    _I,
)
_NOT_RAW = re.compile(
    r"stock|broth|cooked|leftover|smoked|powder|seasoning|paste|fruit|salt|gravy|brühe|bouillon|"
    r"brodo|caldo|plant|vegan|vegetarian",
    _I,
)
_DONE = re.compile(r"\b75\b|\b165\s*°F", _I)
_MEAT = re.compile(
    r"\b(?:beef|pork|lamb|chicken|turkey|veal|mince|prawns?|rind\w*|schwein\w*|hähnchen\w*|"
    r"b[oœ]e?uf|porc|agneau|poulet|manzo|maiale|pollo|cerdo|ternera)\b",
    _I,
)


_LITRES = re.compile(
    r"\s*(?:(\d+)\s*[x×]\s*)?(\d+(?:[.,]\d+)?)\s*(l|lit(?:re|er)s?|ml|g|kg)\b", re.IGNORECASE
)


def _grams(ingredient: str) -> float:
    """Its weight, 0 when it isn't given by weight or volume."""
    if found := _LITRES.match(ingredient):
        unit = found[3].lower()
        factor = 1 if unit in ("ml", "g") else 1000
        return int(found[1] or 1) * float(found[2].replace(",", ".")) * factor
    for found in amount_annotations(ingredient):
        data = found["data"]
        factor = {"g": 1, "ml": 1, "kg": 1000, "l": 1000}.get(data.get("unit", ""), 0)
        return data["amount"] * factor
    return 0


def _texts(recipe: CustomRecipe) -> Iterator[tuple[int, str | Step, str]]:
    for number, step in enumerate(recipe.steps, 1):
        yield number, step, step if isinstance(step, str) else step.text


def _heat(settings: StepSettings) -> int:
    """°C, 0 without heat."""
    if isinstance(settings, SteamingSettings | RiceCookerSettings):
        return 100
    temperature = getattr(settings, "temperature", None)
    return 0 if temperature is None else 100 if temperature == "varoma" else int(temperature)


def _speed(settings: StepSettings) -> float:
    speed = getattr(settings, "speed", "soft")
    return 0.0 if speed == "soft" else float(speed)


def _steams(settings: StepSettings) -> bool:
    return isinstance(settings, SteamingSettings) or (
        isinstance(settings, ManualSettings) and settings.temperature == "varoma"
    )


def _total(step: Step, words: re.Pattern[str] | None = None) -> float:
    return sum(
        _grams(link.ingredient)
        for link in step.ingredients
        if words is None or words.search(link.ingredient)
    )


def _whisk_changes(text: str) -> Iterator[tuple[int, bool]]:
    """(position, inserted) of each mention of the butterfly whisk."""
    for whisk in _WHISK.finditer(text):
        clause = re.split(r"[.;,]|\bthen\b", text[: whisk.end()])[-1]
        # German puts the verb last: "Rühraufsatz entfernen"
        after = re.split(r"[.;,{]|\bund\b", text[whisk.end() :])[0] if "auf" in whisk[0] else ""
        yield (
            whisk.start(),
            not re.search(rf"\b(?:{_REMOVE}|clean|wash|rinse)\b", clause + after, _I),
        )


def _placeholders(text: str) -> list[int]:
    return [m.start() for m in re.finditer(re.escape(PLACEHOLDER), text)]


def _cup_in(before: str, after: str) -> bool | None:
    """Whether the text around a setting puts the measuring cup in the lid, None if unsaid."""
    clause = re.split(r"[.;]|,?\s+(?:then|and\s+then)\b", after)[0]
    for part, last in ((clause, False), (before, True)):
        if cups := list(_CUP.finditer(part)):
            cup = cups[-1 if last else 0]
            return not (_NO_CUP.search(part[: cup.start()]) or _CUP_OUT.match(part[cup.end() :]))
    return None


def _beans_boiled(recipe: CustomRecipe) -> bool:
    """
    Whether dried beans are soaked, then boiled for 10 minutes before anything slower. From cold a
    bowl needs about 10 minutes to boil, so 20 at 100°C count, 10 of them with the beans in it.
    """
    soaked = any(_SOAKED.search(line) for line in recipe.ingredients)
    bowl = beans = 0  # seconds at 100°C
    added = False
    for _, step, text in _texts(recipe):
        soaked = soaked or bool(_SOAKED.search(text))
        added = added or bool(re.search(r"beans?\b|bohnen|haricots", text, _I))
        if soaked and any(int(m[1] or m[2]) >= 10 for m in _BOILED.finditer(text)):
            return True
        for settings in [] if isinstance(step, str) else step.settings:
            heat, time = _heat(settings), getattr(settings, "time", 0)
            if heat == 100 and not _steams(settings):
                bowl += time
                beans += time if added else 0
            elif added and 37 < heat < 100 and time >= 300:
                return False
        if soaked and bowl >= 1200 and beans >= 600:
            return True
        if _EMPTIED.search(text) and not added:
            bowl = 0
    return False


def check_cooking(recipe: CustomRecipe, device: Device) -> tuple[list[str], list[str]]:
    """(problems, warnings) of a recipe on a device."""
    problems: list[str] = []
    warnings: list[str] = []
    whisk = cup = False
    hot = 0  # °C of what is still in the bowl
    contents: list[str] = []  # ingredients in the bowl
    steaming = 0.0  # seconds
    cups_tm7: list[str] = []
    bare: list[str] = []  # TM5/TM6 steps at 95°C and more that say nothing about the lid
    soup = _SOUP.search(recipe.name)

    def weight(words: re.Pattern[str] | None = None) -> float:
        return sum(_grams(i) for i in contents if words is None or words.search(i))

    for number, step, full in _texts(recipe):
        where = f"Step {number}"
        if device == "TM7" and _CUP.search(full):
            cups_tm7.append(str(number))
        changes = list(_whisk_changes(full))
        # What is done meanwhile doesn't touch the bowl
        text = _MEANWHILE.sub(lambda m: m[0] if PLACEHOLDER in m[0] else " " * len(m[0]), full)
        if isinstance(step, str):
            whisk = changes[-1][1] if changes else whisk
            whisk = whisk and not _CLEANED.search(text)
            if (said := _cup_in(text, "")) is not None:
                cup = said
            if _EMPTIED.search(text):
                hot, contents, steaming = 0, [], 0.0
            continue
        if step.settings and _EMPTIED.search(text[: (_placeholders(text) or [0])[0]]):
            hot, contents, steaming = 0, [], 0.0
        elsewhere = not step.settings and _OTHER_BOWL.search(text)
        if not elsewhere:
            contents += [link.ingredient for link in step.ingredients]
        if (
            not elsewhere
            and _HOT_LIQUID.search(text)
            or any(_HOT_LIQUID.search(i.ingredient) for i in step.ingredients)
        ):
            hot = max(hot, 95)
        start = 0
        for position, settings in zip(_placeholders(text), step.settings, strict=False):
            before = text[start:position]
            after = text[position : position + 160]
            for at, inserted in changes:
                if start <= at < position:
                    whisk = inserted
            if start and _EMPTIED.search(before):
                hot = 0
            if _CLEANED.search(before) and not any(start <= at < position for at, _ in changes):
                whisk = False
            heat, speed = _heat(settings), _speed(settings)
            time = getattr(settings, "time", 0) or 0
            liquid = weight(_LIQUID)
            program = isinstance(settings, DoughSettings | TurboSettings | BlendSettings)
            if whisk and (speed > MAX_WHISK_SPEED or program):
                problems.append(
                    f"{where}: the butterfly whisk is still in the bowl and breaks above speed 4 "
                    "or in the dough, turbo and blend modes. Remove it in the text before this "
                    "setting, or use speed 4 or less."
                )
            elif whisk and (
                isinstance(settings, BrowningSettings) or (device == "TM7" and heat > 100)
            ):
                (problems if isinstance(settings, BrowningSettings) else warnings).append(
                    f"{where}: the butterfly whisk is still in the bowl and is only made for up "
                    "to 100°C. Remove it in the text before this setting."
                )
            if isinstance(settings, TurboSettings) and hot > 60:
                problems.append(
                    f"{where}: turbo on food just heated to {hot}°C can splash and scald. Say to "
                    "transfer the food or let it cool first; blend hot soup in blend mode."
                )
            if isinstance(settings, ManualSettings) and hot > 60 and liquid >= 200 and speed > 6:
                how = (
                    'use speed "4" and tell the cook to turn it up gradually to 8 by hand'
                    if device == "TM5"
                    else 'use {"mode": "blend", "time": 60, "speed": "8"}: it speeds up gradually'
                )
                warnings.append(
                    f"{where}: speed {speed:g} on food just heated to {hot}°C can splash and "
                    f"scald. To blend it, {how}; otherwise say to let it cool first."
                )
            if device != "TM7" and heat >= CUP_LIMIT:
                said = _cup_in(text[:position], after)
                if said:
                    problems.append(
                        f"{where}: never cook at 95°C or hotter with the measuring cup in the lid "
                        '(scalding, New Zealand recall of 2022). Write "placing simmering basket '
                        'instead of measuring cup onto mixing bowl lid".'
                    )
                elif (
                    said is None
                    and not _steams(settings)
                    and (cup or time >= 300 or isinstance(settings, RiceCookerSettings))
                    and not _BASKET.search(before[-120:] + after.split(". ", 1)[0])
                ):
                    bare.append(str(number))
            if isinstance(settings, ManualSettings):
                thick = liquid >= 300 and time >= 300 and not _steams(settings)
                if thick and heat > 100:
                    (problems if soup and device == "TM7" else warnings).append(
                        f"{where}: {heat}°C with this much liquid can boil over. Vorwerk's limit "
                        "for soups, stews, sauces and jam is 100°C, at speed 1 or 2."
                    )
                elif thick and heat >= CUP_LIMIT and 2 < speed and soup and device == "TM7":
                    problems.append(
                        f"{where}: above speed 2 the TM7 locks its lid, and boiling soup, stew or "
                        "jam can build up pressure and overflow. Cook at speed 1 or 2 and blend "
                        "in a setting of its own."
                    )
                if heat and speed > 4:
                    warnings.append(
                        f"{where}: speed {speed:g} while heating is unusual. Cookidoo cooks at "
                        "speed 4 or less; chop or blend in a setting of its own."
                    )
                if not heat and speed >= 5 and time > 180:
                    warnings.append(
                        f"{where}: {time / 60:g} min at speed {speed:g} heats the food and strains "
                        "the motor. Use up to 2 min, scrape down, check and repeat if needed."
                    )
                for words, most, what in (
                    (_HARD_CHEESE, 150, "hard cheese"),
                    (_DATES, 200, "dates"),
                ):
                    if speed >= 6 and (much := _total(step, words)) > most:
                        warnings.append(
                            f"{where}: {much:g} g {what} at once can damage the blade coupling. "
                            f"Thermomix New Zealand's limit is {most} g: use batches."
                        )
            if isinstance(settings, DoughSettings):
                if (dough := weight()) > MAX_DOUGH:
                    warnings.append(
                        f"{where}: {dough:g} g is too much dough to knead at once; the limit is "
                        "1 kg, about 600 g flour. Knead in two batches."
                    )
                if time > 600:
                    warnings.append(f"{where}: knead for at most 10 min, then let the dough rest.")
            if isinstance(settings, BrowningSettings):
                if (meat := _total(step, _MEAT)) > 250:
                    warnings.append(
                        f"{where}: {meat:g} g is too much to brown at once; it stews. Brown 100 to "
                        "250 g per batch."
                    )
                if (oil := _total(step, _OIL)) > 100:
                    problems.append(
                        f"{where}: {oil:g} g oil in browning mode; the limit is 100 ml. Use 10 to "
                        "50 g. The Thermomix can't deep-fry."
                    )
            if heat > 100 and contents and not _steams(settings):
                if _HEAT_OIL.search(before) and all(_OIL.search(i) for i in contents):
                    warnings.append(
                        f"{where}: only oil is in the bowl. Never heat oil on its own, it spits "
                        "when food is added. Add the aromatics first, or link what is in there."
                    )
            if heat:
                # A short, cooler setting doesn't cool a full bowl
                hot = heat if time >= 300 else max(hot, heat)
            if _steams(settings):
                steaming += time
                need = 250 * steaming / 900  # what boils away
                holder = isinstance(settings, SteamingSettings) or _HOLDER.search(text)
                if holder and liquid < need and (liquid or not contents):
                    warnings.append(
                        f"{where}: the mixing bowl can boil dry. Up to 30 min of steaming needs "
                        "500 g of water, each further 15 min 250 g more; this is "
                        f"{steaming / 60:g} min with {liquid:g} g. Start with more or say when to "
                        "top it up."
                    )
            start = position + len(PLACEHOLDER)
        rest = text[start:]
        if changes and changes[-1][0] >= start:
            whisk = changes[-1][1]
        if (said := _cup_in(text, "")) is not None:
            cup = said
        load = _total(step)
        liquid = weight(_LIQUID)
        if step.settings and not _ELSEWHERE.search(text) and "batch" not in text.lower():
            if load > MAX_BOWL or liquid > MAX_LIQUID:
                sure = load > MAX_BOWL or _total(step, _LIQUID) > MAX_LIQUID
                (problems if sure else warnings).append(
                    f"{where}: {max(load, liquid):g} g is in the mixing bowl, which holds 2.2 "
                    "litres. Make a smaller amount or two batches, or say when it is emptied."
                )
        if _EMPTIED.search(rest):
            hot, contents, steaming = 0, [], 0.0
        if _CLEANED.search(rest):
            whisk = False
    if cups_tm7:
        warnings.append(
            f"Step {', '.join(cups_tm7)}: the TM7 has no measuring cup, and nothing goes on the "
            "lid instead of it. Leave both out; its lid cap stays on."
        )
    if bare:
        warnings.append(
            f"Step {', '.join(dict.fromkeys(bare))}: at 95°C and hotter the measuring cup must not "
            'be in the lid (scalding, New Zealand recall of 2022). Add "placing simmering basket '
            'instead of measuring cup onto mixing bowl lid".'
        )
    if any(
        _BEANS.search(line) and _DRIED.search(line) and not _TINNED.search(line)
        for line in recipe.ingredients
    ) and not _beans_boiled(recipe):
        problems.append(
            "Dried kidney beans are poisonous until boiled. Best use tinned ones. Otherwise say to "
            "soak them for at least 5 hours, discard the water, and boil them briskly for 10 "
            "minutes in fresh water, counted from a full boil, before cooking them any slower. In "
            "the Thermomix that takes at least 25 min at 100°C from cold."
        )
    everything = " ".join([*(text for _, _, text in _texts(recipe)), *(recipe.hints or [])])
    if any(_RAW.search(i) and not _NOT_RAW.search(i) for i in recipe.ingredients) and (
        not _DONE.search(everything)
    ):
        warnings.append(
            "Poultry and mince: say to check that the thickest part has reached 75°C for 30 "
            "seconds, and to cook on if it hasn't."
        )
    return list(dict.fromkeys(problems)), list(dict.fromkeys(warnings))
