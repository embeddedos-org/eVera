# eVera: System overview

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Purpose and scope

eVera is a local-first, multi-agent personal assistant. A Python backend classifies each user request, routes it to one of its agents, calls a local or cloud language model through LiteLLM, and returns the answer to a terminal, a voice loop, a web UI or a client application ([`README.md`](../../README.md), [`main.py`](../../main.py), [`vera/core.py`](../../vera/core.py)).

In the organisation design eVera is the optional local-first agent user interface at layer L8, running in trust zone Z3. It is the candidate implementation of the optional gateway unit `eos-agentd` and may enter an EoS profile only after the EI14 Z3 admission criteria pass (ADR-207 clause 9, `architecture.md` §5.1 and §5.3).

Scope of this repository at cf9c673:

- backend, agents, tools, memory, knowledge base, scheduler and safety policy (`vera/`, `config.py`, `main.py`);
- plugins (`plugins/`);
- client surfaces: web UI (`vera/static/`), Electron desktop shell (`electron/`), VS Code extension (`vscode-extension/`), browser extension (`extension/`), React Native mobile app with Android Automotive, Wear OS and CarPlay modules (`mobile/`, described as incomplete in [`README.md`](../../README.md));
- container and hosted deployment (`Dockerfile`, `docker-compose.yml`, `docker-compose.prod.yml`, `docker-compose.staging.yml`, `deploy/nginx/`) and installers (`setup.sh`, `install.sh`, `setup_vera.py`, `scripts/setup.ps1`);
- tests (`tests/`, plus the uncollected `tests_backup/` and root scripts) and one CI/CD workflow (`.github/workflows/evera.yml`);
- documentation (`docs/`, `mkdocs.yml`), an engineering-agent scaffold (`.ai/`, `AGENTS.md`) and promotional scripts (`promo/`).

