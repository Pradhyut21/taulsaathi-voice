from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import re
import unicodedata

from .money import scaled

FIELDS = ("material", "gross", "tare", "rate")
NUMERIC_FIELDS = FIELDS[1:]
MATERIALS = {
    "paper": "paper kagada ಕಾಗದ कागज़ कागज raddi ರದ್ದಿ रद्दी",
    "newspaper": "newspaper pepar ಪತ್ರಿಕೆ अखबार अख़बार",
    "cardboard": "cardboard carton ಕಾರ್ಡ್‌ಬೋರ್ಡ್ गत्ता",
    "plastic": "plastic ಪ್ಲಾಸ್ಟಿಕ್ प्लास्टिक",
    "iron": "iron kabbina ಕಬ್ಬಿಣ loha लोहा",
    "aluminium": "aluminium aluminum ಅಲ್ಯೂಮಿನಿಯಂ एल्युमिनियम",
    "copper": "copper tamra ತಾಮ್ರ तांबा ताँबा",
    "glass": "glass gaaju ಗಾಜು कांच काँच",
    "mixed scrap": "scrap kabaad ಕಬಾಡ್ कबाड़",
}
CUES = {
    "gross": "gross total weight ಒಟ್ಟು ತೂಕ कुल वजन वज़न",
    "tare": "tare container dabba dappa dibba box bag chila ಡಬ್ಬಾ ಡಬ್ಬ डब्बा डिब्बा बर्तन थैला",
    "rate": "rate bhav price ದರ ಬೆಲೆ रेट भाव कीमत मूल्य",
}
KG = set("kg kgs kg's kilo kilos kilogram kilograms ಕಿಲೋ ಕಿಲೊ ಕಿಲೋಗ್ರಾಂ किलो किलोग्राम".split())
GRAM = set("g gram grams ಗ್ರಾಂ ग्राम".split())
RUPEES = set("₹ rs inr rupee rupees rupaya rupaye rupayi rupaiya rupaiye roopayi ರೂಪಾಯಿ ರೂಪಾಯಿಗಳು रुपये रुपए रुपया रूपये".split())
PAISE = set("paise paisa ಪೈಸೆ पैसे पैसा".split())
UNSUPPORTED = set("pound pounds lbs lb ounce ounces oz tonne ton tonnes litre liters litres meter".split())
NUMBER = re.compile(r"\d+(?:\.\d+)?")
TOKENS = re.compile(r"\d+(?:\.\d+)?|₹|[a-z]+(?:'[a-z]+)?|[\u0900-\u0963\u0966-\u097f]+|[\u0c80-\u0ce5\u0cf0-\u0cff]+")
EN = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
EN_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
HI = """शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस
बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस
चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ
साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी
अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पंचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे""".split()
KN = """ಸೊನ್ನೆ ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು ಹತ್ತು ಹನ್ನೊಂದು ಹನ್ನೆರಡು ಹದಿಮೂರು ಹದಿನಾಲ್ಕು ಹದಿನೈದು ಹದಿನಾರು ಹದಿನೇಳು ಹದಿನೆಂಟು ಹತ್ತೊಂಬತ್ತು""".split()
KN_TENS = "ಇಪ್ಪತ್ತು ಮೂವತ್ತು ನಲವತ್ತು ಐವತ್ತು ಅರವತ್ತು ಎಪ್ಪತ್ತು ಎಂಬತ್ತು ತೊಂಬತ್ತು".split()
KN_PREFIX = "ಇಪ್ಪತ್ತ ಮೂವತ್ತ ನಲವತ್ತ ಐವತ್ತ ಅರವತ್ತ ಎಪ್ಪತ್ತ ಎಂಬತ್ತ ತೊಂಬತ್ತ".split()
KN_SUFFIX = "ೊಂದು ೆರಡು ್ಮೂರು ್ನಾಲ್ಕು ೈದು ಾರು ೇಳು ೆಂಟು ೊಂಬತ್ತು".split()
WORDS = {
    **{word: n for language in (EN, HI, KN) for n, word in enumerate(language)},
    **{word: n * 10 for language in (EN_TENS, KN_TENS) for n, word in enumerate(language, 2)},
    **{prefix + suffix: ten * 10 + unit
       for ten, prefix in enumerate(KN_PREFIX, 2) for unit, suffix in enumerate(KN_SUFFIX, 1)},
    "oh": 0, "sunya": 0, "शून्य": 0, "जीरो": 0, "ek": 1, "do": 2, "teen": 3, "char": 4,
    "paanch": 5, "panch": 5, "पांच": 5, "छः": 6, "chhe": 6, "saat": 7, "aath": 8, "nau": 9,
    "das": 10, "barah": 12, "chaudah": 14, "pandrah": 15, "पन्द्रह": 15, "solah": 16,
    "bees": 20, "pachis": 25, "pachees": 25, "tees": 30, "tis": 30, "chalis": 40,
    "chaalis": 40, "pachas": 50, "pachaas": 50, "saath": 60, "सिफर": 0,
    "ಒಂದ್": 1, "ಎರಡ್": 2, "ಶೂನ್ಯ": 0, "ನಲವತ್ತ್": 40, "ಐವತ್ತ್": 50, "ತೊಂಬತ್ತ್": 90,
    "sonne": 0, "ondu": 1, "eradu": 2, "mooru": 3, "naalku": 4, "aidu": 5, "aaru": 6,
    "elu": 7, "entu": 8, "ombattu": 9, "hattu": 10, "hadinaidu": 15, "hadinaaru": 16,
    "ippattu": 20, "ippattaidu": 25, "ippathaidu": 25, "moovattu": 30, "nalavattu": 40,
    "aivattu": 50, "aravattu": 60, "ನೂರು": 100, "सौ": 100, "hundred": 100,
}
HUNDREDS = {
    **{word: n * 100 for n, word in enumerate(
        "ನೂರು ಇನ್ನೂರು ಮುನ್ನೂರು ನಾನೂರು ಐನೂರು ಆರುನೂರು ಏಳುನೂರು ಎಂಟುನೂರು ಒಂಬೈನೂರು".split(), 1)},
    "hundred": 100, "सौ": 100,
}
FRACTIONS = {"half": "0.5", "आधा": "0.5", "ಅರ್ಧ": "0.5", "डेढ़": "1.5", "dedh": "1.5",
             "ढाई": "2.5", "dhai": "2.5", "dhaai": "2.5", "ಎರಡೂವರೆ": "2.5"}
