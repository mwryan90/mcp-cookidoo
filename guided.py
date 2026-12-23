"""
Guided Cooking Settings

Converts structured steps to and from the Cookidoo annotations that preset the Thermomix
(time, temperature, speed, direction, modes) and link ingredient mentions to the list.
"""

import re
from collections.abc import Mapping

from cookidoo_api import (
    CookidooCustomAnnotation,
    CookidooCustomRecipe,
    CookidooInstruction,
    CookidooTemperatureSetting,
    CookidooTTSAnnotation,
)
from pydantic import TypeAdapter, ValidationError

from recipe_style import amount_annotations, blank, place, place_links
from schemas import (
    DEFAULT_UNIT,
    MAX_MINUTES,
    PLACEHOLDER,
    BlendSettings,
    BrowningSettings,
    DoughSettings,
    IngredientLink,
    ManualSettings,
    RiceCookerSettings,
    SteamingSettings,
    Step,
    StepSettings,
    TurboSettings,
    WarmUpSettings,
)

_WORDS = {
    "fr": {
        "speed": "vitesse",
        "soft": "vitesse mijotage",
        "reverse": "sens inverse",
        "dough": "Pétrin",
        "browning": "Rissolage",
        "gentle": "doux",
        "intense": "intense",
        "steaming": "Cuisson vapeur",
        "varoma": "Varoma",
        "simmering_basket": "panier cuisson",
        "varoma_and_simmering_basket": "Varoma et panier cuisson",
        "turbo": "Turbo",
        "pulses": "{n} fois",
        "rice_cooker": "Rice cooker",
        "warm_up": "Réchauffage",
        "blend": "Mixage",
    },
    "en": {
        "speed": "speed",
        "soft": "stirring speed",
        "reverse": "reverse",
        "dough": "Dough",
        "browning": "Browning",
        "gentle": "gentle",
        "intense": "intense",
        "steaming": "Steaming",
        "varoma": "Varoma",
        "simmering_basket": "simmering basket",
        "varoma_and_simmering_basket": "Varoma and simmering basket",
        "turbo": "Turbo",
        "pulses": "{n} times",
        "rice_cooker": "Rice Cooker",
        "warm_up": "Warm Up",
        "blend": "Blend",
    },
    # Notation of the cookidoo.de recipe editor, as recorded by tobilektri/mcp-cookidoo (MIT,
    # see NOTICE): "3 Min./120°C/Linkslauf/Stufe 1", "Stufe 0,5", "Turbo/0.5 Sek./3x"
    "de": {
        "speed": "Stufe",
        "soft": "Sanftrührstufe",
        "reverse": "Linkslauf",
        "dough": "Teig kneten",
        "browning": "Anbraten",
        "gentle": "Leicht",
        "intense": "Intensiv",
        "steaming": "Dampfgaren",
        "varoma": "im Varoma",
        "simmering_basket": "im Gareinsatz",
        "varoma_and_simmering_basket": "in beidem",
        "turbo": "Turbo",
        "pulses": "{n}x",
        "rice_cooker": "Reis kochen",
        "warm_up": "Erwärmen",
        "blend": "Pürieren",
        "h": "Std.",
        "min": "Min.",
        "sec": "Sek.",
        "decimal_speed": ",",
    },
}
_ACCESSORIES = {
    "varoma": "Varoma",
    "simmering_basket": "SimmeringBasket",
    "varoma_and_simmering_basket": "VaromaAndSimmeringBasket",
}
_SETTINGS = TypeAdapter(StepSettings)

# Symbols of Cookidoo's icon font (Unicode private use area). Its editor writes them into the
# text of a setting ("Dough \ue001/2 min", "10 min/100°C/\ue003/speed \ue002"); Cookidoo and the
# Thermomix draw them as icons. Verified for English, so other languages keep words.
STIR_ICON, REVERSE_ICON = "\ue002", "\ue003"
_MODE_ICONS = {
    "dough": "\ue001",
    "steaming": "\ue008",
    "turbo": "\ue00b",
    "rice_cooker": "\ue00d",
    "warm_up": "\ue019",
    "blend": "\ue01e",
    "browning": "\ue026",
}
# Modes that only catalogue recipes have: slow cook, fermentation, thicken
_OTHER_MODE_ICONS = "\ue018\ue02e\ue031"
_UNPUBLISHED = re.compile(r"High Temp\. ?\ue026")
UNKNOWN_ICON = "[?]"