The 38 subsystems are listed with their paths in the [coverage table](README.md#subsystem-coverage).

## Out of scope

- **Device or actuator authority.** The ownership table lists "Release or device signing authority, direct device access" as explicitly not owned by eVera. The device controller (Z0) owns outputs (ADR-207 clauses 1 and 2).
- **Policy and identity authority.** Trust, policy, identity and audit belong to eSec (Z1, target). eVera's internal role and policy modules are local to the application and are not an organisation identity authority (ADR-207 clause 8).
- **Durable gateway workflow.** Owned by eFlow or a new owner per open decision OD-9, not by eVera.
- **Model admission and tensor runtime.** eAI (EI20); text generation binding is eLLM (EC11). eVera calls model servers but does not admit models into a profile.
- **`eos-agentd` packaging.** Not present in this repository ([`README.md`](../../README.md), "Where it fits in EoS").

## Context diagram

Current state, except edges labelled "target".

```mermaid
flowchart TB
  subgraph clients["Clients (this repository)"]
    web["Web UI / PWA (vera/static)"]
    ele["Electron shell (electron)"]
    vsc["VS Code extension (vscode-extension)"]
    bext["Browser extension (extension)"]
    mob["Mobile app (mobile, incomplete)"]
    term["Terminal and voice loop (main.py)"]
  end
  subgraph backend["eVera backend (vera, config.py)"]
    api["FastAPI app (vera/app.py)"]
    brain["VeraBrain + LangGraph pipeline"]
  end
  clients --> api
  term --> brain
  api --> brain
  brain --> local["Local model servers: Ollama, LM Studio, Jan, llama.cpp"]
  brain -. "WWW mode only" .-> cloudllm["Cloud LLM APIs via LiteLLM"]
  brain --> ext["External services used by agents and messaging (web search, Slack, Discord, Telegram, Home Assistant, others)"]
  brain --> host["Host OS: files, shell, input devices, audio"]
  subgraph eos["EoS organisation (target, EC14 and EI14)"]
    wf["Durable workflow Z2 (OD-9)"]
    sec["eSec policy Z1"]
    ctx["eDB governed context Z2"]
  end
  brain -. "target: typed proposal only" .-> wf
  ctx -. "target: provenanced context" .-> brain
  wf -. "target" .-> sec
```

## Deployment and build targets

| Target | How it is produced | Evidence at cf9c673 |
| --- | --- | --- |
| Source install (Linux, macOS) | [`setup.sh`](../../setup.sh), then `python main.py --mode server` | Script in repository; not run for this document |
| Source install (Windows) | [`scripts/setup.ps1`](../../scripts/setup.ps1) | Script in repository; not run for this document |
| Python package `vera` 3.0.1 | setuptools via [`pyproject.toml`](../../pyproject.toml) (`packages.find include = ["vera*"]`, script `vera = "main:main"`) | Not verified as importable; `architecture.md` records "Wheel builds but cannot be imported" (see Gaps) |
| Container image `evera:latest` | [`Dockerfile`](../../Dockerfile) (two-stage `python:3.12-slim`), [`docker-compose.yml`](../../docker-compose.yml) with nginx, certbot and Ollama services; [`Makefile`](../../Makefile) targets | Files in repository; not built for this document |
| Desktop installers (Windows NSIS, macOS DMG, Linux AppImage and deb) | PyInstaller backend ([`build_backend.py`](../../build_backend.py), [`vera.spec`](../../vera.spec)) plus electron-builder ([`electron/package.json`](../../electron/package.json)) | Built only on `v*` tags by [`evera.yml`](../../.github/workflows/evera.yml); [`README.md`](../../README.md) states no installer binaries are attached to the v2.x or v3.x releases |
| Android APKs (phone, Android Automotive, Wear OS), iOS archive (CarPlay scene) | `mobile/android/{app,automotive,wear}`, `mobile/ios/VeraCarPlay`, jobs `build-android` and `build-ios` in `evera.yml` | Tag-only jobs; README describes the mobile app as incomplete |
| Hosted web instance | [`docker-compose.prod.yml`](../../docker-compose.prod.yml), [`deploy/nginx/conf.d/evera.conf`](../../deploy/nginx/conf.d/evera.conf) (server names `evera.embeddedos.org`, `evera-api.embeddedos.org`) | Configuration only; whether an instance runs was not verified |
| VS Code `.vsix` | [`vscode-extension/package.json`](../../vscode-extension/package.json) | Tag-only job |
| Browser extension | [`extension/manifest.json`](../../extension/manifest.json) (Manifest V3) | No CI job (README) |

No EoS device (D) or gateway (G) profile includes eVera at cf9c673; the design excludes it from deployable profiles until EI14 passes.

## Placement in the organisation design

The design places eVera in four documents: the ownership table and gateway-unit table of `architecture.md` (§2 and §5.1), ADR-207 clause 3, the Agent/MCP row of the component catalog, and register entry J10. The full trace is the [design-flow traceability table](README.md#design-flow-traceability).

```mermaid
flowchart TB
  subgraph design["Design (target)"]
    agt["eos-agentd / eVera, Z3 (diagram 06 node AGT)"]
    ctx["eDB governed context, Z2"]
    wf["Durable workflow, Z2 (OD-9)"]
    pol["eSec policy, Z1"]
    ai["eAI and eLLM inference, Z3"]
    ctx -->|"flow F12"| agt
    agt -->|"flow F13 proposal only"| wf
    wf -->|"flow F07"| pol
  end
  subgraph repo["eVera at cf9c673"]
    ui["Clients and API (S4, S24 to S29)"]
    rt["Agent runtime (S5, S6)"]
    wfl["Workflow engine, crews, scheduler (S7, S18)"]
    mem["Memory and retrieval stores (S14, S15)"]
    prov["Provider routing (S10)"]
    conn["Connectors (S21)"]
  end
  ui -. "placed: agent UI" .-> agt
  rt -. "partly placed: J10 co-owner" .-> agt
  wfl -. "overlaps" .-> wf
  mem -. "overlaps" .-> ctx
  prov -. "overlaps" .-> ai
  conn -. "overlaps: Enterprise cluster" .-> wf
```

| Part of the repository | Design placement | Status |
| --- | --- | --- |
| Agent UI and clients | ADR-207 clause 3 "agent user interface in eVera (Z3, optional)" | Placed; the clients that run outside a gateway (desktop, IDE, browser, phone, car, watch, hosted web) have no profile or zone |
| Agent runtime and tools | J10 co-owner; ADR-207 clause 4 moves eAI's agent code to eFlow; `eos-agentd` owner "eVera or agent worker" | Partly placed; boundary with eFlow undefined |
| Workflow engine, crews, scheduler | Catalog "Durable workflow" (eFlow), I14, AO02 | Not placed in eVera |
| Memory and retrieval | Catalog "Context fabric" (eDB/eSec/eFlow), AO03, J11 | Not placed in eVera |
| Provider routing | eAI and eLLM (ADR-207 clause 3, EC11), V1018 | Not placed in eVera |
| Chat and work connectors | Catalog "Enterprise" (eSyncBridge-Agents/eOffice), flow F26 | Not placed in eVera |

## Current state

- The backend has five run modes (`text`, `cli`, `server`, `both`, `all`) selected by `--mode` in [`main.py`](../../main.py).
- Three operating modes (`local`, `lan`, `www`) restrict which agents and model providers are used ([`vera/operating_mode.py`](../../vera/operating_mode.py), `ZONE_PROVIDER_POLICY` in [`vera/providers/models.py`](../../vera/providers/models.py)). Separately, incoming connections are classified as LOCAL, LAN or WWW network zones ([`vera/network_zones.py`](../../vera/network_zones.py)). These application zones are not the organisation trust zones Z0 to Z6.
- 41 agents are registered by default and five more register when enabled in configuration ([`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py)).
- The provider registry holds 159 model entries for 12 providers; 123 of them are for the four offline providers ([`vera/providers/models.py`](../../vera/providers/models.py), counted for this document).
- No MCP client or server code exists under `vera/`; [`vera/safety/mcp_policy.py`](../../vera/safety/mcp_policy.py) is a server-configuration gate exercised by [`tests/test_mcp_tool_use_policy.py`](../../tests/test_mcp_tool_use_policy.py).
- The most recent `eVera CI/CD` runs on GitHub Actions for cf9c673 (push on 2026-12-14, schedule on 2026-12-15) concluded "success". This is a GitHub Actions record, not a repository file, and it covers only the jobs that ran (see [EXECUTION-FLOW.md](EXECUTION-FLOW.md)).

## Target state (v10.2.1)

- eVera remains an optional L8 agent UI in Z3 (ADR-207 clause 3, adoption map).
- It enters a profile only through EI14: separate identity, a tool allowlist, no ambient credentials, token, spend, time and device budgets, and boundary tests (`architecture.md` §5.3 "Z3 admission").
- It can only propose. Proposals go to the durable workflow (eFlow or a new owner, OD-9) and are decided by eSec policy; the controller rechecks independently. There is no route from an agent to a HAL or actuator (ADR-207 clause 2; end-to-end flow stage 10; flows F13, F26, F28 and F33).
- Its agent and context artifacts conform to EC14 (agent manifest, task budget, retrieval policy) and the agent requirements AO01 to AO08.
- It must not hold release or device signing authority and must not invoke an irreversible operation (ADR-205 clause 9).
- It waits on EI15 like every other component before entering a profile (ADR-207 consequences).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No `eos-agentd` unit, manifest or Z3 admission evidence | [`README.md`](../../README.md) "Where it fits in EoS"; no unit or manifest file in the repository; `architecture.md` §5.1 lists `eos-agentd` / eVera as "not admitted" | EI14 |
| Python package is not self-contained | [`pyproject.toml`](../../pyproject.toml) packages only `vera*`, while [`vera/core.py`](../../vera/core.py) and [`vera/app.py`](../../vera/app.py) import the top-level module `config` ([`config.py`](../../config.py)) and the console script targets `main:main` ([`main.py`](../../main.py)); `architecture.md` records "Wheel builds but cannot be imported"; end-to-end flow stage 9 says packaging needs work before eVera can enter a profile | EI14 |
| Track 1 design sketch contradicts the organisation role | [`docs/track1/on-device-system-service.md`](../track1/on-device-system-service.md) describes eVera as a resident service that "starts at boot" and has "actuators" driving hardware bridges through an MCP gateway; ADR-207 makes eVera optional, Z3 and proposal-only, and ADR-205 clause 9 forbids autonomous irreversible operations | [eVera#186](https://github.com/embeddedos-org/eVera/issues/186) |
| Agent and tool counts disagree across repository texts | `description` in [`pyproject.toml`](../../pyproject.toml) says "43+ agents, 278+ tools"; the module docstring of [`vera/operating_mode.py`](../../vera/operating_mode.py) says "All 39 agents active"; [`README.md`](../../README.md) says 41 agents and about 320 tool classes; the default registry in [`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py) has 41 entries; the OpenAPI description and `/info` in [`vera/app.py`](../../vera/app.py) say "43 agents, 278+ tools"; ADR-208 clauses 6 and 8 | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Application zone names collide with organisation trust zones | [`vera/network_zones.py`](../../vera/network_zones.py) and [`vera/operating_mode.py`](../../vera/operating_mode.py) use LOCAL, LAN and WWW "zones" and modes; the glossary defines zones only as Z0 to Z6; no mapping is documented | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Role boundary with eFlow, eDB, eAI and eSyncBridge-Agents not defined | "Placement in the organisation design" above; [README.md](README.md#gaps) | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Deployment surfaces outside the gateway profile not placed | Hosted configuration and client packages in the deployment table above; EI30 lists only operating-mode names for eVera | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
