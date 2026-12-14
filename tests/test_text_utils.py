from __future__ import annotations

from fnd.text_utils import (
    FALLBACK_STOPWORDS,
    legacy_preprocess,
    normalize_whitespace,
    similarity,
    truncate_sentences,
)


def test_normalize_whitespace_collapses_and_trims():
    assert normalize_whitespace("  hello \n\n world\t") == "hello world"


def test_normalize_whitespace_removes_control_characters():
    assert normalize_whitespace("a\x00b\x1fc") == "a b c"


def test_similarity_is_one_for_same_text():
    assert similarity("Breaking news today", "breaking news today") == 1.0


def test_similarity_is_zero_for_empty_input():
    assert similarity("", "text") == 0.0


def test_truncate_keeps_short_text_unchanged():
    assert truncate_sentences("Short text.", 50) == "Short text."


def test_truncate_cuts_on_sentence_boundary():
    text = "First sentence is here. Second sentence follows. Third one is long."
    result = truncate_sentences(text, 45)
    assert result.endswith(".")
    assert len(result) <= 45
    assert "First sentence is here." in result


def test_truncate_falls_back_to_a_word_boundary():
    text = "word " * 40
    result = truncate_sentences(text, 25)
    assert len(result) <= 25
    assert not result.endswith("wor")


def test_legacy_preprocess_lowercases_and_drops_punctuation():
    assert "!" not in legacy_preprocess("Breaking news!!!")
    assert legacy_preprocess("Breaking news!!!").islower()


def test_legacy_preprocess_removes_stopwords():
    cleaned = legacy_preprocess("the government of the country")
    for word in ("the", "of"):
        assert word not in cleaned.split()


def test_fallback_stopwords_are_useful():
    assert {"the", "and", "of"} <= FALLBACK_STOPWORDS
