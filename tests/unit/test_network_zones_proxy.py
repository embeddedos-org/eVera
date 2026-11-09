"""Regression tests: forwarding headers must not let a client pick its own zone.

get_client_ip() used to return the first X-Forwarded-For entry (or X-Real-IP)
from any caller, so a public client could send "X-Forwarded-For: 127.0.0.1"
and be classified LOCAL, which skips auth, rate limiting and blocked paths.
Forwarding headers are now honoured only when the direct peer is listed in
VERA_SERVER_TRUSTED_PROXIES.
"""

from __future__ import annotations

import ipaddress

from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from pydantic import ValidationError
from starlette.requests import Request

from config import ServerSettings

import vera.network_zones as nz
from vera.network_zones import NetworkZone, check_zone_access, classify_request, get_client_ip

PUBLIC_PEER = "203.0.113.5"
PROXY_PEER = "172.18.0.2"


def make_request(
    peer: str, headers: dict[str, str] | list[tuple[str, str]] | None = None, path: str = "/status"
) -> Request:
    items = headers.items() if isinstance(headers, dict) else (headers or [])
    raw = [(k.lower().encode(), v.encode()) for k, v in items]
    scope = {
        "type": "http",
        "method": "GET",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": raw,
        "client": (peer, 40000),
        "server": ("testserver", 8000),
        "scheme": "http",
    }
    return Request(scope)


@pytest.fixture
def trusted_proxies(monkeypatch):
    """Set server.trusted_proxies for the duration of one test."""

    def _set(values: list[str]) -> None:
        stub = SimpleNamespace(server=SimpleNamespace(trusted_proxies=values))
        monkeypatch.setattr(nz, "settings", stub, raising=False)

    _set([])
    return _set


class TestNoTrustedProxy:
    def test_forwarded_for_loopback_does_not_make_public_client_local(self, trusted_proxies):
        req = make_request(PUBLIC_PEER, {"X-Forwarded-For": "127.0.0.1"})

        assert get_client_ip(req) == PUBLIC_PEER
        assert classify_request(req) == NetworkZone.WWW

    def test_real_ip_header_is_ignored(self, trusted_proxies):
        req = make_request(PUBLIC_PEER, {"X-Real-IP": "192.168.1.10"})

        assert get_client_ip(req) == PUBLIC_PEER
        assert classify_request(req) == NetworkZone.WWW

    def test_plain_request_uses_peer_address(self, trusted_proxies):
        assert get_client_ip(make_request("192.168.1.20")) == "192.168.1.20"

    async def test_spoofed_header_cannot_skip_auth(self, trusted_proxies):
        req = make_request(PUBLIC_PEER, {"X-Forwarded-For": "127.0.0.1"}, path="/chat")

        denied = await check_zone_access(req, api_key="secret-key")

        assert denied is not None
        assert denied.status_code == 401


class TestTrustedProxy:
    def test_forwarded_for_used_when_peer_is_trusted(self, trusted_proxies):
        trusted_proxies([PROXY_PEER])
        req = make_request(PROXY_PEER, {"X-Forwarded-For": PUBLIC_PEER})

        assert get_client_ip(req) == PUBLIC_PEER
        assert classify_request(req) == NetworkZone.WWW

    def test_cidr_entry_is_supported(self, trusted_proxies):
        trusted_proxies(["172.16.0.0/12"])
        req = make_request(PROXY_PEER, {"X-Forwarded-For": "192.168.1.30"})

        assert get_client_ip(req) == "192.168.1.30"

    def test_client_supplied_prefix_is_not_trusted(self, trusted_proxies):
        # nginx appends the real peer: "<whatever the client sent>, <real client>".
        trusted_proxies([PROXY_PEER])
        req = make_request(PROXY_PEER, {"X-Forwarded-For": f"127.0.0.1, {PUBLIC_PEER}"})

        assert get_client_ip(req) == PUBLIC_PEER
        assert classify_request(req) == NetworkZone.WWW

    def test_chain_of_trusted_proxies_is_skipped(self, trusted_proxies):
        trusted_proxies([PROXY_PEER, "10.0.0.0/8"])
        req = make_request(PROXY_PEER, {"X-Forwarded-For": f"{PUBLIC_PEER}, 10.1.2.3"})

        assert get_client_ip(req) == PUBLIC_PEER

    def test_real_ip_used_when_peer_is_trusted(self, trusted_proxies):
        trusted_proxies([PROXY_PEER])
        req = make_request(PROXY_PEER, {"X-Real-IP": PUBLIC_PEER})

        assert get_client_ip(req) == PUBLIC_PEER

    def test_untrusted_peer_still_ignored_when_proxies_configured(self, trusted_proxies):
        trusted_proxies([PROXY_PEER])
        req = make_request(PUBLIC_PEER, {"X-Forwarded-For": "127.0.0.1"})

        assert get_client_ip(req) == PUBLIC_PEER