POINTS = {"point", "decimal", "dot", "दशमलव", "पॉइंट", "ಬಿಂದು", "ಪಾಯಿಂಟ್"}
NEGATIVE = {"minus", "negative", "माइनस", "ಋಣ", "ಮೈನಸ್"}
CONFIRM = {"confirm", "yes", "yes confirm", "haan confirm", "haan pakka", "han pakka", "हाँ पक्का", "हां पक्का", "हा पक्का", "हाँ पुष्टि करें",
           "पक्का", "सही है पक्का", "ಹೌದು ಖಚಿತಪಡಿಸಿ", "ಖಚಿತಪಡಿಸಿ", "ಹೌದು"}
CANCEL = {"cancel", "cancel transaction", "रद्द करें", "रद्द", "ರದ್ದು ಮಾಡಿ", "ರದ್ದು"}
REPLAY = {"repeat", "listen again", "फिर बोलें", "ಮತ್ತೆ ಹೇಳಿ"}
REJECT = {"no", "wrong", "nahi", "नहीं", "ಇಲ್ಲ", "illa", "ತಪ್ಪು"}
NO_TARE = {"no container", "no tare", "no dabba", "no box", "without container", "dabba nahi", "dabba nahin",
           "dibba nahi", "dabba illa", "डब्बा नहीं", "डिब्बा नहीं", "ಡಬ್ಬಾ ಇಲ್ಲ", "ಡಬ್ಬ ಇಲ್ಲ"}
CORRECT = {"change", "correct", "correction", "instead", "बदलो", "सुधार", "ಬದಲಿಸಿ"}
ALTERNATIVES = {"or", "versus", "vs", "या", "ಅಥವಾ"}
EXTRA_WORDS = {"and", "not", "please", "later", "per", "for", "only", "instead", "और", "नहीं", "ಮತ್ತು", "ಅಲ್ಲ"}
CUE_LOOKUP = {alias: name for name, aliases in CUES.items() for alias in aliases.split()}
MATERIAL_LOOKUP = {alias: name for name, aliases in MATERIALS.items() for alias in aliases.split()}
WEIGHT_UNITS = KG | GRAM
RATE_UNITS = RUPEES | PAISE


