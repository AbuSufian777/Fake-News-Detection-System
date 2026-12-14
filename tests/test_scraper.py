from __future__ import annotations

import pytest

from fnd.scraper import UnsafeURLError, validate_url


def fixed_resolver(address: str):
    return lambda _host: [address]


def test_adds_https_when_scheme_is_missing():
    url = validate_url("example.com/story", resolver=fixed_resolver("93.184.216.34"))
    assert url == "https://example.com/story"


def test_accepts_public_address():
    assert validate_url("https://example.com/a", resolver=fixed_resolver("93.184.216.34"))


def test_rejects_blank_url():
    with pytest.raises(UnsafeURLError):
        validate_url("   ", resolver=fixed_resolver("93.184.216.34"))


def test_rejects_non_http_scheme():
    with pytest.raises(UnsafeURLError):
        validate_url("file:///etc/passwd", resolver=fixed_resolver("93.184.216.34"))


def test_rejects_credentials_in_url():
    with pytest.raises(UnsafeURLError):
        validate_url("https://user:pass@example.com", resolver=fixed_resolver("93.184.216.34"))


@pytest.mark.parametrize(
    "address",
    ["127.0.0.1", "10.0.0.5", "192.168.1.10", "172.16.0.1", "169.254.169.254", "::1"],
)
def test_rejects_private_and_internal_addresses(address):
    with pytest.raises(UnsafeURLError):
        validate_url("http://news.example/article", resolver=fixed_resolver(address))


def test_rejects_localhost_hostname():
    with pytest.raises(UnsafeURLError):
        validate_url("http://localhost:5000/admin", resolver=fixed_resolver("93.184.216.34"))


def test_rejects_unresolvable_host():
    def broken(_host):
        raise OSError("name or service not known")

    with pytest.raises(UnsafeURLError):
        validate_url("https://this-does-not-exist.invalid", resolver=broken)


def test_allow_private_flag_skips_the_ip_check():
    url = validate_url(
        "http://127.0.0.1:8000/story", allow_private=True, resolver=fixed_resolver("127.0.0.1")
    )
    assert url == "http://127.0.0.1:8000/story"
