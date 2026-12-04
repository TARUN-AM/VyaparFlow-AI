from decimal import Decimal
from app.llm.offline import parse_order_text

def test_offline_parser_handles_mixed_kannada_romanized_order():
    result = parse_order_text("10 kg rice mattu 5 litre oil kodi.")
    assert result.language == "kn"
    assert [(item.product_text, item.quantity, item.unit) for item in result.items] == [
        ("rice", Decimal("10"), "kg"),
        ("oil", Decimal("5"), "L"),
    ]
    assert not result.needs_clarification

def test_offline_parser_handles_devanagari_digits_and_hindi_units():
    result = parse_order_text("३ किलो चावल और २ लीटर तेल चाहिए")
    assert result.language == "hi"
    assert [(item.product_text, item.quantity, item.unit) for item in result.items] == [
        ("चावल", Decimal("3"), "kg"),
        ("तेल", Decimal("2"), "L"),
    ]
    assert not result.needs_clarification

def test_offline_parser_handles_kannada_script_and_number_words():
    result = parse_order_text("ಐದು ಕೆಜಿ ಅಕ್ಕಿ ಮತ್ತು ಎರಡು ಲೀಟರ್ ಎಣ್ಣೆ ಕೊಡಿ")
    assert result.language == "kn"
    assert [(item.product_text, item.quantity, item.unit) for item in result.items] == [
        ("ಅಕ್ಕಿ", Decimal("5"), "kg"),
        ("ಎಣ್ಣೆ", Decimal("2"), "L"),
    ]

def test_offline_parser_asks_for_clarification_when_no_quantities_are_found():
    result = parse_order_text("rice and oil please")
    assert result.items == []
    assert result.needs_clarification
    assert result.clarification_question