@dataclass
class Parsed:
    values: dict[str, int | str] = field(default_factory=dict)
    units: dict[str, str] = field(default_factory=dict)
    observed: dict[str, list[int | str]] = field(default_factory=dict)
    spans: dict[str, list[str]] = field(default_factory=dict)
    issues: dict[str, str] = field(default_factory=dict)
    intent: str = "provide"


def tokens(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFC", text.casefold()).replace("\u200c", "")
    normalized = "".join(str(unicodedata.decimal(char)) if char.isdecimal() else char for char in normalized)
    normalized = re.sub(r"(?<!\w)-(?=\d)", " minus ", normalized)
    return TOKENS.findall(normalized)


def digit(word: str) -> int | None:
    n = int(word) if len(word) == 1 and word.isdigit() else WORDS.get(word)
    return n if n is not None and n < 10 else None


def number_at(words: list[str], start: int, digits_mode: bool) -> tuple[Decimal | None, int]:
    if start >= len(words):
        return None, start
    i = start
    negative = words[i] in NEGATIVE
    if negative:
        i += 1
    if i >= len(words):
        return None, start
    word = words[i]
    if digits_mode and digit(word) is not None:
        result = ""
        while i < len(words) and (value := digit(words[i])) is not None:
            result += str(value)
            i += 1
        value = Decimal(result)
    elif word in POINTS:
        value = Decimal(0)
    elif NUMBER.fullmatch(word):
        value = Decimal(word)
        i += 1
    elif word in FRACTIONS:
        value = Decimal(FRACTIONS[word])
        i += 1
    elif word in WORDS or word in HUNDREDS:
        n = WORDS.get(word, HUNDREDS.get(word, 0))
        i += 1
        if i < len(words) and words[i] in {"hundred", "सौ", "ನೂರು"} and 0 < n < 10:
            n *= 100
            i += 1
        if n >= 100:
            if i < len(words) and words[i] in {"and", "और", "ಮತ್ತು"}:
                i += 1
            if i < len(words) and (tail := WORDS.get(words[i], 100)) < 100:
                n += tail
                i += 1
        if n % 100 in range(20, 100, 10) and i < len(words):
            tail = digit(words[i])
            if tail is not None and tail > 0:
                n += tail
                i += 1
        value = Decimal(n)
        if words[i:i + 3] == ["and", "a", "half"]:
            value += Decimal("0.5")
            i += 3
    else:
        return None, start
    if i < len(words) and words[i] in POINTS:
        i += 1
        decimals = ""
        while i < len(words) and (d := digit(words[i])) is not None:
            decimals += str(d)
            i += 1
        if not decimals:
            return None, start
        if value != value.to_integral_value():
            return None, start
        value += Decimal("0." + decimals)
    return (-value if negative else value), i


def parse(text: str, active: str | None = None, *, digits_mode: bool = False) -> Parsed:
    words = tokens(text)
    phrase = " ".join(words)
    result = Parsed()
    for intent, phrases in (("cancel", CANCEL), ("repeat", REPLAY), ("confirm", CONFIRM)):
        if phrase in phrases:
            result.intent = intent
            return result
    if not words:
        return result

    zero_tare = {i for i in range(len(words) - 1) if " ".join(words[i:i + 2]) in NO_TARE}
    rejecting = any(word in REJECT or word in CORRECT for i, word in enumerate(words)
                    if i not in zero_tare and i - 1 not in zero_tare)
    default = active if active in NUMERIC_FIELDS else None
    material_candidate = "mixed scrap" if "mixed scrap" in phrase else None
    if "ಡಬ್ಬದ ಕಾಗದ" in phrase:
        material_candidate = "cardboard"
    candidates: dict[str, list[tuple[int, str, str]]] = {}
    material_candidates = [material_candidate] if material_candidate else [
        MATERIAL_LOOKUP[word] for word in words if word in MATERIAL_LOOKUP
    ]
    material_candidates = list(dict.fromkeys(material_candidates))
    if len(material_candidates) == 1:
        result.values["material"] = material_candidates[0]
    elif material_candidates:
        result.observed["material"] = material_candidates
        result.issues["material"] = "conflict"

    cue: str | None = None
    last_field: str | None = None
    used_cues: set[str] = set()
    i = 0
    while i < len(words):
        word = words[i]
        if i in zero_tare:
            candidates.setdefault("tare", []).append((0, "kg", " ".join(words[i:i + 2])))
            cue = None
            last_field = "tare"
            i += 2
            continue
        if word in ALTERNATIVES and last_field:
            cue = last_field
            i += 1
            continue
        cue_field = CUE_LOOKUP.get(word)
        if cue_field:
            # "container weight" and "gross weight" both preserve the specific cue.
            if not (word in {"weight", "ತೂಕ", "वजन", "वज़न"} and cue):
                cue = cue_field
            used_cues.add(cue)
            i += 1
            continue
        if word == "not" and i:
            # "rate 18 not 20" identifies 20 as the rejected value.
            break
        if word in {"ಅಲ್ಲ", "नहीं"} and any(candidates.values()) and not rejecting:
            last = next(reversed(candidates))
            candidates[last].pop()
            default = last
            i += 1
            continue
        number, end = number_at(words, i, digits_mode)
        if number is None:
            i += 1
            continue
        before = words[i - 1] if i else ""
        after = words[end] if end < len(words) else ""
        if before in RATE_UNITS and after in KG:
            unit = before
        else:
            unit = after if after in WEIGHT_UNITS | RATE_UNITS | UNSUPPORTED else before
        field_name = cue or ("rate" if unit in RATE_UNITS else default or "gross")
        known_suffix = WEIGHT_UNITS | RATE_UNITS | EXTRA_WORDS | ALTERNATIVES | REJECT
        if (after and after not in known_suffix and after not in CUE_LOOKUP and after not in MATERIAL_LOOKUP
                and number_at(words, end, False)[0] is None):
            result.issues[field_name] = "units"
        elif field_name == "rate" and unit in WEIGHT_UNITS or field_name != "rate" and unit in RATE_UNITS:
            result.issues[field_name] = "units"
        elif unit in UNSUPPORTED:
            result.issues[field_name] = "units"
        else:
            scale = 1 if unit in GRAM | PAISE else (100 if field_name == "rate" else 1000)
            canonical_unit = "paise" if unit in PAISE else "rupees" if field_name == "rate" else "g" if unit in GRAM else "kg"
            if after in KG | RUPEES and not digits_mode and number >= 0 and number == number.to_integral_value():
                tail_start = end + 1
                if words[tail_start:tail_start + 1] and words[tail_start] in {"and", "और", "ಮತ್ತು"}:
                    tail_start += 1
                tail, tail_end = number_at(words, tail_start, False)
                lower_units = PAISE if field_name == "rate" else GRAM
                if tail is not None and 0 <= tail < scale and tail_end < len(words) and words[tail_end] in lower_units:
                    number += tail / scale
                    end, after = tail_end, words[tail_end]
            try:
                amount = scaled(number, scale, 1_000_000 if field_name == "rate" else 10_000_000)
                candidates.setdefault(field_name, []).append((amount, canonical_unit, " ".join(words[i:end])))
            except (ValueError, InvalidOperation):
                result.issues[field_name] = "range"
        cue = None
        last_field = field_name
        i = end + (1 if after in WEIGHT_UNITS | RATE_UNITS | UNSUPPORTED else 0)

    for field_name, values in candidates.items():
        amounts = list(dict.fromkeys(amount for amount, _, _ in values))
        if len(amounts) > 1:
            result.observed[field_name] = amounts
            result.issues[field_name] = "conflict"
        elif amounts:
            amount, unit, _ = values[-1]
            result.values[field_name] = amount
            result.units[field_name] = unit
            result.spans[field_name] = [span for _, _, span in values]
    for field_name in used_cues:
        if field_name not in result.values:
            result.issues.setdefault(field_name, "unclear")
    if rejecting:
        result.intent = "correct" if result.values or result.issues else "reject"
    return result

