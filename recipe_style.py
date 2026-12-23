"""
Recipe Style

Makes a recipe look like one of Cookidoo's own: finds the amount in an ingredient, links the
ingredients the steps use, and reviews what a Cookidoo editor would send back.

Guesses are conservative: a wrong amount or link shows on the Thermomix, while a missing one is
only asked for.
"""

import json
import re
import unicodedata
from collections.abc import Iterable, Iterator

from pydantic import ValidationError

from schemas import PLACEHOLDER, CustomRecipe, IngredientLink, ManualSettings, Step

Span = tuple[int, int]

# --- Amounts -------------------------------------------------------------------------------

_FRACTIONS = {"¼": 0.25, "½": 0.5, "¾": 0.75, "⅓": 0.333, "⅔": 0.667, "⅛": 0.125}
_F = "[" + "".join(_FRACTIONS) + "]"
_THOUSANDS = r"\d{1,3}(?:[.,'’ \u00a0\u202f]\d{3})+(?!\d)"
_NUMBER = (
    rf"(?:{_THOUSANDS}|\d{{1,6}}\s*{_F}|{_F}|(?:\d{{1,6}}\s+)?\d{{1,3}}/[1-9]\d?(?!\d)"
    r"|\d{1,6}(?:[.,]\d{1,3})?(?!\d))"
)
# The unit as Cookidoo stores it, "" for one whose name there we don't know: then only the
# number is sent. A word not listed here is part of the ingredient ("2 cloves")
_UNITS = {
    "g": "g", "gram": "g", "grams": "g", "gr": "g", "kg": "kg", "mg": "mg",
    "ml": "ml", "cl": "cl", "dl": "dl", "l": "l",
    "tsp": "tsp", "tbsp": "tbsp",
    "teaspoon": "teaspoon", "teaspoons": "teaspoon",
    "tablespoon": "tablespoon", "tablespoons": "tablespoon",
    "pinch": "pinch", "pinches": "pinch", "sprig": "sprig", "sprigs": "sprigs",
    "cup": "", "cups": "",
    "el": "", "tl": "", "prise": "", "prisen": "", "esslöffel": "", "teelöffel": "",
    "c. à soupe": "", "c. à café": "", "c. à s.": "", "c. à c.": "", "càs": "", "càc": "",
    "cuillère à soupe": "", "cuillères à soupe": "", "cuillère à café": "",
    "cuillères à café": "", "pincée": "", "pincées": "",
}  # fmt: skip
_UNIT_WORDS = "|".join(re.escape(u) for u in sorted(_UNITS, key=len, reverse=True))
_AMOUNT = re.compile(
    rf"\s*(?P<low>{_NUMBER})(?:\s*(?:[-–—]|\bto\b|\bà\b|\bbis\b)\s*(?P<high>{_NUMBER}))?"
    rf"(?:\s*(?P<unit>{_UNIT_WORDS})(?![\w'’]))?",
    re.IGNORECASE,
)
# "2 cm piece", "1 x 400 g tin", "70% chocolate", "2-minute noodles": not an amount to weigh
_NOT_AMOUNT = re.compile(r"\s*(?:[x×]\s*\d|%|°|[-–/]|(?:cm|mm|inch|inches)\b)|\w", re.IGNORECASE)


def _value(number: str, unit: str) -> float | int | None:
    """The number, or None when its separators could be read both ways."""
    if re.fullmatch(_THOUSANDS, number) and not number.startswith("0"):
        separators = set(re.findall(r"\D", number))
        if separators == {" "}:
            return None  # "1 400 g tin" or 1400 g?
        if unit in {"g", "mg", "ml"} or not separators & {".", ","}:
            return int(re.sub(r"\D", "", number))
        if unit not in {"kg", "l"} or len(separators) > 1:
            return None
    total = 0.0
    for part in re.findall(rf"{_F}|\d+/\d+|\d+(?:[.,]\d+)?", number):
        if part in _FRACTIONS:
            total += _FRACTIONS[part]
        elif "/" in part:
            top, bottom = part.split("/")
            total += round(int(top) / int(bottom), 3)
        else:
            total += float(part.replace(",", "."))
    return int(total) if total.is_integer() else total


