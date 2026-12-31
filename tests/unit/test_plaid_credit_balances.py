"""Money owed on Plaid credit and loan accounts must not count as money owned."""

from __future__ import annotations

import sys
import types

import pytest

from vera.brain.agents.finance import CheckBalancesTool

ENVIRONMENTS = {"Sandbox": "sandbox-host", "Development": "development-host", "Production": "production-host"}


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


async def _total(monkeypatch, *accounts) -> float:
    _fake_plaid(monkeypatch, ENVIRONMENTS, list(accounts))
    result = await CheckBalancesTool().execute()
    assert result["status"] == "success"
    return result["total_balance"]


async def test_credit_and_loan_are_subtracted(monkeypatch):
    total = await _total(
        monkeypatch,
        _account("Checking", "depository", 1000.0),
        _account("Card", "credit", 400.25),
        _account("Car", "loan", 5000.0),
    )
    assert total == -4400.25


async def test_card_in_credit_adds_to_the_total(monkeypatch):
    accounts = [_account("Checking", "depository", 100.0), _account("Card", "credit", -20.0)]
    assert await _total(monkeypatch, *accounts) == 120.0


async def test_other_accounts_unchanged(monkeypatch):
    accounts = [_account("Checking", "depository", 100.0), _account("Fund", "investment", 50.0)]
    assert await _total(monkeypatch, *accounts, _account("Empty", "depository", None)) == 150.0
