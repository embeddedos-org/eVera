"""vera.messaging is a package, so vera/messaging/whatsapp.py can be imported.

``vera/messaging.py`` and the ``vera/messaging/`` directory (no
``__init__.py``) both existed.  Python resolves ``vera.messaging`` to the
module, so ``import vera.messaging.whatsapp`` failed with
``'vera.messaging' is not a package``, and setuptools did not ship the
directory either.  ``vera/messaging.py`` is now ``vera/messaging/__init__.py``.
"""

from __future__ import annotations

import importlib

import pytest


def test_whatsapp_module_is_importable(monkeypatch):
    whatsapp = importlib.import_module("vera.messaging.whatsapp")
    monkeypatch.setattr(whatsapp, "_manager", None)

    manager = whatsapp.get_whatsapp()

    assert isinstance(manager, whatsapp.WhatsAppManager)
    assert manager is whatsapp.get_whatsapp()


@pytest.mark.parametrize(
    "name",
    [
        "handle_slack_event",
        "handle_discord_interaction",
        "handle_telegram_update",
        "broadcast_notification",
        "fetch_channel_history",
        "SLACK_BOT_TOKEN",
    ],
)
def test_existing_messaging_names_are_unchanged(name):
    messaging = importlib.import_module("vera.messaging")

    assert hasattr(messaging, name)


def test_messaging_package_is_included_in_the_distribution():
    from setuptools import find_packages

    # Same discovery rule as pyproject.toml [tool.setuptools.packages.find].
    assert "vera.messaging" in find_packages(include=["vera*"])