def _amount_match(text: str) -> re.Match[str] | None:
    match = _AMOUNT.match(text)
    return match if match and not _NOT_AMOUNT.match(text, match.end()) else None


def amount_annotations(text: str) -> list[dict]:
    """
    The amount at the start of an ingredient, as Cookidoo stores it ("40 g Parmesan" is
    {"amount": 40, "unit": "g", "unitText": "g"} at characters 0 to 4); [] without one.
    """
    if not (match := _amount_match(text)):
        return []
    unit = _UNITS[match["unit"].lower()] if match["unit"] else ""
    amount = _value(match["low"], unit)
    if amount is None:
        return []
    data: dict[str, object] = {"amount": amount}
    if match["high"]:
        highest = _value(match["high"], unit)
        if highest is None or highest <= amount:
            return []
        data["amountMax"] = highest
    if unit:
        data |= {"unit": unit, "unitText": match["unit"]}
    start = match.start("low")
    end = match.end() if unit else match.end("high") if match["high"] else match.end("low")
    # Offsets are UTF-16 units; every character of an amount is one of them
    return [{"type": "VOLUME", "position": {"offset": start, "length": end - start}, "data": data}]


# --- Words ---------------------------------------------------------------------------------


def _fold(word: str) -> str:
    """Lower case without accents: Äpfel is apfel, bœuf is boeuf."""
    word = word.lower().replace("œ", "oe").replace("æ", "ae").replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFKD", word) if not unicodedata.combining(c))


def _word_set(text: str) -> set[str]:
    return set(_fold(text).split())