def _words(language: str) -> dict[str, str]:
    return _WORDS.get(language.split("-")[0].lower(), _WORDS["en"])


def readable(text: str, language: str = "en") -> str:
    """Step text with Cookidoo's icons turned back into words, for the chat and for files."""
    if not re.search("[\ue000-\uf8ff]", text):
        return text
    words = _words(language)
    text = _UNPUBLISHED.sub("High Temp. (time and temperature only shown on the Thermomix)", text)
    text = re.sub(rf"(?:\b{words['speed']}\s*)?{STIR_ICON}", words["soft"], text)
    text = text.replace(REVERSE_ICON, words["reverse"])
    text = re.sub(f" ?[{''.join(_MODE_ICONS.values())}{_OTHER_MODE_ICONS}]", "", text)
    text = re.sub("[\ue000-\uf8ff]", UNKNOWN_ICON, text)
    # What an icon leaves behind: "Dough /2 min", "100°C//speed 1"
    return re.sub(r"[ \t]+([/.,])", r"\1", re.sub(r"/{2,}", "/", text))


def format_time(seconds: float, language: str = "en") -> str:
    words = _words(language)
    sec = words.get("sec", "sec")
    if seconds < 1:
        return f"{seconds:g} {sec}"
    if seconds == 3600 and words is _WORDS["en"]:  # as in Cookidoo's own recipes
        return "60 min"
    hours, rest = divmod(int(seconds), 3600)
    minutes, seconds = divmod(rest, 60)
    parts = [(hours, words.get("h", "h")), (minutes, words.get("min", "min")), (seconds, sec)]
    return " ".join(f"{value} {unit}" for value, unit in parts if value)


def render(settings: StepSettings, language: str) -> str:
    """
    Settings as written in the step, e.g. "3 min/120°C/vitesse 1", in English with the icons
    of Cookidoo's own recipes (readable() turns them into words).
    """
    words = _words(language)
    if words is _WORDS["en"]:
        words = words | {"soft": f"speed {STIR_ICON}", "reverse": REVERSE_ICON}
        words |= {mode: f"{words[mode]} {icon}" for mode, icon in _MODE_ICONS.items()}
    decimal = words.get("decimal_speed", ".")

    def speed(value: str) -> str:
        if value == "soft":
            return words["soft"]
        return f"{words['speed']} {value.replace('.', decimal)}"

    def time(seconds: float) -> str:
        return format_time(seconds, language)

    match settings:
        case ManualSettings():
            parts = [time(settings.time)]
            if settings.temperature == "varoma":
                parts.append("Varoma")
            elif settings.temperature is not None:
                parts.append(f"{settings.temperature}°C")
            parts += [words["reverse"]] if settings.reverse else []
            parts.append(speed(settings.speed))
        case DoughSettings():
            parts = [words["dough"], time(settings.time)]
        case BrowningSettings():
            parts = [words["browning"], time(settings.time), f"{settings.temperature}°C"]
            parts.append(words[settings.power])
        case SteamingSettings():
            parts = [words["steaming"], time(settings.time), words[settings.accessory]]
            parts += [words["reverse"]] if settings.reverse else []
            parts.append(speed(settings.speed))
        case TurboSettings():
            parts = [words["turbo"], time(settings.time)]
            if settings.pulses > 1:  # pulses are a TM7 setting; one pulse is the default
                parts.append(words["pulses"].format(n=settings.pulses))
        case RiceCookerSettings():
            parts = [words["rice_cooker"]]
        case WarmUpSettings():
            parts = [words["warm_up"], f"{settings.temperature}°C", speed(settings.speed)]
        case BlendSettings():
            parts = [words["blend"], time(settings.time), speed(settings.speed)]
    return "/".join(parts)


def _celsius(value: str) -> dict[str, str]:
    return {"value": value, "unit": "C"}


