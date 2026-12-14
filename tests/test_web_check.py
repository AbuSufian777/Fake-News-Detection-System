from __future__ import annotations

from fnd.config import Settings
from fnd.web_check import Evidence, TTLCache, WebChecker

ARTICLE = (
    "Scientists at the national health institute announced on Tuesday that the new "
    "vaccine trial reached its final stage with strong results."
)


def make_checker(results, settings: Settings | None = None) -> WebChecker:
    config = settings or Settings(cache_ttl_seconds=0)

    def search(_query: str, _limit: int):
        return results

    return WebChecker(config, search=search)


def test_fact_checker_result_flags_fake():
    checker = make_checker(
        [
            {
                "href": "https://www.snopes.com/fact-check/vaccine-trial",
                "title": ARTICLE,
                "body": "This claim was debunked and is false.",
            }
        ]
    )
    result = checker.check(ARTICLE)
    assert result is not None
    assert result.label == "Fake"
    assert result.evidence[0].stance == "contradicts"
    assert result.confidence >= 70


def test_trusted_outlet_result_flags_real():
    checker = make_checker(
        [
            {
                "href": "https://www.reuters.com/world/vaccine-trial",
                "title": ARTICLE,
                "body": "Reporting from the trial.",
            }
        ]
    )
    result = checker.check(ARTICLE)
    assert result is not None
    assert result.label == "Real"
    assert result.evidence[0].source == "reuters.com"


def test_unrelated_results_return_no_verdict():
    checker = make_checker(
        [
            {
                "href": "https://www.reuters.com/sport/football",
                "title": "A football match ended in a draw last night",
                "body": "Sport news.",
            }
        ]
    )
    assert checker.check(ARTICLE) is None


def test_similarity_gate_blocks_trusted_domains_with_unrelated_titles():
    checker = make_checker(
        [
            {
                "href": "https://www.bbc.com/news/other",
                "title": "Something completely different about cooking",
                "body": "",
            }
        ]
    )
    assert checker.check(ARTICLE) is None


def test_short_text_is_not_checked():
    checker = make_checker([{"href": "https://www.bbc.com/x", "title": "x", "body": "x"}])
    assert checker.check("too short") is None


def test_search_failure_returns_no_verdict():
    def boom(_query, _limit):
        raise RuntimeError("network down")

    checker = WebChecker(Settings(), search=boom)
    assert checker.check(ARTICLE) is None


def test_results_are_cached():
    calls: list[str] = []

    def search(query, _limit):
        calls.append(query)
        return [
            {
                "href": "https://www.reuters.com/world/vaccine-trial",
                "title": ARTICLE,
                "body": "",
            }
        ]

    checker = WebChecker(Settings(cache_ttl_seconds=60), search=search)
    for _ in range(3):
        checker.check(ARTICLE)
    assert len(calls) == 1


def test_ttl_cache_expires_entries():
    cache = TTLCache(ttl_seconds=0)
    cache.set("key", "value")
    assert cache.get("key") is None


def test_evidence_serialises_to_dict():
    item = Evidence("reuters.com", "https://reuters.com/a", "supports", "Title")
    assert item.to_dict()["stance"] == "supports"


def test_offline_mode_disables_web_check():
    settings = Settings(offline=True)
    assert settings.web_enabled is False
