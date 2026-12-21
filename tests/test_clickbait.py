import pytest

from fnd.clickbait import detect_clickbait


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_empty_and_whitespace_text_scores_zero(text):
    result = detect_clickbait(text)

    assert result == {
        "score": 0.0,
        "is_clickbait": False,
        "flags": [],
        "caps_ratio": 0.0,
    }


@pytest.mark.parametrize("text", ["Hi.", "Wow!", "Okay", "Yes?"])
def test_very_short_text_is_not_clickbait(text):
    result = detect_clickbait(text)

    assert result["score"] == 0.0
    assert result["is_clickbait"] is False
    assert result["flags"] == []


def test_emoji_only_text_scores_zero():
    result = detect_clickbait("🔥🔥🔥")

    assert result["score"] == 0.0
    assert result["is_clickbait"] is False
    assert result["caps_ratio"] == 0.0


def test_emoji_with_a_shouting_clickbait_headline_is_flagged():
    result = detect_clickbait("🔥 YOU WON'T BELIEVE THIS SHOCKING SECRET!!!")

    assert result["is_clickbait"] is True
    assert result["score"] >= 0.5
    assert result["caps_ratio"] == 1.0
    assert "mostly capital letters" in result["flags"]
    assert "excessive punctuation" in result["flags"]


def test_all_caps_plain_headline_is_noticed_but_not_clickbait():
    result = detect_clickbait(
        "THE CITY COUNCIL MET ON TUESDAY TO DISCUSS THE NEW BUDGET"
    )

    assert result["caps_ratio"] == 1.0
    assert result["flags"] == ["mostly capital letters"]
    assert result["score"] == 0.25
    assert result["is_clickbait"] is False


def test_long_plain_prose_scores_zero():
    text = (
        "The library will stay open later on weekday evenings from next "
        "month. Staff said the change follows a survey of local residents, "
        "and the reading room will keep its usual opening hours at weekends."
    )

    result = detect_clickbait(text)

    assert result["score"] == 0.0
    assert result["is_clickbait"] is False
    assert result["flags"] == []


def test_a_number_on_its_own_is_only_a_small_signal():
    result = detect_clickbait("Council approves 12 new buses for the city centre")

    assert result["flags"] == ["contains a number"]
    assert result["score"] == 0.05
    assert result["is_clickbait"] is False


def test_repeated_question_marks_are_flagged():
    result = detect_clickbait("Is this really the final decision???")

    assert "excessive punctuation" in result["flags"]
    assert result["score"] == 0.15
    assert result["is_clickbait"] is False
