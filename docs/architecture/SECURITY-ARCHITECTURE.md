# eVera: Security architecture

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This file describes assets, trust boundaries, controls that exist and controls the organisation design requires. It does not assess how well any control works.

Open security findings are tracked through private security advisories (backlog item EI15); this document does not describe them.

Vulnerability reports follow [`SECURITY.md`](../../SECURITY.md).

## Assets

| Asset | Where it lives |
| --- | --- |
| Conversation history, memory and learned facts | `conversations.db`, FAISS index, `semantic.json` (see [DATA-FLOW.md](DATA-FLOW.md#persistence)) |
| Secrets the user stores in the vault | Encrypted vault file ([`vera/memory/secure.py`](../../vera/memory/secure.py)) |
| Provider and integration credentials supplied by the operator | Environment variables with `VERA_*` prefixes ([`config.py`](../../config.py), [`.env.example`](../../.env.example)) |
| Local user accounts and audit entries | `rbac/` JSON files ([`vera/rbac.py`](../../vera/rbac.py)) |
| Knowledge-base documents | `data/knowledge` ([`vera/knowledge/rag.py`](../../vera/knowledge/rag.py)) |
| The host the backend runs on (files, processes, input devices, audio, network reach) | Reached through agent tools ([`vera/brain/agents/`](../../vera/brain/agents), [`vera/action/executor.py`](../../vera/action/executor.py)) |
| Build and release artifacts | GitHub Actions artifacts and GitHub Releases ([`.github/workflows/evera.yml`](../../.github/workflows/evera.yml)) |

## Trust boundaries and zones

**Organisation zone (ADR-207).** eVera as a whole is a Z3 component: "inference workers, media parsers, agents (including eVera), MCP, third-party apps, enterprise connectors, each with isolated identity, budget and allowed data and tools" (`architecture.md` §5.3). It is never Z0 (controller), Z1 (trust and audit), Z4 (maintenance and factory) or a signing identity.

**Application boundaries (current state).** The LOCAL, LAN and WWW "zones" in [`vera/network_zones.py`](../../vera/network_zones.py) are an application-level connection classification, not organisation trust zones.

```mermaid
flowchart LR
  subgraph z3["Organisation zone Z3: eVera (optional, not admitted)"]
    subgraph proc["Backend process"]
      api["HTTP and WebSocket API"]
      core["Pipeline, policy, agents"]
      store[("Local data directory")]
    end
  end
  clients["Clients: web, desktop, IDE, browser, mobile"] -->|"B1: network zone classification"| api
  core -->|"B2: local model servers"| local["Ollama, LM Studio, Jan, llama.cpp"]
  core -->|"B3: cloud providers, WWW mode"| cloud["Cloud LLM APIs"]
  core -->|"B4: agent tools"| host["Host OS and external services"]
  plugins["plugins directory"] -->|"B5: loaded code"| core
  ext["Messaging services"] -->|"B6: webhooks"| api
  core -. "target: proposal only" .-> z2["Workflow Z2 (OD-9)"]
  z2 -. "target" .-> z1["eSec Z1"]
```

| Boundary | Between | Control family present today |
| --- | --- | --- |
| B1 | Clients and the API | Network-zone classification, per-zone authentication and rate limiting, CORS configuration |
| B2 | Backend and local model servers | Operating mode restricts providers |
| B3 | Backend and cloud model providers | Operating mode `www` required; privacy guard can force local processing |
| B4 | Agents and the host or external services | Policy engine (allow, confirm, deny), operating-mode agent gate, path and action settings |
| B5 | Plugin code and the backend | Plugins are loaded from a fixed directory |
| B6 | Messaging services and webhook routes | Per-service request verification |

## Identities, keys and signing

| Identity or key | Purpose | Defined in |
| --- | --- | --- |
| Server API key (`VERA_SERVER_API_KEY`) | Authenticates API clients according to the per-zone policy | `ServerSettings` in [`config.py`](../../config.py); [`vera/network_zones.py`](../../vera/network_zones.py) |
| Local users and roles | Role-based permission checks and an audit log for user management | [`vera/rbac.py`](../../vera/rbac.py) |
| Vault key | Key for the encrypted vault | [`vera/memory/secure.py`](../../vera/memory/secure.py) |
| Provider and integration keys | Calls to cloud models and external services | `LLMSettings` and other settings classes in [`config.py`](../../config.py) |
| CI token | GitHub Actions workflow permissions | [`evera.yml`](../../.github/workflows/evera.yml), [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) |

These identities are local to the application. In an EoS profile, identity is delegated to eSec and no repository-local identity authority is used (ADR-207 clause 8). Release signing is a design requirement under ADR-205 (clause 8: signing lanes only in `release.yml`, `scheduled.yml` or `ci.yml` under the workflow allowlist and approval gate, and never available to pull-request CI); eVera holds no device or release signing authority (`architecture.md` ownership table).

## Supply-chain controls

Present at cf9c673:

- Dependabot for GitHub Actions, pip and Docker ([`.github/dependabot.yml`](../../.github/dependabot.yml)).
- The organisation linked-issue policy, called by commit SHA with read-only permissions ([`.github/workflows/linked-issue.yml`](../../.github/workflows/linked-issue.yml)).
- A lock file for the Electron client ([`electron/package-lock.json`](../../electron/package-lock.json)).
- A single code-owner team for all paths ([`CODEOWNERS`](../../CODEOWNERS)).
- Contributor security guidance ([`SECURITY-STANDARDS.md`](../../SECURITY-STANDARDS.md), [`AGENTS.md`](../../AGENTS.md)) and a pull-request template ([`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md)).
- `bandit` and `safety` listed in the `dev` extra of [`pyproject.toml`](../../pyproject.toml).

## Controls present today

| Control | Path | Test in repository |
| --- | --- | --- |
| Safety policy engine: allow, confirm or deny per `agent.tool`, with configurable lists | [`vera/safety/policy.py`](../../vera/safety/policy.py), `SafetySettings` in [`config.py`](../../config.py) | [`tests/unit/test_policy_service.py`](../../tests/unit/test_policy_service.py) |
| Confirmation step before actions marked "confirm" | [`vera/brain/graph.py`](../../vera/brain/graph.py) `confirmation_node`, [`vera/core.py`](../../vera/core.py) `confirm_action` | Not verified |
| Operating modes restricting agents and providers | [`vera/operating_mode.py`](../../vera/operating_mode.py), `ZONE_PROVIDER_POLICY` in [`vera/providers/models.py`](../../vera/providers/models.py) | [`tests/unit/test_operating_mode.py`](../../tests/unit/test_operating_mode.py) |
| PII detection, anonymisation and forced local processing | [`vera/safety/privacy.py`](../../vera/safety/privacy.py) | [`tests/test_privacy_guard.py`](../../tests/test_privacy_guard.py) |
| MCP server-configuration gate, deny-closed without an allowlist | [`vera/safety/mcp_policy.py`](../../vera/safety/mcp_policy.py); policy text [`docs/mcp-tool-use-policy.md`](../mcp-tool-use-policy.md) | [`tests/test_mcp_tool_use_policy.py`](../../tests/test_mcp_tool_use_policy.py) |
| Network-zone classification, per-zone authentication and rate limiting | [`vera/network_zones.py`](../../vera/network_zones.py), `ServerSettings` in [`config.py`](../../config.py) | Root-level [`test_zones_e2e.py`](../../test_zones_e2e.py) |
| Role-based access control with audit log | [`vera/rbac.py`](../../vera/rbac.py) | Not verified |
| Encrypted vault | [`vera/memory/secure.py`](../../vera/memory/secure.py) | Not verified |
| Container runs as a non-root `vera` user, with a health check | [`Dockerfile`](../../Dockerfile) | Not applicable |

## Controls the design requires

Each item is a design requirement for eVera before it enters any EoS profile; none is claimed as present.

1. **Z3 admission (EI14).** Separate identity, a tool allowlist, no ambient credentials, token, spend, time and device budgets, and boundary tests (`architecture.md` §5.3).
2. **Proposal only.** No direct path from an agent, MCP tool or workflow to a HAL or actuator; proposals pass the workflow (OD-9) and an eSec decision, and the controller rechecks independently (ADR-207 clause 2). A negative test shows an agent or MCP call cannot cause a device command without an eSec decision and a controller check (ADR-207 verification table; EI09, EI14, EC14).
3. **No irreversible operations.** No autonomous agent invokes programming, fuse, erase or signing (ADR-205 clause 9); eVera holds no signing authority.
4. **EC14 negative tests.** Prompt injection, tool authority escalation, blind replay and stale context (contract index row EC14).
5. **Identity from eSec.** No repository-local identity authority in an EoS profile (ADR-207 clause 8).
6. **Isolation evidence.** Names, containers and process boundaries alone are not isolation evidence; enforcement plus tests are required (ADR-207 clause 10).
7. **Security clearance before admission.** A component with open private P0 or P1 findings cannot enter a profile until they are fixed or owner-accepted; the profile carries a security-clearance attestation recorded by a maintainer with advisory access (ADR-207 clause 9 and verification table; EI15).
8. **Workflow and release controls.** CI lanes only in the allowlisted files under the reusable workflow guard and approval gate; signing and SBOM and provenance only in `release.yml` (EI18; ADR-205 clause 8; end-to-end stage 7).

## Current state

eVera runs as one process that holds all of its credentials, policies and agents. Its controls are application-level: connection classification, API key, local roles, policy engine, operating modes, privacy guard and an encrypted vault, each with the paths above. None of the organisation's Z3 admission criteria is evidenced in the repository.

## Target state (v10.2.1)

eVera becomes an `eos-agentd`-style Z3 unit with its own identity, explicit tool allowlist and budgets, consuming governed context and emitting only typed proposals, under eSec policy and the EI15 clearance rule, as listed in "Controls the design requires".

## Gaps

These are design gaps, not security findings.

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No Z3 admission evidence (identity, allowlist, budgets, boundary tests) | No unit, manifest or boundary-test file in the repository; `architecture.md` §5.1 lists eVera as "not admitted" | EI14 |
| Identity is application-local; no delegation path to eSec | [`vera/rbac.py`](../../vera/rbac.py), `ServerSettings` in [`config.py`](../../config.py); ADR-207 clause 8 | EI14 |
| Workflow guard and approval gate not adopted | [`evera.yml`](../../.github/workflows/evera.yml), [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) | [eVera#183](https://github.com/embeddedos-org/eVera/issues/183) |