# Words that don't say which food it is
_SMALL_WORDS = _word_set(
    "a an the and or of to in on at for with plus extra into from some more about approx each no "
    "fresh freshly large small medium red white brown black green yellow dark light ground dried "
    "chopped grated sliced crushed whole plain raw cooked unsalted salted sweet hot cold warm "
    "cooking extra virgin baby boneless skinless ripe good quality finely roughly "
    "le la les l de du des d un une et ou au aux en pour avec sur dans plus frais fraîche gros "
    "der die das den dem ein eine einen und oder mit zum zur im am aus von frisch frische type "
    "el los las una y o con para il lo gli i dei del della di e"
)
# How an ingredient is cut or packed, not what it is: "2 garlic cloves" is called "garlic"
_PARTS = _word_set(
    "clove cloves leaf leaves sprig sprigs stalk stalks stick sticks slice slices piece pieces "
    "breast breasts thigh thighs fillet fillets rib ribs head heads bunch handful tin tins can "
    "cans jar jars packet packets cube cubes sheet sheets knob bottle "
    "gousse gousses feuille feuilles brin brins tranche tranches botte boîte boîtes sachet sachets "
    "verre verres pot pots filet filets morceau morceaux noix "
    "zehe zehen blatt blätter zweig zweige scheibe scheiben bund dose dosen glas päckchen pck "
    "würfel stück stücke stange stangen becher"
)
_REST = re.compile(
    r"\b(?:reserved|remaining|rest|leftover|half|réserv\w*|restant\w*|reste|moitié|restlich\w*|"
    r"übrig\w*|hälfte|beiseite|reservad\w*|restante\w*|mitad)\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
# Where the name ends: "butter, softened", "butter at room temperature", "flour for dusting"
_NAME_END = re.compile(
    r"[,(;:]|\s[-–]\s|\s(?:at|for|cut|on|in|to|or|plus|type|pour|à|en|ou|coupée?s?|für|zum|zur|in|"
    r"oder|para|per)\s",
    re.IGNORECASE,
)


def _name(ingredient: str) -> str:
    """The food without amount, packing and preparation: "2 gousses d'ail, pelées" is "ail"."""
    match = _amount_match(ingredient)
    rest = ingredient[match.end() :] if match else ingredient
    rest = _NAME_END.split(rest.strip() + " ", maxsplit=1)[0]
    words = list(_WORD.finditer(rest))
    linking = {"of", "de", "d", "du", "des", "di"}
    while len(words) > 1 and _fold(words[0][0]) in _PARTS | linking:
        words.pop(0)
    return rest[words[0].start() :].strip() if words else ""


def _words(text: str) -> set[str]:
    folded = {_fold(w[0]) for w in _WORD.finditer(text)}
    return {w for w in folded if len(w) > 1 and w not in _SMALL_WORDS and w not in _PARTS}


def _singular(word: str) -> set[str]:
    """The word and what it could be the plural of, in English, French or German."""
    forms = {word}
    for ending, singular, shortest in (
        ("ies", "y", 5), ("ves", "f", 5), ("es", "", 5), ("s", "", 4), ("x", "", 5),
        ("en", "", 6), ("n", "", 5), ("e", "", 5),
    ):  # fmt: skip
        if word.endswith(ending) and len(word) >= shortest and not word.endswith("ss"):
            forms.add(word.removesuffix(ending) + singular)
    return forms


def _alike(a: str, b: str) -> bool:
    """The same word in singular or plural: tomato/tomatoes, berry/berries, Zwiebel/Zwiebeln."""
    a, b = _fold(a), _fold(b)
    return a in _singular(b) or b in _singular(a)


def _related(a: str, b: str) -> bool:
    """Could two ingredients be the same food? Lenient: used to refuse only clear mistakes."""
    left, right = _words(_name(a) or a), _words(_name(b) or b)
    if not (left and right):  # a script without word boundaries, or only small words: don't judge
        return True
    return any(
        _alike(x, y) or (min(len(x), len(y)) > 3 and (x.endswith(y) or y.endswith(x)))
        for x in left  # "Mehl" for "Weizenmehl"
        for y in right
    )


def _names(line: str, words: str) -> bool:
    """Do the words name this ingredient: is each of them in it?"""
    wanted, listed = _words(_name(words) or words), _words(_name(line))
    return bool(wanted) and all(any(_alike(w, x) for x in listed) for w in wanted)


# --- Links ---------------------------------------------------------------------------------


def _is_word(text: str, start: int, end: int) -> bool:
    before, after = text[start - 1 : start], text[end : end + 1]
    return not (
        (before.isalnum() and text[start].isalnum())
        or (after.isalnum() and text[end - 1].isalnum())
    )


def _occurrences(text: str, words: str) -> Iterator[Span]:
    start = text.find(words)
    while start >= 0:
        yield start, start + len(words)
        start = text.find(words, start + 1)


def _is_free(span: Span, taken: Iterable[Span]) -> bool:
    return not any(span[0] < end and start < span[1] for start, end in taken)


def place(text: str, words: str, taken: Iterable[Span] = ()) -> Span | None:
    """
    Where to highlight words in a step: the first occurrence that is free and not inside
    another word ("oil" in "Boil the oil"), else the first free one.
    """
    taken = list(taken)
    free = [span for span in _occurrences(text, words) if _is_free(span, taken)]
    return next((span for span in free if _is_word(text, *span)), free[0] if free else None)


def place_links(
    text: str, links: list[IngredientLink], taken: Iterable[Span] = ()
) -> list[Span | None]:
    """The position of each link; longer ones first, so "red onion" keeps "onion" off it."""
    used = list(taken)
    spans: list[Span | None] = [None] * len(links)
    for index in sorted(range(len(links)), key=lambda i: -len(links[i].text)):
        if span := place(text, links[index].text, used):
            spans[index] = span
            used.append(span)
    return spans


def blank(text: str) -> str:
    """The step text with its placeholders blanked out, positions unchanged."""
    return text.replace(PLACEHOLDER, "\0" * len(PLACEHOLDER))


def _text(step: str | Step) -> str:
    return blank(step if isinstance(step, str) else step.text)


def _links(step: str | Step) -> list[IngredientLink]:
    return [] if isinstance(step, str) else step.ingredients


# Words that make another food of the one before or after: onion powder, peanut butter
_MAKES_ANOTHER = _word_set(
    "mixture mix powder paste sauce stock seed seeds bean beans juice oil dough batter milk butter "
    "cream soup water zest syrup vinegar flakes crumbs cake pie bread salad wrap paper bowl tin "
    "tray mill spray snap snaps"
)
_ANOTHER_KIND = _word_set(
    "coconut peanut almond cashew oat soy rice cocoa sesame vegetable chicken beef fish onion "
    "garlic tomato lemon lime orange sour ice baking icing sweet cream buttered rose boiling "
    "sparkling pasta corn curry chilli mustard celery fennel"
)
# "Butter a cake tin.", "Flour the bench.", "Salt generously.": a verb, not the ingredient
_VERBS = _word_set(
    "butter flour oil salt sugar pepper season water dust juice zest toast roast sauce cream ice "
    "glaze crumb crumble core beurrer fariner"
)
_AFTER_A_FOOD = _word_set(
    "and or into to in with over on onto for until then plus together evenly from at while if "
    "und oder in mit zu dazu zugeben hinzufügen geben auf bis dann "
    "et ou dans avec sur puis jusque à au "
)


def _gap(text: str, left: re.Match[str], right: re.Match[str]) -> bool:
    return not text[left.end() : right.start()].strip()


def _mentions(text: str, name: str, avoid: set[str], taken: list[Span]) -> Iterator[Span]:
    """Where a step names the food itself, leaving out look-alikes ("coconut milk" for milk)."""
    wanted = [w[0] for w in _WORD.finditer(name)]
    found = list(_WORD.finditer(text))
    size = len(wanted)
    own = {_fold(w) for w in wanted}
    for index in range(len(found) - size + 1) if size else ():
        run = found[index : index + size]
        if not all(_alike(got[0], want) for got, want in zip(run, wanted, strict=True)):
            continue
        span = run[0].start(), run[-1].end()
        before = found[index - 1] if index and _gap(text, found[index - 1], run[0]) else None
        after = found[index + size] if index + size < len(found) else None
        after = after if after and _gap(text, run[-1], after) else None
        if not _is_free(span, taken):
            continue
        if after and _fold(after[0]) in _MAKES_ANOTHER - own:
            continue
        if before and _fold(before[0]) in (_ANOTHER_KIND | avoid) - own:
            continue
        starts = not text[: span[0]].strip() or bool(re.search(r"[.!?:]\s*$", text[: span[0]]))
        if starts and size == 1 and after and _fold(wanted[0]) in _VERBS:
            continue
        yield span


def _candidates(line: str, others: list[str], language: str) -> list[str]:
    """What a step may call the ingredient: its whole name, or its main word if only it has it."""
    name = _name(line)
    words = [w[0] for w in _WORD.finditer(name) if _fold(w[0]) not in _PARTS]
    names = [name] if len(_fold(name)) > 1 else []
    if len(words) > 1:
        main = words[0] if language[:2].lower() in {"fr", "es", "it", "pt"} else words[-1]
        shared = any(_alike(main, w) for other in others for w in _words(_name(other)))
        if len(main) > 2 and _fold(main) not in _SMALL_WORDS and not shared:
            names.append(main)
    elif words and words[0] != name:
        names.append(words[0])
    return names


def _is_heading(line: str) -> bool:
    return line.rstrip().endswith(":")


def _unused(recipe: CustomRecipe) -> list[str]:
    """Ingredient lines no step links to."""
    links = [link.ingredient for step in recipe.steps for link in _links(step)]
    partial = [link for link in links if link not in recipe.ingredients]
    return [
        line
        for line in dict.fromkeys(recipe.ingredients)
        if line not in links
        and not _is_heading(line)
        and not any(_related(line, link) for link in partial)
    ]


def tidy(recipe: CustomRecipe, language: str = "en") -> CustomRecipe:
    """
    A new recipe with its ingredient links completed. A link that only names an ingredient gets
    the listed line, so the amount shows on the Thermomix; an ingredient no step links to is
    linked where a step first names it, when that is unambiguous.
    """
    recipe = recipe.model_copy(deep=True)
    listed = {" ".join(line.lower().split()): line for line in recipe.ingredients}
    links = [link for step in recipe.steps for link in _links(step)]
    for link in links:
        link.ingredient = listed.get(" ".join(link.ingredient.lower().split()), link.ingredient)
    for link in links:
        if link.ingredient in recipe.ingredients or _amount_match(link.ingredient):
            continue
        if _REST.search(link.ingredient):
            continue
        linked = {other.ingredient for other in links}
        meant = [line for line in recipe.ingredients if _names(line, link.ingredient)]
        if len(meant) == 1 and meant[0] not in linked:
            link.ingredient = meant[0]

    _link_written_amounts(recipe)
    # Longer names first: "red onion" before "onion"
    for line in sorted(_unused(recipe), key=lambda line: -len(_name(line))):
        others = [other for other in recipe.ingredients if other != line]
        avoid = {w for other in others for w in _words(_name(other))}
        for name in _candidates(line, others, language):
            if _link_first_mention(recipe, line, name, avoid):
                break
    return recipe


def _add_link(recipe: CustomRecipe, index: int, span: Span, ingredient: str) -> bool:
    step = recipe.steps[index]
    text, links = _text(step), _links(step)
    link = IngredientLink(text=text[slice(*span)], ingredient=ingredient)
    # Links hold words, not positions: only add one that will be placed where it was found
    if place_links(text, [*links, link])[-1] != span:
        return False
    placed = sorted(
        zip(place_links(text, [*links, link]), range(len(links) + 1), [*links, link], strict=True),
        key=lambda item: (item[0] or (0, 0), item[1]),
    )
    source = step if isinstance(step, str) else step.text
    settings = [] if isinstance(step, str) else step.settings
    recipe.steps[index] = Step(text=source, settings=settings, ingredients=[p[2] for p in placed])
    return True


def _link_written_amounts(recipe: CustomRecipe) -> None:
    """Link "50 g sugar" written in a step that uses part of the listed "100 g sugar"."""
    foods = [line for line in recipe.ingredients if _name(line)]
    for index in range(len(recipe.steps)):
        text = _text(recipe.steps[index])
        for start in re.finditer(r"(?<![\w.,/°–-])(?<![–-]\s)(?=[\d¼½¾⅓⅔⅛])", text):
            match = _AMOUNT.match(text, start.start())
            if not match or not match["unit"]:
                continue
            after = list(_WORD.finditer(text, match.end()))
            if after and _fold(after[0][0]) in {"of", "de", "d"}:
                after.pop(0)
            for line in foods:
                size = len(_WORD.findall(_name(line)))
                run = after[:size]
                if len(run) < size or not _names(line, " ".join(w[0] for w in run)):
                    continue
                rest = after[size] if len(after) > size else None
                if rest and _gap(text, run[-1], rest) and _fold(rest[0]) not in _AFTER_A_FOOD:
                    continue  # "30 g sugar snap peas" is not sugar
                span = start.start(), run[-1].end()
                taken = [s for s in place_links(text, _links(recipe.steps[index])) if s]
                if _is_free(span, taken):
                    written = text[slice(*span)]
                    same = " ".join(written.lower().split()) == " ".join(line.lower().split())
                    _add_link(recipe, index, span, line if same else written)
                break


def _link_first_mention(recipe: CustomRecipe, line: str, name: str, avoid: set[str]) -> bool:
    for index, step in enumerate(recipe.steps):
        text = _text(step)
        taken = [span for span in place_links(text, _links(step)) if span]
        for span in _mentions(text, name, avoid, taken):
            if _add_link(recipe, index, span, line):
                return True
    return False


# --- Settings typed as text ------------------------------------------------------------------

_SPEED_NUMBER = r"\d{1,2}(?:[.,]\d)?(?!\d)"
_SPEED_WORD = (
    r"(?:speed|vitesse|stufe|velocidad|velocità|velocidade|snelheid)\s*"
    rf"(?:{_SPEED_NUMBER}(?:\s*[-–]\s*{_SPEED_NUMBER})?|soft|mijotage|cuchara|soffio)"
    r"|stirring\s+speed|sanftrührstufe"
)
_SECONDS = r"seconds?|secondes?|secs?|sekunden?|sek|segundos?|secondi|s"
_MINUTES = r"minutes?|mins?|minuten?|minutos?|minuti"
_HOURS = r"hours?|heures?|hrs?|stunden?|std|horas?|ore|h"
_ONE_TIME = rf"(?<!\d)\d{{1,4}}(?:[.,]\d{{1,2}})?\s*(?:{_SECONDS}|{_MINUTES}|{_HOURS})\b\.?"
_DURATION = rf"{_ONE_TIME}(?:\s*{_ONE_TIME}){{0,2}}"
_HEAT = r"(?<!\d)\d{2,3}\s*°(?:\s*[CF]\b)?|varoma"
_REVERSE = r"reverse|sens\s+inverse|linkslauf|giro\s+(?:a\s+la\s+)?izquierda|antiorario"
_ONLY_THERMOMIX = re.compile(rf"{_SPEED_WORD}|varoma|{_REVERSE}|turbo", re.IGNORECASE)
_SLASHED = re.compile(
    rf"{_DURATION}(?:\s*/\s*(?:{_SPEED_WORD}|{_HEAT}|{_REVERSE}|{_DURATION}))+"
    rf"|turbo\s*/\s*{_DURATION}",
    re.IGNORECASE,
)
_SPEED = re.compile(_SPEED_WORD, re.IGNORECASE)
_TIMED = re.compile(_DURATION, re.IGNORECASE)
_OTHER_MACHINE = re.compile(
    r"\b(?:hand|stand|electric|mixer|beaters?|hob|stove\w*|cooktop|oven|herd|kochplatte|ofen|"
    r"backofen|handrührgerät|handmixer|batteur|plaque|four|robot|air\s*fryer|microwave|grill)\b",
    re.IGNORECASE,
)
_ICON = re.compile("[\ue000-\uf8ff]")  # Cookidoo's symbols: a setting no custom recipe can hold


def typed_settings(step: str | Step) -> str | None:
    """Thermomix settings written into the text ("5 sec/speed 5"), which would preset nothing."""
    text = _text(step)
    if _ICON.search(text):
        return None
    for match in _SLASHED.finditer(text):
        # A time and a temperature alone can be the oven's: "20 min/160°C"
        if _ONLY_THERMOMIX.search(match[0]):
            return match[0].strip()
    if _OTHER_MACHINE.search(text):
        return None
    # "Mix for 20 seconds on speed 4", in one sentence
    for sentence in re.split(r"(?<=[^\W\d]{4})[.!?]\s|\n", text):
        if (speed := _SPEED.search(sentence)) and (time := _TIMED.search(sentence)):
            return sentence[min(speed.start(), time.start()) : max(speed.end(), time.end())]
    return None


def as_settings(typed: str) -> dict | None:
    """The settings object for "5 sec/speed 5", or None when it isn't clear or not allowed."""
    if not (_SLASHED.fullmatch(typed) and (speed := _SPEED.search(typed))):
        return None
    seconds, times = 0.0, _TIMED.findall(typed)
    if len(times) != 1:
        return None
    for one in re.finditer(_ONE_TIME, times[0], re.IGNORECASE):
        number, unit = re.match(r"([\d.,]+?)\s*([^\W\d]+)", one[0]).groups()  # type: ignore[union-attr]
        for pattern, factor in ((_SECONDS, 1), (_MINUTES, 60), (_HOURS, 3600)):
            if re.fullmatch(pattern, unit, re.IGNORECASE):
                seconds += float(number.replace(",", ".")) * factor
                break
    settings: dict[str, object] = {"time": round(seconds)}
    if heat := re.search(_HEAT, typed, re.IGNORECASE):
        if heat[0].upper().endswith("F"):
            return None
        settings["temperature"] = re.sub(r"\D", "", heat[0]) or "varoma"
    values = re.findall(_SPEED_NUMBER, speed[0])
    if len(values) > 1:  # "speed 5-9": a preset has one speed
        return None
    settings["speed"] = values[0].replace(",", ".").removesuffix(".0") if values else "soft"
    if re.search(_REVERSE, typed, re.IGNORECASE):
        settings["reverse"] = True
    try:
        ManualSettings.model_validate(settings)
    except ValidationError:
        return None
    return settings


# --- Review ----------------------------------------------------------------------------------


def review(recipe: CustomRecipe, *, new: bool) -> tuple[list[str], list[str]]:
    """
    (problems, suggestions) of a recipe. One already on Cookidoo is only refused for settings
    typed as text that a preset can hold; its links are the user's or Cookidoo's own.
    """
    problems, suggestions = [], []
    links = problems if new else suggestions
    presets, first_use = 0.0, {}
    for number, step in enumerate(recipe.steps, 1):
        if typed := typed_settings(step):
            example = as_settings(typed)
            how = f", with settings [{json.dumps(example)}]" if example else ""
            # A copied recipe can hold what no preset can, e.g. "1 min/speed 5-9"
            (problems if new or example else suggestions).append(
                f'Step {number}: "{typed}" is typed as text, so the Thermomix would not preset '
                f"it. Make the step an object and write {PLACEHOLDER} in its place{how}. (For "
                'another appliance, name it: "on the stovetop", "with a hand mixer".)'
            )
        if isinstance(step, str):
            continue
        presets += sum(getattr(s, "time", 0) for s in step.settings)
        if len(step.settings) > 3:
            suggestions.append(
                f"Step {number} has {len(step.settings)} settings: split it, Cookidoo uses 1 to 3."
            )
        spans = place_links(blank(step.text), step.ingredients)
        for link, span in zip(step.ingredients, spans, strict=True):
            if span is None:
                links.append(
                    f"Step {number}: {link.text!r} overlaps another ingredient link of the step."
                )
            if link.ingredient in recipe.ingredients:
                first_use.setdefault(link.ingredient, (number, span or (0, 0)))
            elif not _REST.search(link.ingredient) and not any(
                _related(line, link.ingredient) for line in recipe.ingredients
            ):
                links.append(
                    f"Step {number}: {link.ingredient!r} is not in the ingredient list. Use the "
                    'listed line, part of its amount ("30 g water" of "530 g water"), or '
                    '"reserved …" for something set aside earlier.'
                )
    if unused := _unused(recipe):
        links.append(
            "No step uses these ingredients: "
            + "; ".join(repr(line) for line in unused)
            + ". Name each one in the step that adds it and link it, so that its amount shows on "
            "the Thermomix."
        )
    order = [line for line in dict.fromkeys(recipe.ingredients) if line in first_use]
    for before, after in zip(order, order[1:], strict=False):
        if first_use[after] < first_use[before]:
            suggestions.append(
                f"List the ingredients in the order they are used: {after!r} is used before "
                f"{before!r}."
            )
            break
    if by_volume := [
        line
        for line in recipe.ingredients
        if re.match(rf"\s*{_NUMBER}\s*(?:ml|cl|dl|l|litres?|liters?|cups?)\b", line, re.IGNORECASE)
    ]:
        suggestions.append(
            "Give liquids and cup measures in grams, to weigh them into the bowl: "
            + "; ".join(repr(line) for line in by_volume)
        )
    if presets > recipe.total_time * 60:
        suggestions.append(
            f"The settings add up to {round(presets / 60)} min, more than the total time of "
            f"{recipe.total_time} min."
        )
    return problems, suggestions
