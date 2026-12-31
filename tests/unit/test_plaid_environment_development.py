"""check_balances must work with plaid-python versions that dropped Environment.Development."""

from __future__ import annotations

import sys
import types

import pytest

from vera.brain.agents.finance import CheckBalancesTool

CURRENT = {"Sandbox": "sandbox-host", "Production": "production-host"}


def _fake_plaid(monkeypatch, environments: dict, accounts: list) -> list:
    """Install a stub plaid package and return the list of hosts it is configured with."""
    hosts: list = []

    def configuration(host, api_key):
        hosts.append(host)
        return types.SimpleNamespace(host=host)

    client = types.SimpleNamespace(accounts_balance_get=lambda request: types.SimpleNamespace(accounts=accounts))
    plaid_api = types.ModuleType("plaid.api.plaid_api")
    plaid_api.PlaidApi = lambda api_client: client
    api = types.ModuleType("plaid.api")
    api.plaid_api = plaid_api
    request = types.ModuleType("plaid.model.accounts_balance_get_request")
    request.AccountsBalanceGetRequest = lambda access_token: access_token
    plaid = types.ModuleType("plaid")
    plaid.Environment = type("Environment", (), environments)
    plaid.Configuration = configuration
    plaid.ApiClient = lambda config: config
    for module in (plaid, api, plaid_api, types.ModuleType("plaid.model"), request):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    return hosts


def _account(name: str, kind: str, balance: float | None) -> types.SimpleNamespace:
    balances = types.SimpleNamespace(current=balance, available=None, iso_currency_code="USD")
    return types.SimpleNamespace(name=name, type=types.SimpleNamespace(value=kind), subtype=None, balances=balances)


@pytest.fixture(autouse=True)
def plaid_env(monkeypatch):
    monkeypatch.setenv("VERA_PLAID_CLIENT_ID", "test-id")
    monkeypatch.setenv("VERA_PLAID_SECRET", "test-secret")
    monkeypatch.setenv("VERA_PLAID_ACCESS_TOKEN", "test-token")
    monkeypatch.delenv("VERA_PLAID_ENV", raising=False)


@pytest.mark.parametrize(
    "configured, host",
    [
        (None, "sandbox-host"),
        ("sandbox", "sandbox-host"),
        ("production", "production-host"),
        ("development", "sandbox-host"),
        ("typo", "sandbox-host"),
    ],
)
async def test_library_without_development(monkeypatch, configured, host):
    if configured:
        monkeypatch.setenv("VERA_PLAID_ENV", configured)
    hosts = _fake_plaid(monkeypatch, CURRENT, [_account("Checking", "depository", 100.0)])
    result = await CheckBalancesTool().execute()
    assert result["status"] == "success"
    assert result["total_balance"] == 100.0
    assert hosts == [host]


async def test_library_with_development_unchanged(monkeypatch):
    monkeypatch.setenv("VERA_PLAID_ENV", "development")
    hosts = _fake_plaid(monkeypatch, {**CURRENT, "Development": "development-host"}, [])
    assert (await CheckBalancesTool().execute())["status"] == "success"
    assert hosts == ["development-host"]


async def test_new_layout_names_a_version_that_works(monkeypatch):
    monkeypatch.setitem(sys.modules, "plaid", types.ModuleType("plaid"))
    monkeypatch.delitem(sys.modules, "plaid.api", raising=False)
    result = await CheckBalancesTool().execute()
    assert result["status"] == "error"
    assert "plaid-python<48" in result["message"]