def _annotation(settings: StepSettings, slot: str):
    """The Cookidoo annotation presetting these settings on the machine."""
    if isinstance(settings, ManualSettings):
        temperature = None
        if settings.temperature == "varoma":
            # The editor saves {"value": "varoma", "unit": "C"}; cookidoo-api always drops the
            # unit for Varoma, and Cookidoo accepts both
            temperature = CookidooTemperatureSetting("varoma", None)
        elif settings.temperature is not None:
            temperature = CookidooTemperatureSetting(settings.temperature, "C")
        return CookidooTTSAnnotation(
            slot=slot,
            time=settings.time,
            temperature=temperature,
            speed=settings.speed,
            direction="CCW" if settings.reverse else None,
        )
    match settings:
        case DoughSettings():
            data = {"time": settings.time}
        case BrowningSettings():
            power = settings.power.capitalize()
            data = {"time": settings.time, "temperature": _celsius(settings.temperature)}
            data["power"] = power
        case SteamingSettings():
            data = {"time": settings.time, "speed": settings.speed}
            data["direction"] = "CCW" if settings.reverse else "CW"
            data["accessory"] = _ACCESSORIES[settings.accessory]
        case TurboSettings():
            data = {"time": settings.time}
            if settings.pulses > 1:  # TM7 only; the editor sends no pulseCount otherwise
                data["pulseCount"] = settings.pulses
        case RiceCookerSettings():
            data = {}
        case WarmUpSettings():
            data = {"temperature": _celsius(settings.temperature), "speed": settings.speed}
        case BlendSettings():
            data = {"time": settings.time, "speed": settings.speed}
    return CookidooCustomAnnotation("MODE", slot, data, settings.mode)


class _Slot(str):
    """The words of an annotation, and where they are in the step."""

    start: int


class _StepText(str):
    """
    A step text that places annotations where we want them: cookidoo-api takes the first
    occurrence of the words, which is in "Boil" for the oil of "Boil the oil".
    """

    def index(self, sub: str, *args) -> int:  # type: ignore[override]
        return sub.start if isinstance(sub, _Slot) else super().index(sub, *args)


def _slot(text: str, start: int, end: int) -> _Slot:
    slot = _Slot(text[start:end])
    slot.start = start
    return slot


def to_instruction(step: str | Step, language: str) -> str | CookidooInstruction:
    """A step as sent to Cookidoo, with its settings and links as annotations."""
    if isinstance(step, str):
        return step
    text, annotations, taken = step.text, [], []
    for settings in step.settings:
        slot = render(settings, language)
        position = text.index(PLACEHOLDER)
        if slot in text[:position]:
            raise ValueError(
                f"{readable(slot, language)!r} is written twice in one step: split the step"
            )
        text = text.replace(PLACEHOLDER, slot, 1)
        taken.append((position, position + len(slot)))
        annotations.append(_annotation(settings, slot))
    for link, span in zip(
        step.ingredients, place_links(text, step.ingredients, taken), strict=True
    ):
        # Cookidoo's own recipes can link the same words twice ("salt and pepper")
        if span is None and not (span := place(text, link.text, taken)):
            raise ValueError(f"the ingredient link {link.text!r} overlaps a setting")
        # Not CookidooIngredientAnnotation: it sends no amount, and refuses what Cookidoo's own
        # recipes do, linking part of an ingredient ("30 g water" of "530 g water")
        amount = amount_annotations(link.ingredient)
        data = {"description": {"text": link.ingredient, "annotations": amount}}
        annotations.append(CookidooCustomAnnotation("INGREDIENT", _slot(text, *span), data))
    return CookidooInstruction(_StepText(text), annotations=annotations)


def _span(text: str, position: object) -> tuple[int, int] | None:
    """Python string indices of a Cookidoo position, given in UTF-16 code units."""
    if not isinstance(position, Mapping):
        return None
    offset, length = position.get("offset"), position.get("length")
    if not isinstance(offset, int) or not isinstance(length, int):
        return None
    units, start = 0, None
    for index, char in enumerate(text + "\0"):
        if units == offset:
            start = index
        if start is not None and units == offset + length:
            return start, index
        units += 2 if ord(char) > 0xFFFF else 1
    return None


def _settings(annotation: Mapping) -> StepSettings | None:
    """Structured settings of a TTS or MODE annotation, None when not supported."""
    data = dict(annotation.get("data") or {})
    temperature = data.get("temperature")
    if isinstance(temperature, Mapping):
        temperature = str(temperature.get("value", "")).lower() or None
    if annotation.get("type") == "TTS":
        value = {"time": data.get("time"), "speed": data.get("speed")}
        value["temperature"] = temperature
        value["reverse"] = data.get("direction") == "CCW"
    else:
        value = {"mode": annotation.get("name")}
        accessories = {wire: name for name, wire in _ACCESSORIES.items()}
        for key, raw in data.items():
            match key:
                case "temperature":
                    value[key] = temperature
                case "direction":
                    value["reverse"] = raw == "CCW"
                case "power":
                    value[key] = str(raw).lower()
                case "pulseCount":
                    value["pulses"] = raw
                case "accessory":
                    value[key] = accessories.get(raw, raw)
                case _:
                    value[key] = raw
    try:
        return _SETTINGS.validate_python(value)
    except ValidationError:
        return None


