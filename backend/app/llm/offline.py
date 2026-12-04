import re
from decimal import Decimal, InvalidOperation
from app.llm.schemas import ExtractedOrderItem, OrderExtraction

_DIGIT_TRANSLATION = str.maketrans({**{chr(0x0966+i): str(i) for i in range(10)}, **{chr(0x0CE6+i): str(i) for i in range(10)}})
_NUMBER_WORDS = {"zero":"0", "one":"1", "two":"2", "three":"3", "four":"4", "five":"5", "six":"6", "seven":"7", "eight":"8", "nine":"9", "ten":"10", "एक":"1", "दो":"2", "तीन":"3", "चार":"4", "पांच":"5", "पाँच":"5", "छह":"6", "सात":"7", "आठ":"8", "नौ":"9", "दस":"10"}
_NUMBER_WORDS.update({"ಒಂದು":"1", "ಎರಡು":"2", "ಮೂರು":"3", "ನಾಲ್ಕು":"4", "ಐದು":"5", "ಆರು":"6", "ಏಳು":"7", "ಎಂಟು":"8", "ಒಂಬತ್ತು":"9", "ಹತ್ತು":"10"})
_UNIT_ALIASES = {"kg":"kg", "kgs":"kg", "kilo":"kg", "kilos":"kg", "kilogram":"kg", "kilograms":"kg", "l":"L", "lt":"L", "ltr":"L", "liter":"L", "litre":"L", "liters":"L", "litres":"L", "pack":"pack", "packet":"pack", "packets":"pack", "किलो":"kg", "किलोग्राम":"kg", "लीटर":"L", "लिटर":"L", "ಕೆಜಿ":"kg", "ಕಿಲೋ":"kg", "ಕಿಲೋಗ್ರಾಂ":"kg", "ಲೀಟರ್":"L", "ಲಿಟರ್":"L", "ಪ್ಯಾಕ್":"pack"}
_UNIT_PATTERN = "|".join(re.escape(unit) for unit in sorted(_UNIT_ALIASES, key=len, reverse=True))
_NUMBER_PATTERN = "|".join(re.escape(word) for word in sorted(_NUMBER_WORDS, key=len, reverse=True))
_QUANTITY = rf"(?P<quantity>\d+(?:\.\d{{1,3}})?|{_NUMBER_PATTERN})"
_SEGMENT_SPLIT = re.compile(r"[,;\n]+|\b(?:and|mattu|matte|aur)\b|\s+(?:और|ಮತ್ತು)\s+", re.IGNORECASE)
_COMMAND_SUFFIX = re.compile(r"\s+(?:please|chahiye|chahie|do|dijiye|beku|kodi|" + "".join(map(chr, [0x0C95,0x0CCA,0x0CA1,0x0CBF])) + "|" + "".join(map(chr, [0x091A,0x093E,0x0939,0x093F,0x090F])) + r")(?:\s|$|[.!?,]).*$", re.IGNORECASE)

def detect_language(text: str) -> str:
    if re.search(r"[\u0c80-\u0cff]", text): return "kn"
    if re.search(r"[\u0900-\u097f]", text): return "hi"
    normalized = f" {text.lower()} "
    if re.search(r"\b(mattu|matte|kodi|beku|enne)\b", normalized): return "kn"
    if re.search(r"\b(aur|chahiye|chahie|doodh|tel|chawal)\b", normalized): return "hi"
    return "en"

def _normalize_quantity(value: str) -> Decimal:
    normalized = value.translate(_DIGIT_TRANSLATION).lower()
    normalized = _NUMBER_WORDS.get(normalized, normalized)
    try: quantity = Decimal(normalized)
    except InvalidOperation as exc: raise ValueError("Unrecognized quantity") from exc
    if quantity <= 0 or quantity != quantity.quantize(Decimal("0.001")): raise ValueError("Quantity must be positive with at most three decimal places")
    return quantity

def parse_order_text(text: str) -> OrderExtraction:
    language = detect_language(text)
    normalized = text.translate(_DIGIT_TRANSLATION).strip()
    items = []
    failures = 0
    for segment in _SEGMENT_SPLIT.split(normalized):
        segment = _COMMAND_SUFFIX.sub("", segment).strip().rstrip(".!?")
        if not segment: continue
        quantity_match = re.match(_QUANTITY, segment, re.IGNORECASE)
        if not quantity_match:
            failures += 1
            continue
        raw_quantity = quantity_match.group("quantity")
        rest = segment[quantity_match.end():].strip()
        unit_match = re.match(rf"^(?P<unit>{_UNIT_PATTERN})(?=\s|$|[.,;])", rest, re.IGNORECASE)
        unit = _UNIT_ALIASES.get(unit_match.group("unit").lower()) if unit_match else None
        product_text = rest[unit_match.end():].strip(" .,!?:;") if unit_match else rest.strip(" .,!?:;")
        if not product_text:
            failures += 1
            continue
        try: items.append(ExtractedOrderItem(product_text=product_text, quantity=_normalize_quantity(raw_quantity), unit=unit))
        except ValueError: failures += 1
    needs_clarification = not items or failures > 0
    question = None
    if needs_clarification:
        question = {"kn":"ದಯವಿಟ್ಟು ಉತ್ಪನ್ನ ಮತ್ತು ಪ್ರಮಾಣವನ್ನು ಸ್ಪಷ್ಟಪಡಿಸಿ.", "hi":"कृपया उत्पाद और मात्रा स्पष्ट करें।", "en":"Please specify each product and its quantity."}[language]
    return OrderExtraction(language=language, items=items, needs_clarification=needs_clarification, clarification_question=question)
