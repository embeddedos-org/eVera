"""Supervisor agent — orchestrates routing and conversation continuity."""

from __future__ import annotations

import logging

from vera.brain.router import RouteDecision, TierRouter
from vera.brain.state import VeraState
from vera.providers.manager import ProviderManager
from vera.providers.models import ModelTier

logger = logging.getLogger(__name__)

# Sessions remembered for follow-ups; every WebSocket connection is a new one.
MAX_TRACKED_SESSIONS = 1000


class SupervisorAgent:
    """Top-level supervisor that routes transcripts and maintains conversation flow."""

    def __init__(self, provider_manager: ProviderManager) -> None:
        self._router = TierRouter(provider_manager)
        # session_id → (agent, intent) of that session's last classified request
        self._last: dict[str, tuple[str, str]] = {}

    async def classify(self, state: VeraState) -> VeraState:
        """Classify the transcript and update state with routing decision."""
        transcript = state.get("transcript", "")
        session_id = state.get("session_id", "default")

        # Handle follow-up patterns
        if self._is_followup(transcript) and session_id in self._last:
            last_agent, last_intent = self._last[session_id]
            logger.info("Follow-up detected — reusing agent: %s", last_agent)
            state["agent_name"] = last_agent
            state["intent"] = last_intent or "followup"
            state["tier"] = self._router._agent_tier(last_agent)
            state["confidence"] = 0.9
            return state

        # Full classification
        decision: RouteDecision = await self._router.classify(transcript)

        state["agent_name"] = decision.agent_name
        state["intent"] = decision.intent
        state["tier"] = decision.tier
        state["confidence"] = decision.confidence

        # Store Tier 0 template if applicable
        if decision.response_template:
            state["metadata"] = state.get("metadata", {})
            state["metadata"]["response_template"] = decision.response_template

        # Track for follow-ups
        if decision.agent_name != "tier0":
            self._last.pop(session_id, None)
            self._last[session_id] = (decision.agent_name, decision.intent)
            if len(self._last) > MAX_TRACKED_SESSIONS:
                self._last.pop(next(iter(self._last)))  # least recently used

        logger.info(
            "Classification: agent=%s intent=%s tier=%s confidence=%.2f",
            decision.agent_name,
            decision.intent,
            ModelTier(decision.tier).name,
            decision.confidence,
        )
        return state

    def _is_followup(self, transcript: str) -> bool:
        """Detect follow-up patterns like 'tell me more', 'and also', etc."""
        followup_phrases = [
            "tell me more",
            "go on",
            "continue",
            "and also",
            "what else",
            "more about",
            "elaborate",
            "can you expand",
            "keep going",
        ]
        lower = transcript.lower().strip()
        return any(phrase in lower for phrase in followup_phrases)

    def reset(self) -> None:
        """Reset conversation tracking."""
        self._last.clear()