def from_raw(instruction: object) -> str | Step:
    """A step from Cookidoo's raw custom-recipe JSON, in the format accepted by CustomRecipe."""
    return read_step(instruction)[0]


def read_step(instruction: object) -> tuple[str | Step, int]:
    """
    Like from_raw, and also count the machine settings of the step that cannot be represented
    (unknown modes or fields, bad positions, overlaps): saving the step again drops them.
    """
    if isinstance(instruction, str):
        return instruction, 0
    if not isinstance(instruction, Mapping):
        return "", 0
    text = str(instruction.get("text", ""))
    found, links, lost = [], [], 0
    for annotation in instruction.get("annotations") or []:
        if not isinstance(annotation, Mapping):
            continue
        is_link = annotation.get("type") == "INGREDIENT"
        if not (span := _span(text, annotation.get("position"))):
            lost += not is_link
            continue
        if is_link:
            description = (annotation.get("data") or {}).get("description")
            if isinstance(description, Mapping):
                description = description.get("text")
            if isinstance(description, str):
                links.append((span, description))
        elif settings := _settings(annotation):
            found.append((span, settings))
        else:
            lost += 1
    found.sort(key=lambda item: item[0])
    rebuilt, settings_list, start, moved = "", [], 0, []
    for (begin, end), settings in found:
        if begin < start:
            lost += 1
            continue
        rebuilt += text[start:begin] + PLACEHOLDER
        settings_list.append(settings)
        start = end
        moved.append((end, len(rebuilt) - end))
    used = [span for span, _ in found]
    kept = []
    for (begin, end), description in sorted(links, key=lambda link: link[0]):
        if not any(begin < e and s < end for s, e in used):
            shift = next((by for after, by in reversed(moved) if begin >= after), 0)
            kept.append(((begin + shift, end + shift), description))
    if not (settings_list or kept):
        return text, lost
    rebuilt += text[start:]
    ingredients = _unambiguous(blank(rebuilt), kept)
    return Step(text=rebuilt, settings=settings_list, ingredients=ingredients), lost


def _unambiguous(text: str, links: list[tuple[tuple[int, int], str]]) -> list[IngredientLink]:
    """
    Links hold words, not positions. One on the second "water" of a step would move to the first
    when saved again, so its words are extended to the left ("Add water") until it stays.
    """
    spans = [span for span, _ in links]
    result = [IngredientLink(text=text[b:e], ingredient=line) for (b, e), line in links]
    for index, (begin, end) in enumerate(spans):
        if spans.count((begin, end)) > 1:  # two ingredients share the words
            continue
        start = begin
        for _ in range(4):
            if place_links(text, result)[index] == (start, end):
                break
            before = re.search(r"[^\s\0]+\s+$", text[:start])
            if not before or any(s < start and before.start() < e for s, e in spans):
                break
            start = before.start()
            result[index].text = text[start:end]
        if place_links(text, result)[index] != (start, end):
            result[index].text = text[begin:end]
    return result


def _whole_minutes(seconds: int | None) -> int:
    """A time from Cookidoo, in seconds or missing, as the minutes CustomRecipe accepts."""
    return min(max(1, round((seconds or 0) / 60)), MAX_MINUTES)


def editable_recipe(recipe: CookidooCustomRecipe, instructions: list) -> tuple[dict, list[int]]:
    """
    A custom recipe in the JSON format of CustomRecipe (what update_custom_recipe and
    upload_custom_recipe accept), and the numbers of the steps whose machine settings
    could not be represented (saving it again would drop them).
    """
    steps, lost_in = [], []
    for step, lost in map(read_step, instructions):
        if lost:
            lost_in.append(len(steps) + 1)
        if step:
            steps.append(step if isinstance(step, str) else step.model_dump())
    total_time = _whole_minutes(recipe.total_time)
    data = {
        "name": recipe.name,
        "ingredients": recipe.ingredients,
        "steps": steps,
        "servings": recipe.serving_size,
        # Cookidoo may store an active time longer than the total; the upload refuses that
        "prep_time": min(_whole_minutes(recipe.active_time), total_time),
        "total_time": total_time,
        "hints": [hint for hint in recipe.hints if hint.strip()] or None,
        "serving_unit": None if recipe.unit_text == DEFAULT_UNIT else recipe.unit_text,
    }
    return data, lost_in