class TestHeaderEdgeCases:
    def test_multiple_forwarded_for_lines_are_one_list(self, trusted_proxies):
        # A proxy that adds its own header line instead of appending to the client's.
        trusted_proxies([PROXY_PEER])
        req = make_request(PROXY_PEER, [("X-Forwarded-For", "127.0.0.1"), ("X-Forwarded-For", PUBLIC_PEER)])

        assert get_client_ip(req) == PUBLIC_PEER
        assert classify_request(req) == NetworkZone.WWW

    def test_ipv4_mapped_peer_matches_ipv4_entry(self, trusted_proxies):
        trusted_proxies([PROXY_PEER])
        req = make_request(f"::ffff:{PROXY_PEER}", {"X-Forwarded-For": PUBLIC_PEER})

        assert get_client_ip(req) == PUBLIC_PEER

    def test_ipv4_mapped_hop_of_trusted_proxy_is_skipped(self, trusted_proxies):
        trusted_proxies([PROXY_PEER, "10.0.0.0/8"])
        req = make_request(PROXY_PEER, {"X-Forwarded-For": f"{PUBLIC_PEER}, ::ffff:10.1.2.3"})

        assert get_client_ip(req) == PUBLIC_PEER

    def test_real_ip_not_used_when_forwarded_for_is_present_but_blank(self, trusted_proxies):
        trusted_proxies([PROXY_PEER])
        req = make_request(PROXY_PEER, {"X-Forwarded-For": " , ", "X-Real-IP": "127.0.0.1"})

        assert get_client_ip(req) == PROXY_PEER
        assert classify_request(req) != NetworkZone.LOCAL

    def test_invalid_real_ip_is_ignored(self, trusted_proxies):
        trusted_proxies([PROXY_PEER])
        req = make_request(PROXY_PEER, {"X-Real-IP": "localhost"})

        assert get_client_ip(req) == PROXY_PEER


class TestTrustedProxiesSetting:
    def test_comma_separated_value(self, monkeypatch):
        monkeypatch.setenv("VERA_SERVER_TRUSTED_PROXIES", "172.30.80.10, 10.0.0.0/8")

        assert ServerSettings().trusted_proxies == "172.30.80.10/32,10.0.0.0/8"

    def test_json_list_value(self, monkeypatch):
        monkeypatch.setenv("VERA_SERVER_TRUSTED_PROXIES", '["172.30.80.10"]')

        assert ServerSettings().trusted_proxies == "172.30.80.10/32"

    def test_empty_value(self, monkeypatch):
        monkeypatch.setenv("VERA_SERVER_TRUSTED_PROXIES", "")

        assert ServerSettings().trusted_proxies == ""

    def test_host_name_is_rejected_with_a_clear_error(self, monkeypatch):
        monkeypatch.setenv("VERA_SERVER_TRUSTED_PROXIES", "nginx")

        with pytest.raises(ValidationError, match="host names are not supported"):
            ServerSettings()

    def test_setting_from_env_is_used_by_get_client_ip(self, monkeypatch):
        monkeypatch.setenv("VERA_SERVER_TRUSTED_PROXIES", PROXY_PEER)
        monkeypatch.setattr(nz, "settings", SimpleNamespace(server=ServerSettings()), raising=False)
        req = make_request(PROXY_PEER, {"X-Forwarded-For": PUBLIC_PEER})

        assert get_client_ip(req) == PUBLIC_PEER


class TestComposeDefault:
    def test_compose_trusts_only_the_fixed_nginx_address(self):
        compose = yaml.safe_load((Path(__file__).parents[2] / "docker-compose.yml").read_text())
        nginx_ip = compose["services"]["nginx"]["networks"]["evera-internal"]["ipv4_address"]
        ipam = compose["networks"]["evera-internal"]["ipam"]["config"][0]
        env = dict(e.split("=", 1) for e in compose["services"]["vera"]["environment"])
        default = env["VERA_SERVER_TRUSTED_PROXIES"].split(":-", 1)[1].rstrip("}")

        assert default == nginx_ip
        assert ipaddress.ip_address(nginx_ip) in ipaddress.ip_network(ipam["subnet"])
        assert ipaddress.ip_address(nginx_ip) not in ipaddress.ip_network(ipam["ip_range"])
