"""Messaging integrations — Slack, Discord, Telegram bots.

Vera can receive commands from and send proactive notifications to messaging apps.
Each integration runs as a webhook listener on the FastAPI server.

Setup:
- Slack: Create a Slack App, set VERA_SLACK_BOT_TOKEN and VERA_SLACK_SIGNING_SECRET
- Discord: Create a Discord Bot, set VERA_DISCORD_BOT_TOKEN
- Telegram: Create via @BotFather, set VERA_TELEGRAM_BOT_TOKEN
- WhatsApp: run vera/messaging/whatsapp_bridge.js, set VERA_WHATSAPP_BRIDGE_SECRET
  (same value for the bridge and the server) and VERA_WHATSAPP_ALLOWED_SENDERS
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import time
from typing import Any

logger = logging.getLogger(__name__)

# Config from env
SLACK_BOT_TOKEN = os.getenv("VERA_SLACK_BOT_TOKEN", "")
SLACK_SIGNING_SECRET = os.getenv("VERA_SLACK_SIGNING_SECRET", "")
DISCORD_BOT_TOKEN = os.getenv("VERA_DISCORD_BOT_TOKEN", "")
TELEGRAM_BOT_TOKEN = os.getenv("VERA_TELEGRAM_BOT_TOKEN", "")
WHATSAPP_BRIDGE_SECRET = os.getenv("VERA_WHATSAPP_BRIDGE_SECRET", "")
WHATSAPP_ALLOWED_SENDERS = os.getenv("VERA_WHATSAPP_ALLOWED_SENDERS", "")


# ============================================================
# SLACK
# ============================================================


async def handle_slack_event(body: dict, headers: dict, brain: Any, *, raw_body: bytes = b"") -> dict:
    """Handle incoming Slack events (messages, slash commands).

    Args:
        body: The parsed Slack payload.
        headers: The request headers, including ``x-slack-request-timestamp``
            and ``x-slack-signature``.
        brain: The brain instance used to process message text.
        raw_body: The original HTTP request bytes, exactly as received.
            Slack computes its HMAC over these bytes, so callers MUST pass
            them whenever ``VERA_SLACK_SIGNING_SECRET`` is set; a payload
            re-serialised from ``body`` will not reproduce the signed base
            string and every genuine event would be rejected. The default
            ``b""`` fails closed rather than accepting unverified input.

    Returns:
        ``{"challenge": ...}`` for a URL-verification handshake,
        ``{"error": "Invalid signature"}`` if verification fails, otherwise
        ``{"status": "ok"}`` (with a ``response`` key when the brain replied).

    Example:
        >>> raw = b'{"type":"event_callback","event":{"type":"reaction_added"}}'
        >>> headers = {
        ...     "x-slack-request-timestamp": ts,
        ...     "x-slack-signature": slack_sig,
        ... }
        >>> await handle_slack_event(
        ...     json.loads(raw), headers, brain, raw_body=raw
        ... )
        {'status': 'ok'}
    """
    # URL verification challenge
    if body.get("type") == "url_verification":
        return {"challenge": body["challenge"]}

    # Verify request signature
    if SLACK_SIGNING_SECRET and not _verify_slack_signature(raw_body, headers):
        return {"error": "Invalid signature"}

    event = body.get("event", {})
    event_type = event.get("type")

    if event_type == "message" and not event.get("bot_id"):
        text = event.get("text", "")
        channel = event.get("channel", "")
        user = event.get("user", "")

        if text.strip():
            result = await brain.process(text, session_id=f"slack-{user}")
            await _send_slack_message(channel, result.response)

            return {"status": "ok", "response": result.response}

    return {"status": "ok"}


async def _send_slack_message(channel: str, text: str) -> None:
    """Send a message to a Slack channel."""
    if not SLACK_BOT_TOKEN:
        return
    try:
        import httpx

        async with httpx.AsyncClient() as client:
            await client.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {SLACK_BOT_TOKEN}"},
                json={"channel": channel, "text": text},
            )
    except Exception as e:
        logger.warning("Slack send failed: %s", e)


def _verify_slack_signature(raw_body: bytes, headers: dict) -> bool:
    """Verify Slack request signature.

    Slack computes its HMAC over the raw HTTP body bytes, so the
    base string must use those bytes, not a re-serialised dict.
    """
    timestamp = headers.get("x-slack-request-timestamp", "")
    signature = headers.get("x-slack-signature", "")

    if abs(time.time() - int(timestamp or 0)) > 300:
        return False

    sig_basestring = f"v0:{timestamp}:".encode() + raw_body
    my_sig = (
        "v0="
        + hmac.new(
            SLACK_SIGNING_SECRET.encode(),
            sig_basestring,
            hashlib.sha256,
        ).hexdigest()
    )

    return hmac.compare_digest(my_sig, signature)


async def send_slack_notification(channel: str, message: str) -> bool:
    """Proactively send a notification to Slack."""
    if not SLACK_BOT_TOKEN:
        return False
    await _send_slack_message(channel, message)
    return True


# ============================================================
# SLACK — Channel monitoring helpers
# ============================================================

_user_info_cache: dict[str, dict] = {}


async def fetch_channel_history(channel: str, oldest: str = "0", limit: int = 50) -> list[dict]:
    """Fetch recent messages from a Slack channel via conversations.history API."""
    if not SLACK_BOT_TOKEN:
        return []
    try:
        import httpx

        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://slack.com/api/conversations.history",
                headers={"Authorization": f"Bearer {SLACK_BOT_TOKEN}"},
                params={"channel": channel, "oldest": oldest, "limit": limit},
            )
            data = resp.json()
            if data.get("ok"):
                return data.get("messages", [])
            logger.warning("Slack conversations.history failed: %s", data.get("error", "unknown"))
    except Exception as e:
        logger.warning("fetch_channel_history failed: %s", e)
    return []


async def fetch_channel_info(channel: str) -> dict:
    """Fetch channel metadata via conversations.info API."""
    if not SLACK_BOT_TOKEN:
        return {}
    try:
        import httpx

        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://slack.com/api/conversations.info",
                headers={"Authorization": f"Bearer {SLACK_BOT_TOKEN}"},
                params={"channel": channel},
            )
            data = resp.json()
            if data.get("ok"):
                return data.get("channel", {})
            logger.warning("Slack conversations.info failed: %s", data.get("error", "unknown"))
    except Exception as e:
        logger.warning("fetch_channel_info failed: %s", e)
    return {}


async def get_user_info(user_id: str) -> dict:
    """Fetch Slack user info with module-level caching."""
    if user_id in _user_info_cache:
        return _user_info_cache[user_id]

    if not SLACK_BOT_TOKEN:
        return {}
    try:
        import httpx

        async with httpx.AsyncClient() as client:
            resp = await client.get(
                "https://slack.com/api/users.info",
                headers={"Authorization": f"Bearer {SLACK_BOT_TOKEN}"},
                params={"user": user_id},
            )
            data = resp.json()
            if data.get("ok"):
                user = data.get("user", {})
                _user_info_cache[user_id] = user
                return user
            logger.warning("Slack users.info failed: %s", data.get("error", "unknown"))
    except Exception as e:
        logger.warning("get_user_info failed: %s", e)
    return {}


# ============================================================
# DISCORD
# ============================================================


async def handle_discord_interaction(body: dict, brain: Any) -> dict:
    """Handle Discord interactions (slash commands, messages)."""
    interaction_type = body.get("type")

    # Ping verification
    if interaction_type == 1:
        return {"type": 1}

    # Slash command or message
    if interaction_type == 2:
        data = body.get("data", {})
        text = data.get("options", [{}])[0].get("value", "") if data.get("options") else data.get("name", "")
        user_id = body.get("member", {}).get("user", {}).get("id", "unknown")

        if text:
            result = await brain.process(text, session_id=f"discord-{user_id}")
            return {
                "type": 4,
                "data": {"content": result.response},
            }

    return {"type": 4, "data": {"content": "I didn't understand that."}}


async def send_discord_message(channel_id: str, message: str) -> bool:
    """Send a message to a Discord channel."""
    if not DISCORD_BOT_TOKEN:
        return False
    try:
        import httpx

        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://discord.com/api/v10/channels/{channel_id}/messages",
                headers={"Authorization": f"Bot {DISCORD_BOT_TOKEN}"},
                json={"content": message},
            )
        return True
    except Exception as e:
        logger.warning("Discord send failed: %s", e)
        return False


# ============================================================
# TELEGRAM
# ============================================================


async def handle_telegram_update(body: dict, brain: Any) -> dict:
    """Handle incoming Telegram updates (messages)."""
    message = body.get("message", {})
    text = message.get("text", "")
    chat_id = message.get("chat", {}).get("id")
    user_id = message.get("from", {}).get("id", "unknown")

    if text and chat_id:
        # Skip /start command
        if text == "/start":
            await send_telegram_message(
                chat_id,
                "Hey! 👋 I'm Vera, your AI buddy! Just send me a message and I'll help you out!",
            )
            return {"status": "ok"}

        result = await brain.process(text, session_id=f"telegram-{user_id}")
        await send_telegram_message(chat_id, result.response)
        return {"status": "ok", "response": result.response}

    return {"status": "ok"}


async def send_telegram_message(chat_id: int | str, message: str) -> bool:
    """Send a message to a Telegram chat."""
    if not TELEGRAM_BOT_TOKEN:
        return False
    try:
        import httpx

        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
                json={"chat_id": chat_id, "text": message, "parse_mode": "Markdown"},
            )
        return True
    except Exception as e:
        logger.warning("Telegram send failed: %s", e)
        return False


# ============================================================
# WHATSAPP (local whatsapp-web.js bridge)
# ============================================================


def _phone_digits(number: str) -> str:
    """'+1 (555) 010-0100' -> '15550100100'; '' for anything that is not a phone number."""
    digits = "".join(ch for ch in number if ch.isdigit())
    if not digits or any(ch.isalpha() for ch in number):
        return ""
    return digits


def _whatsapp_sender_allowed(sender: str) -> bool:
    allowed = {_phone_digits(n) for n in WHATSAPP_ALLOWED_SENDERS.split(",")} - {""}
    sender_digits = _phone_digits(sender)
    return bool(sender_digits) and sender_digits in allowed


async def handle_whatsapp_bridge_message(body: dict, headers: dict, brain: Any) -> dict:
    """Handle a message forwarded by the local whatsapp-web.js bridge.

    The bridge relays every message sent to the user's own WhatsApp account,
    from any contact, so this fails closed: nothing reaches the brain unless
    the shared bridge secret matches and the sender is on the allowlist.
    The reply is returned to the bridge, which sends it.
    """
    if not WHATSAPP_BRIDGE_SECRET:
        logger.warning("WhatsApp bridge message refused: VERA_WHATSAPP_BRIDGE_SECRET is not set")
        return {"error": "WhatsApp bridge is not configured"}

    supplied = headers.get("x-evera-bridge-secret", "")
    if not hmac.compare_digest(supplied.encode(), WHATSAPP_BRIDGE_SECRET.encode()):
        return {"error": "Invalid bridge secret"}

    sender = str(body.get("from", ""))
    text = str(body.get("message", "")).strip()
    if not _whatsapp_sender_allowed(sender):
        # Ignored without a reply, so unknown contacts get no answer from Vera.
        logger.info("WhatsApp message from a sender not in VERA_WHATSAPP_ALLOWED_SENDERS ignored")
        return {"status": "ignored"}
    if not text:
        return {"status": "ignored"}

    result = await brain.process(text, session_id=f"whatsapp-{_phone_digits(sender)}")
    return {"status": "ok", "reply": result.response}


# ============================================================
# NOTIFICATION ROUTER — sends to all configured channels
# ============================================================


async def broadcast_notification(message: str, channels: dict | None = None) -> dict:
    """Send a notification to all configured messaging platforms.

    channels = {"slack": "#general", "discord": "123456", "telegram": "789012"}
    """
    results = {}

    if SLACK_BOT_TOKEN:
        slack_channel = (channels or {}).get("slack", "#general")
        results["slack"] = await send_slack_notification(slack_channel, message)

    if DISCORD_BOT_TOKEN:
        discord_channel = (channels or {}).get("discord", "")
        if discord_channel:
            results["discord"] = await send_discord_message(discord_channel, message)

    if TELEGRAM_BOT_TOKEN:
        telegram_chat = (channels or {}).get("telegram", "")
        if telegram_chat:
            results["telegram"] = await send_telegram_message(telegram_chat, message)

    return results
