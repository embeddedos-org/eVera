"""POST /models/select (vera/app.py)."""

from __future__ import annotations

from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from vera.app import create_app
from vera.providers.manager import ProviderManager
from vera.providers.models import MODEL_BY_ID


def test_select_returns_the_chosen_model():
    client = TestClient(create_app(MagicMock(provider_manager=ProviderManager())))

    response = client.post("/models/select", json={"task_type": "general"})

    assert response.status_code == 200
    body = response.json()
    model = MODEL_BY_ID[body["model_name"]]
    assert (body["provider"], body["tier"], body["description"]) == (model.provider, model.tier.name, model.description)


def test_no_model_is_still_a_404():
    manager = MagicMock()
    manager.select_model.return_value = None
    client = TestClient(create_app(MagicMock(provider_manager=manager)))
    assert client.post("/models/select", json={}).status_code == 404
