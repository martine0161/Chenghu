"""The texts that explain the rules and the endings."""

from modules.rendering.infrastructure.hud_panels import RULES, ending_copy


def _all_rules() -> str:
    return " ".join(line for _, lines, _ in RULES for line in lines)


def test_rules_say_what_convinces_another_person() -> None:
    rules = _all_rules()
    assert "3 minutos sin avanzar" in rules
    assert "convences a otra persona" in rules


def test_escaping_a_real_tiger_does_not_claim_it_was_stopped() -> None:
    title, lesson, _ = ending_copy("victory_bitter", voices=3)

    assert "ESCAPASTE" in title
    assert "FRENASTE" not in title
    assert "Evitaste" not in lesson


def test_calming_everyone_after_a_mistake_keeps_its_ending() -> None:
    title, _, _ = ending_copy("victory_bitter", voices=2)

    assert title == "VICTORIA AMARGA — FRENASTE AL TIGRE, PERO QUEDÓ DUDA"
