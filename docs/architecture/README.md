# eVera: Architecture document set

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory is the architecture document set for eVera, written to the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns eVera the **full set**: all eight files, written from the repository's own code. The adoption map names no section of `architecture.md` that seeds this repository, so the target-state text comes from ADR-207, contract EC14, backlog item EI14, the ownership, layer and trust-zone tables of [architecture.md](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md), and the design-flow material listed in [Design-flow traceability](#design-flow-traceability).

## Role in the ecosystem

eVera is the **optional local-first agent user interface** on runtime layer **L8** (agentic workflows), in operational domain I (intelligence) and trust zone **Z3** (model workers, apps, agents and parsers). The adoption map row reads "Optional local-first agent user interface (L8); active (decision of 2026-12-15)". The open-decisions register lists the eVera status as already decided: "Active; the optional local-first agent user interface at L8, under normal profile and security rules" (user decision, 2026-12-15). ADR-207 clause 3 names the target owner of the role: "agent user interface in eVera (Z3, optional)".

| Field | Value (target, from `architecture.md` ownership table) |
| --- | --- |
| Authoritative responsibility | Optional local-first agent UI (L8), Z3 |
| Explicitly not owned | Release or device signing authority, direct device access |
| Current state recorded by the design | Active; the `.github` canon check will stop forbidding the name; "Wheel builds but cannot be imported"; excluded from deployable profiles until the EI14 Z3 criteria pass |
| Gateway unit | `eos-agentd` / eVera (optional), zone Z3, status "eVera exists; not admitted", backlog EI14 |

What the repository holds today (details in [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) and [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md)):

- a Python 3.11+ backend: entry point [`main.py`](../../main.py), settings [`config.py`](../../config.py), FastAPI application [`vera/app.py`](../../vera/app.py), the `VeraBrain` orchestrator [`vera/core.py`](../../vera/core.py) and an eight-node LangGraph pipeline [`vera/brain/graph.py`](../../vera/brain/graph.py);
- 41 default agents and five configuration-enabled agents in [`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py), 321 `Tool` subclasses counted with `rg`, plus plugins from [`plugins/`](../../plugins);
- its own workflow engine, crews, scheduler, memory and retrieval stores, model-provider routing over LiteLLM (159 model entries, 12 providers) and chat-platform connectors;
- clients: web UI [`vera/static/`](../../vera/static), Electron [`electron/`](../../electron), VS Code extension [`vscode-extension/`](../../vscode-extension), browser extension [`extension/`](../../extension) and an incomplete React Native app with Android Automotive, Wear OS and CarPlay modules [`mobile/`](../../mobile);
- container and hosted-deployment configuration ([`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml), [`deploy/nginx/`](../../deploy/nginx));
- one CI/CD workflow [`.github/workflows/evera.yml`](../../.github/workflows/evera.yml) and a linked-issue policy workflow [`.github/workflows/linked-issue.yml`](../../.github/workflows/linked-issue.yml).

The repository README states that `eos-agentd` integration "is a design target; this repository does not contain `eos-agentd` code" ([`README.md`](../../README.md), section "Where it fits in EoS").

```mermaid
flowchart LR
  user["User (voice, text, web, IDE, browser, phone, car)"] --> evera["eVera (L8, Z3, optional)"]
  evera --> llm["Local LLM servers (Ollama, LM Studio, Jan, llama.cpp)"]
  evera -. "WWW mode only" .-> cloud["Cloud LLM providers via LiteLLM"]
  evera -. "target: flow F13 proposal only (EC14, EI14)" .-> wf["Durable workflow Z2 (eFlow or new owner, OD-9)"]
  wf -. "target: flow F07" .-> sec["eSec policy Z1 (target)"]
  ctx["eDB governed context Z2 (target)"] -. "target: flow F12 (EC14)" .-> evera
```

## Audited maturity

**Alpha** (Phase 1 audit, 2026-12-15, as printed in the adoption map). The adoption map prints no audit IDs for eVera. The repository's own labels differ: the README says "Beta / experimental. Not production-ready." ([`README.md`](../../README.md), section "Status") and `pyproject.toml` carries the classifier `Development Status :: 4 - Beta` ([`pyproject.toml`](../../pyproject.toml)). This document uses the audited level; the difference is recorded as a gap below.

## Document index

| File | Content |
| --- | --- |
| [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) | Purpose, scope, context, build and deployment targets, design placement |
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | 38 subsystem subsections: path, responsibility, interface, structure, dependencies, tests |
| [DATA-FLOW.md](DATA-FLOW.md) | Request pipeline, stores and formats, flow-matrix rows, provenance |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Python, Node, Android and container dependencies, pins, vendored code, licences, organisation links |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | Run modes, request, voice and scheduler sequences, CI jobs, place in diagrams 00, 05, 07 and 08 |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | Error model and HTTP codes, fallbacks, pass, fail and not-run semantics, logging |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, zones, forbidden flows to deny, controls present and required |

### Subsystem coverage

Every top-level subsystem found with `git ls-files` at cf9c673 (template rule 9). "Described" means the subsystem has its own subsection in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#subsystems) and appears in the other files where the code has data, errors, dependencies or execution paths. "Design home" says where the organisation design places the subsystem's function.

| ID | Subsystem | Path | Where described | Design home | Status |
| --- | --- | --- | --- | --- | --- |
| S1 | Entry point | `main.py` | COMPONENT-DESIGN S1; EXECUTION-FLOW; ERROR-HANDLING | Agent UI (eVera) | Described |
| S2 | Settings | `config.py`, `.env.example` | COMPONENT-DESIGN S2; DATA-FLOW; SECURITY-ARCHITECTURE | Agent UI (eVera) | Described |
| S3 | Orchestrator | `vera/core.py` | COMPONENT-DESIGN S3; EXECUTION-FLOW; ERROR-HANDLING | Agent UI (eVera) | Described |
| S4 | HTTP and WebSocket API | `vera/app.py` | COMPONENT-DESIGN S4; ERROR-HANDLING; SECURITY-ARCHITECTURE | Agent UI (eVera) | Described |
| S5 | Pipeline and routing | `vera/brain/graph.py`, `state.py`, `router.py`, `supervisor.py`, `language.py` | COMPONENT-DESIGN S5; DATA-FLOW; EXECUTION-FLOW | Agent/MCP cluster (eVera/eFlow) | Described |
| S6 | Agent framework and agents | `vera/brain/agents/` | COMPONENT-DESIGN S6; DATA-FLOW; ERROR-HANDLING | Agent/MCP cluster; register J10 (eFlow task runtime; eAI/eVera) | Described; placement gap |
| S7 | Multi-agent execution | `vera/brain/crew.py`, `orchestrator.py`, `workflow.py` | COMPONENT-DESIGN S7; DATA-FLOW; ERROR-HANDLING | Durable workflow cluster (eFlow, OD-9) | Described; placement gap |
| S8 | Plugins | `vera/brain/plugins.py`, `plugins/` | COMPONENT-DESIGN S8; SECURITY-ARCHITECTURE | Agent UI (eVera) | Described |
| S9 | Code-analysis tools | `vera/brain/tools/` | COMPONENT-DESIGN S9 | Agent UI (eVera) | Described |
| S10 | Providers | `vera/providers/` | COMPONENT-DESIGN S10; DATA-FLOW; ERROR-HANDLING; DEPENDENCY-GRAPH | eAI and eLLM (EC11); register V1018 (eAI/eFlow) | Described; placement gap |
| S11 | Operating mode | `vera/operating_mode.py` | COMPONENT-DESIGN S11; SECURITY-ARCHITECTURE | Agent UI (eVera); naming gap tracked in eVera#187 | Described |
| S12 | Safety | `vera/safety/` | COMPONENT-DESIGN S12; SECURITY-ARCHITECTURE | Local controls; policy authority is eSec (Z1) | Described |
| S13 | Access control and network zones | `vera/rbac.py`, `vera/network_zones.py` | COMPONENT-DESIGN S13; SECURITY-ARCHITECTURE | Local controls; identity is eSec (ADR-207 clause 8) | Described |
| S14 | Memory | `vera/memory/` | COMPONENT-DESIGN S14; DATA-FLOW | Context fabric cluster (eDB/eSec/eFlow); register AO03, J11 | Described; placement gap |
| S15 | Knowledge base | `vera/knowledge/` | COMPONENT-DESIGN S15; DATA-FLOW | Context fabric cluster | Described; placement gap |
| S16 | Emotional model | `vera/emotional/` | COMPONENT-DESIGN S16; DATA-FLOW | Agent UI (eVera) | Described |
| S17 | Event bus | `vera/events/` | COMPONENT-DESIGN S17; ERROR-HANDLING | In-process only (not `eos-eventd`) | Described |
| S18 | Proactive scheduler | `vera/scheduler.py` | COMPONENT-DESIGN S18; DATA-FLOW; EXECUTION-FLOW | Durable workflow cluster; register K08 notifications | Described; placement gap |
| S19 | Voice perception | `vera/perception/` | COMPONENT-DESIGN S19; EXECUTION-FLOW | Agent UI (eVera); audio routing is register V1010 (media adapter) | Described |
| S20 | Action | `vera/action/` | COMPONENT-DESIGN S20; ERROR-HANDLING | Agent UI (eVera) | Described |
| S21 | Messaging | `vera/messaging.py`, `vera/messaging/` | COMPONENT-DESIGN S21; DEPENDENCY-GRAPH | Enterprise cluster (eSyncBridge-Agents/eOffice); flow F26 | Described; placement gap |
| S22 | Monitoring | `vera/monitoring/` | COMPONENT-DESIGN S22; ERROR-HANDLING | Agent UI (eVera); observability cluster is eos/eObserve/eSec | Described |
| S23 | Utilities | `vera/utils/` | COMPONENT-DESIGN S23 | Agent UI (eVera) | Described |
| S24 | Web UI | `vera/static/` | COMPONENT-DESIGN S24; DEPENDENCY-GRAPH | Agent UI (eVera) | Described |
| S25 | Location helpers | `evera/location/`, `navigation/` | COMPONENT-DESIGN S25 | None (not used by the backend) | Described; gap |
| S26 | Desktop shell | `electron/` | COMPONENT-DESIGN S26; EXECUTION-FLOW; DEPENDENCY-GRAPH | Agent UI; outside every profile | Described; placement gap |
| S27 | VS Code extension | `vscode-extension/` | COMPONENT-DESIGN S27; DEPENDENCY-GRAPH | Agent UI; outside every profile | Described; placement gap |
| S28 | Browser extension | `extension/` | COMPONENT-DESIGN S28 | Agent UI; outside every profile | Described; placement gap |
| S29 | Mobile, automotive and wearable clients | `mobile/` | COMPONENT-DESIGN S29; DEPENDENCY-GRAPH; EXECUTION-FLOW | Agent UI; outside every profile | Described; placement gap |
| S30 | Container and hosted deployment | `Dockerfile`, `docker-compose*.yml`, `docker-entrypoint.sh`, `deploy/nginx/`, `Makefile`, `vercel.json` | COMPONENT-DESIGN S30; SYSTEM-OVERVIEW; DEPENDENCY-GRAPH; EXECUTION-FLOW | No zone or profile for a hosted instance | Described; placement gap |
| S31 | Desktop packaging and installers | `build_backend.py`, `vera.spec`, `deploy.py`, `setup.sh`, `install.sh`, `setup_vera.py`, `scripts/`, `generate_icons.py` | COMPONENT-DESIGN S31; EXECUTION-FLOW | Release path (stage 7, EI27) | Described |
| S32 | CI workflows and repository policy | `.github/`, `CODEOWNERS`, coverage files | COMPONENT-DESIGN S32; EXECUTION-FLOW; SECURITY-ARCHITECTURE | Allowlisted workflows (EI18) | Described |
| S33 | Test suites | `tests/` | COMPONENT-DESIGN S33; EXECUTION-FLOW; ERROR-HANDLING | Stage 5 verification (ADR-208, EI28) | Described |
| S34 | Archived tests | `tests_backup/` | COMPONENT-DESIGN S34; EXECUTION-FLOW | None | Described |
| S35 | Root verification scripts | `test_*.py`, `validate_e2e.py`, `verify.py`, `run_all_tests.py`, `audit.py` | COMPONENT-DESIGN S35; EXECUTION-FLOW | Stage 5 verification | Described |
| S36 | Documentation collection | `docs/`, `mkdocs.yml`, root guides, `llms*.txt` | COMPONENT-DESIGN S36; this README (reconciliation) | Register F12 eDocs (component docs) | Described |
| S37 | Engineering-agent scaffold | `.ai/`, `AGENTS.md`, `CLAUDE.md`, `ORCHESTRATION.md`, `MODES.md` and related | COMPONENT-DESIGN S37 | Z5 engineering agents (register V1034) | Described |
| S38 | Promotional media | `promo/` | COMPONENT-DESIGN S38 | None | Described; claims gap |

Vendored third-party code: three.js revision 162 at [`vera/static/lib/three.min.js`](../../vera/static/lib/three.min.js) (see [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#vendored-code)). Before this pass the set described 33 of these 38 subsystems in at least one file but gave none its own subsection; S9, S23, S36, S37 and S38, and the automotive, wearable and hosted-deployment parts of S29 and S30, were not described.

## Design-flow traceability

This table traces eVera to the organisation design flows (template rule 8): [component catalog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/component-catalog.md) clusters, [capability register](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/capability-register.md) entries, [flow matrix](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/flow-matrix.csv) flows (written "flow Fnn"; register IDs F01 to F12 are not used here), ecosystem diagrams and their nodes, [end-to-end flow](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md) stages, and contracts. The register names eVera only in J10; the other register rows below are the ones whose function eVera's code performs or whose acceptance applies to eVera through EC14 and EI14.

| Design item | Kind | eVera's role | Status | Evidence or reason |
| --- | --- | --- | --- | --- |
| Agent/MCP ("approved context/tool registry -> proposal"; home eVera/eFlow) | Catalog cluster | Implementation home with eFlow | Partial | Agent runtime exists ([`vera/brain/agents/base.py`](../../vera/brain/agents/base.py)); no approved tool registry, no proposal output and no MCP adapter (no MCP client or server under `vera/`; [`vera/safety/mcp_policy.py`](../../vera/safety/mcp_policy.py) is an unused gate) |
| Durable workflow (home eFlow) | Catalog cluster | Not the owner | Not applicable as owner; overlap | eVera has its own `WorkflowEngine`, `Crew`, `VeraOrchestrator` and `ProactiveScheduler` ([`vera/brain/workflow.py`](../../vera/brain/workflow.py), [`vera/scheduler.py`](../../vera/scheduler.py)); gap below |
| Context fabric (home eDB/eSec/eFlow) | Catalog cluster | Consumer (EC14) | Not implemented as consumer; overlap | Own memory and retrieval stores ([`vera/memory/vault.py`](../../vera/memory/vault.py), [`vera/knowledge/rag.py`](../../vera/knowledge/rag.py)); no eDB client; gap below |
| Enterprise (home eSyncBridge-Agents/eOffice) | Catalog cluster | Not the owner | Not applicable as owner; overlap | Slack, Discord, Telegram, WhatsApp, Jira and email integrations ([`vera/messaging.py`](../../vera/messaging.py), [`vera/brain/agents/jira_agent.py`](../../vera/brain/agents/jira_agent.py), [`vera/brain/agents/email_manager.py`](../../vera/brain/agents/email_manager.py)); gap below |
| Model management and accelerator worker (home eAI) | Catalog cluster | Consumer | Not implemented; parallel path | Direct LiteLLM calls ([`vera/providers/manager.py`](../../vera/providers/manager.py)); gap below |
| Operator UX (home gateway UI/eApps) | Catalog cluster | Not the owner | Not applicable | eVera's UI is the agent UI, not the operator console of `eos-apid` (AO06 gateway/eFlow) |
| Build/SDK/CI (home ebuild/.github/EoStudio) | Catalog cluster | Consumer | Partial | Only the `.github` reusable `linked-issue-policy.yml` is consumed ([`linked-issue.yml`](../../.github/workflows/linked-issue.yml)); eVera is not built through ebuild |
| J10 eAgent (owner "eFlow task runtime; eAI/eVera"; G9) | Register | Named co-owner | Partial | Agent lifecycle and per-tool permission check in process ([`vera/brain/agents/base.py`](../../vera/brain/agents/base.py), [`vera/safety/policy.py`](../../vera/safety/policy.py)); no versioned registry, budgets, cancellation or action reconciliation |
| AO01 versioned agent registry (eFlow/eAI) | Register | Producer of the EC14 agent manifest | Not implemented | `AGENT_REGISTRY` holds instances only ([`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py)); the register owner column omits eVera although EC14 names it a producer (gap below) |
| AO02 durable execution and uncertain outcomes (eFlow) | Register | Applies through EI14 | Not implemented | No durable task state; pending actions are held in process memory ([`vera/core.py`](../../vera/core.py) `store_pending_action`) |
| AO03 scoped memory and data rights (eDB/eSec) | Register | Applies to eVera's own stores | Not implemented | No tenant or purpose filter on [`vera/memory/`](../../vera/memory) or [`vera/knowledge/`](../../vera/knowledge) stores |
| AO04 inherited task budgets (eFlow/eAI) | Register | Applies through EI14 | Not implemented | Only `MAX_TOOL_LOOPS = 5` ([`vera/brain/agents/base.py`](../../vera/brain/agents/base.py)) |
| AO05 agent and worker isolation (eSec/platform) | Register | Applies through EI14 | Not implemented | One process, no unit manifest ([`vera/core.py`](../../vera/core.py)) |
| AO06 operator task and approval console (gateway/eFlow) | Register | Not the owner | Not applicable | Confirmation prompt is in chat only ([`vera/brain/graph.py`](../../vera/brain/graph.py) `confirmation_node`) |
| AO07 versioned MCP and external agent adapters (eFlow/eSyncBridge-Agents) | Register | Not the owner | Not applicable | No MCP adapter; policy text [`docs/mcp-tool-use-policy.md`](../mcp-tool-use-policy.md) |
| AO08 continuous controlled threat validation (eSec/EoSim) | Register | Subject of EC14 negative tests | Not implemented | No prompt-injection, escalation, replay or stale-context test in [`tests/`](../../tests) |
| V1003 default-deny flow matrix (eos-specs/eSec) | Register | Must deny flows F28 to F34 that apply to Z3 | Not implemented | No negative test file in the repository; see [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#forbidden-flows-to-deny) |
| V1010 audio capture, playback and routing (media adapter) | Register | Not the owner | Not applicable; overlap noted | Application-local audio ([`vera/perception/audio_stream.py`](../../vera/perception/audio_stream.py)); [`docs/hub-voice-split-scoping.md`](../hub-voice-split-scoping.md) calls eVera the voice-surface owner (gap below) |
| V1018 cloud model provider routing and fallback (eAI/eFlow) | Register | Not the owner | Implemented outside the owner | `ZONE_PROVIDER_POLICY`, `TASK_MODEL_ROUTING` ([`vera/providers/models.py`](../../vera/providers/models.py)); gap below |
| V1019 shared context quality and provenance (eDB/eFlow) | Register | Consumer | Not implemented | Recall returns text and scores without provenance ([`vera/memory/vault.py`](../../vera/memory/vault.py) `enrich`) |
| V1032 public claims and repository maturity truth (.github/public portals) | Register | Applies to eVera texts | Partial | Claim gaps in this set and in eVera#187 |
| V1034 engineering agents and release authority (EoStudio/.github/ebuild) | Register | Not the owner | Not applicable; relevant | Coding tools `GitPushTool`, `GitCreatePRTool` ([`vera/brain/agents/git_agent.py`](../../vera/brain/agents/git_agent.py)) and `CompleteWorkItemTool` ([`vera/brain/agents/work_pilot.py`](../../vera/brain/agents/work_pilot.py)) act on repositories, so flow F31 applies |
| I14 eWorkflow, K08 eNotify (eFlow; eFlow + eSyncBridge-Agents) | Register | Not the owner | Not applicable as owner; overlap | [`vera/brain/workflow.py`](../../vera/brain/workflow.py), `broadcast_notification` in [`vera/messaging.py`](../../vera/messaging.py) |
| flow F12 Z2 state/context -> Z3 agent | Flow matrix | Consumer | Not implemented | No eDB client in [`vera/memory/`](../../vera/memory) |
| flow F13 Z3 agent/MCP adapter -> Z2 workflowd (proposal) | Flow matrix | Producer | Not implemented | `agent_node` executes tools in process ([`vera/brain/graph.py`](../../vera/brain/graph.py)) |
| flow F14 and flow F15 (aid manager to model worker, observation back) | Flow matrix | Neither party | Not applicable; unplaced path | eVera calls model servers directly; no flow row covers a Z3 agent calling a model worker (gap below) |
| flow F17 authorized producer -> Z1 auditd | Flow matrix | Not a producer (Z3) | Not applicable | Local audit lists only ([`vera/rbac.py`](../../vera/rbac.py) `_audit`, [`vera/action/executor.py`](../../vera/action/executor.py)) |
| flow F26 Z3 enterprise connector -> Z2 workflowd | Flow matrix | Would apply to its connectors | Not implemented | Connectors call external services directly ([`vera/messaging.py`](../../vera/messaging.py)) |
| flow F28, F29, F30, F31, F33 (forbidden) | Flow matrix | Must deny | Not implemented as tested controls | Required controls listed in [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#forbidden-flows-to-deny); no EoS device, key, updater or signing code is present (`rg -i "mqtt\|eipc"` finds none under `vera/`) |
| flow F32 and flow F34 (forbidden) | Flow matrix | Not a party (Z6, MQTT) | Not applicable | No fleet or MQTT code under `vera/` |
| `diagrams/02-ownership-and-dependencies.mmd` node `AI` ("eAI, eLLM, eDB, eFlow, eVera") | Diagram | Member of the AI group | Partial | Edge `SPEC --> AI`: EC14 has no schema; edge `AI --> BUILD`: eVera is not built through ebuild ([`evera.yml`](../../.github/workflows/evera.yml)) |
| `diagrams/06-runtime.mmd` node `AGT` ("eVera or MCP optional scoped agent Z3") | Diagram | The node | Not implemented | Edges `CTX --> AGT` (flow F12) and `AGT --> WF` "proposal only" (flow F13) absent |
| `baseline/diagrams/01-system.mmd` node `A` ("Scoped agent Z3") | Diagram | The node | Not implemented | Same edges `E --> A`, `A --> W` |
| `baseline/diagrams/04-daemon-readiness.mmd` node `AG` ("Optional agent worker") | Diagram | The node | Not implemented | Depends on `W` (workflowd) and `C` (MCP adapter); no readiness or restart fields exist |
| `diagrams/00-end-to-end-flow.mmd` nodes `S5`, `S7`, `S9`, `S10`, `S12` | Diagram | Component owner in these stages | Partial | See stage rows below and [EXECUTION-FLOW.md](EXECUTION-FLOW.md#place-in-the-end-to-end-flow) |
| `diagrams/05-build-dag.mmd` | Diagram | No node | Not placed | The DAG has firmware, OS, model and hardware lanes only; eVera's wheel, container, installers and client packages have no node (gap below) |
| `diagrams/07-update-feedback.mmd` nodes `INC`, `ISSUE`, `TEST`, `APPROVE` | Diagram | Repository change loop | Partial | Issues, linked-issue policy and [`evera.yml`](../../.github/workflows/evera.yml); `STAGE`, `COMP`, `TRIAL` not applicable to a desktop or container application today |
| `diagrams/08-qualification-lanes.mmd` nodes `E0` and `E5` | Diagram | G0 truth (EI15, EI16), then G9 (EI14) | Not started | No EI14 evidence ([`docs/architecture/`](.) is the first G0 inventory) |
| `diagrams/04-hardware-authorization.mmd`, `09-storage-and-silicon.mmd`, `baseline/diagrams/02`, `03`, `05`, `06`, `07`, `08` | Diagram | No node | Not applicable | Hardware, storage, update, controller, engineering and gate diagrams place no responsibility on eVera |
| Stage 5 Verification | End-to-end stage | Component owner runs its own suites | Partial | `test` job in [`evera.yml`](../../.github/workflows/evera.yml); placeholder suites count as passes (EI28) |
| Stage 7 Release | End-to-end stage | Producing repository | Partial | `release` job in [`evera.yml`](../../.github/workflows/evera.yml); no tag-equals-version, checksums, SBOM or provenance (EI27) |
| Stage 9 Deploy | End-to-end stage | Optional `eos-agentd` unit | Not implemented | No unit manifest; EI14 |
| Stage 10 Operate | End-to-end stage | "Workflow and agents" row: propose typed requests within budgets and allowlists | Not implemented | No proposal interface; flows F13, F26, F28, F33 |
| Stage 12 Feedback and change | End-to-end stage | Repository issues | Partial | [`linked-issue.yml`](../../.github/workflows/linked-issue.yml), [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md) |
| Stages 1 to 4, 6, 8, 11 | End-to-end stage | None | Not applicable | Engineering planning, hardware, native build through ebuild, composition, factory and device update place no responsibility on eVera; stage 6 applies only when embeddedos-stack composes an optional agent profile |
| EC14 Agent and context | Contract | Producer (with eFlow, eDB, eSyncBridge-Agents) | Not implemented | Contract index `current_schema_ref` "none"; no manifest, budget or retrieval-policy file |
| EC17 Status/error | Contract | Producer ("all runtime components") | Not implemented | String and dictionary outcomes ([`vera/core.py`](../../vera/core.py), [`vera/brain/workflow.py`](../../vera/brain/workflow.py)) |
| EC11 Model bundle and task | Contract | Consumer when admitted ("gateway units") | Not implemented | Direct LiteLLM calls ([`vera/providers/manager.py`](../../vera/providers/manager.py)) |
| EC07 Component release | Contract | Producer ("each producer repository") | Not implemented | No component manifest in the `release` job (EI27) |
| EC06 Test receipt | Contract | Evidence producer for its own suites (EI28) | Not implemented | CI uploads coverage only ([`evera.yml`](../../.github/workflows/evera.yml)) |
| Repository-local HTTP, WebSocket and mobile protocols | Contract (local) | Producer | Not applicable | Consumed only by this repository's clients ([`vera/app.py`](../../vera/app.py), [`docs/mobile_protocol.md`](../mobile_protocol.md)); no contract-index row is needed while no other repository consumes them |

## Organisation ADRs

| ADR | Relation | Ratification status in this repository |
| --- | --- | --- |
| [ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) Keep C/I/O/A domains, seven trust zones and local control authority | Reference (ref), per the adoption map | Not started: there is no `decisions/` directory at cf9c673, so `decisions/RATIFY-ADR-207.md` does not exist. Repository consequence in ADR-207: "Z3 admission criteria in EI14". Clauses 2, 3, 8, 9 and 10 apply directly |
| [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) Separate draft, evidence, generation, signing and field authority | Not listed for eVera in the adoption map; cited because clause 8 (signing lanes in allowlisted workflows) and clause 9 (no autonomous agent invokes an irreversible operation) bind every repository | No record required |
| [ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md) Typed evidence per target, operation and artifact | Not listed for eVera in the adoption map; cited for its pass, fail and not-run rules and its maturity mapping | No record required |

## Contracts

| Contract | Role of eVera | Counterparts | Schema at cf9c673 |
| --- | --- | --- | --- |
| EC14 Agent and context | Producer (with eFlow, eDB and eSyncBridge-Agents); authority shared by eFlow, eVera, eDB and eSec | Consumers: eSec, gateway units | None. The contract index records `current_schema_ref` as "none", and this repository has no agent-manifest, task-budget or retrieval-policy artifact. Backlog refs: EI02, EI09, EI14, EI20 |
| EC17 Status/error | Producer as a runtime component, once admitted | eos, eIPC, gateway units, ebuild | None |
| EC07 Component release | Producer (each producer repository) | embeddedos-stack, ebuild | None in this repository (EI27) |
| EC11 Model bundle and task | Consumer, once admitted | eAI, eLLM | Not consumed; direct LiteLLM calls |

eVera consumes no organisation contract at cf9c673. The HTTP and WebSocket API in [`vera/app.py`](../../vera/app.py) and the mobile protocol in [`docs/mobile_protocol.md`](../mobile_protocol.md) are repository-local interfaces, not EC contracts.

## Backlog items owned

| Item | Title | Role | GitHub issue |
| --- | --- | --- | --- |
| EI14 | Optional agent/site/enterprise profile containment | Co-owner with eFlow, eSyncBridge-Agents and eSec (P2, gate G9) | [embeddedos-org/eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30) |
| EI27 | Component release-lane conformance | Co-owner (one of the listed producing repositories) | [embeddedos-org/.github#60](https://github.com/embeddedos-org/.github/issues/60) |
| EI28 | Typed results and not-run reporting in component repositories | Co-owner | [embeddedos-org/.github#61](https://github.com/embeddedos-org/.github/issues/61) |
| EI30 | Trust-zone and plane placement for unplaced components | Co-owner (operating-mode names) | [embeddedos-org/.github#62](https://github.com/embeddedos-org/.github/issues/62) |
| EI35 | Licence and version metadata consistency | Co-owner | [embeddedos-org/eOffice#142](https://github.com/embeddedos-org/eOffice/issues/142) |

Items this repository depends on but does not own: EI15 (private-advisory security track, [embeddedos-org/.github#56](https://github.com/embeddedos-org/.github/issues/56)), EI16 (claims and evidence cleanup, [embeddedos-org/.github#57](https://github.com/embeddedos-org/.github/issues/57)), EI18 (evidence store and CI hygiene, [embeddedos-org/.github#58](https://github.com/embeddedos-org/.github/issues/58)), EI09 (authenticated runtime events, model admission, context, [embeddedos-org/eSec#21](https://github.com/embeddedos-org/eSec/issues/21)) and EI20 (eAI model admission and decomposition, [embeddedos-org/eAI#199](https://github.com/embeddedos-org/eAI/issues/199)). EI14 depends on EI09 and EI10.

Organisation-side action from the adoption map that is not owned here: the `.github` canon check is to be changed to stop forbidding the name eVera (owned by `.github`).

## Repository-local ADRs

None. The repository has no `decisions/` or `docs/adr/` directory at cf9c673.

### In-repository design documents and local ADRs

Each design-level document in the repository, reconciled with this set (template rule 9). A conflict with an organisation ADR is a gap.

| Document | What it describes | Reconciliation |
| --- | --- | --- |
| [`docs/architecture.md`](../architecture.md) | Single-file layered architecture | **Superseded** by this set. It is also stale against the code: it says the graph has "7 nodes" and lists eight; it lists four tiers (Reflex to Strategist) while `ModelTier` has ten members; it names three providers while [`vera/providers/models.py`](../../vera/providers/models.py) has twelve. Tracked in eVera#187 |
| [`docs/diagrams.md`](../diagrams.md) (rendered by [`docs/generate_diagrams.py`](../generate_diagrams.py)) | Seven Mermaid diagrams of the same system | **Superseded** by the diagrams in this set; same eVera#187 item |
| [`docs/book/book.md`](../book/book.md) chapter 2 "Architecture" | Book-length product reference with an architecture chapter | **Superseded** for architecture; this set did not re-verify the book's agent and tool counts (claims follow ADR-208 clauses 6 and 8 and EI16) |
| [`docs/track1/on-device-system-service.md`](../track1/on-device-system-service.md) | "Design sketch": eVera as a resident service that starts at boot and drives hardware bridges through an MCP gateway | **Conflict** with ADR-207 clauses 2 and 3 and ADR-205 clause 9. Tracked in [eVera#186](https://github.com/embeddedos-org/eVera/issues/186) |
| [`docs/hub-voice-split-scoping.md`](../hub-voice-split-scoping.md) | Scoping note: eVera as owner of the smart-home voice surface; "Path A" voice command from eVera's brain to a capability-scoped action on a Matter device | **Conflict** with ADR-207 clause 2 (agents propose; workflow and eSec decide; no route from an agent to an actuator) and flows F13 and F28; the design also gives audio routing to the media adapter (V1010). Its section 1 inventory of the voice code agrees with [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#s19-voice-perception-veraperception). Gap below (tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187)) |
| [`docs/mcp-tool-use-policy.md`](../mcp-tool-use-policy.md) | Policy for MCP servers: credential isolation, server allowlist, pinned versions, approval on configuration change, untrusted MCP data | **Agrees** with ADR-207 Z3 rules and AO07 as a policy; only the server-configuration gate exists in code ([`vera/safety/mcp_policy.py`](../../vera/safety/mcp_policy.py)) |
| [`docs/scheduler-coverage-scoping.md`](../scheduler-coverage-scoping.md) | Test-coverage plan for `vera/scheduler.py` | **Agrees** (its file-based-state description matches [DATA-FLOW.md](DATA-FLOW.md#persistence)) |
| [`docs/security.md`](../security.md) | Application security controls | **Agrees** in scope; [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) links it and does not assess it |
| [`docs/api_reference.md`](../api_reference.md), [`docs/mobile_protocol.md`](../mobile_protocol.md), [`docs/configuration.md`](../configuration.md), [`docs/agents.md`](../agents.md) | Interface and configuration references | **Agree** at the level of route families, protocol and settings classes used in this set; not re-verified line by line |
| [`DEPLOYMENT.md`](../../DEPLOYMENT.md) | Guide for running the container stack behind nginx with certificates on a self-managed server | **Agrees** with S30 at the level of the compose, nginx and certbot configuration; it describes a deployment outside every EoS profile (placement gap below), and its title "Production Deployment Guide" uses a maturity word the audited level (Alpha) does not support (gap below) |
| [`DISTRIBUTION.md`](../../DISTRIBUTION.md) | Release distribution guide for desktop and mobile installers | **Stale**: it describes v0.8.0 installers with download links under `github.com/srpatcha/eVera`, while the current version source says 3.0.1 ([`pyproject.toml`](../../pyproject.toml)) and the repository README states that no installer binaries are attached to v2.x or v3.x releases (gap below) |
| [`ORCHESTRATION.md`](../../ORCHESTRATION.md), [`MODES.md`](../../MODES.md), [`.ai/architect.md`](../../.ai/architect.md) and the other `.ai/` role files | Process for engineering agents working on the repository | **Agree**; they concern Z5 engineering agents (V1034), not the runtime architecture |

## How to keep the set current

1. When a change touches an entry point, a subsystem listed in the coverage table, a dependency manifest or `.github/workflows/`, update the affected file in the same pull request.
2. A new top-level directory or package needs a row in the coverage table and a subsection in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md).
3. Re-verify every cited path and update the "Last verified against" line to the new commit.
4. Keep current state and target state apart; cite ADR, EC, EI or OD IDs for target state; keep the design-flow traceability table in step with the organisation design.
5. Add each new gap to the file's Gaps table with its tracking item or issue, or "untracked".
6. Never record a security weakness in these files (see [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md)).
7. Lint with `npx -y markdownlint-cli2 "docs/architecture/*.md"` using the organisation configuration.

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Adoption issue: <https://github.com/embeddedos-org/eVera/issues/185>
- Backlog issues: EI14 <https://github.com/embeddedos-org/eFlow/issues/30>, EI27 <https://github.com/embeddedos-org/.github/issues/60>, EI28 <https://github.com/embeddedos-org/.github/issues/61>, EI30 <https://github.com/embeddedos-org/.github/issues/62>, EI35 <https://github.com/embeddedos-org/eOffice/issues/142>

## Gap tracking

The gaps in this set that no existing backlog item covered are tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) (one checklist; P1 gaps have their own linked issues). Organisation-level gaps found in the same pass became backlog items EI27 to EI35 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml). Gaps found in the second pass (2026-12-16, design-flow traceability) are in the "Second pass" section of [eVera#187](https://github.com/embeddedos-org/eVera/issues/187); those whose fix belongs in the organisation design are tracked there by EI36 to EI40 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml) or by open decisions OD-13 to OD-16 ([open decisions](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/open-decisions.md)).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No ADR directory and no ADR-207 reference record | No `decisions/` or `docs/adr/` at cf9c673; ADR-207 ratification table expects `decisions/RATIFY-ADR-207.md` (ref) | [eVera#185](https://github.com/embeddedos-org/eVera/issues/185) |
| Self-declared maturity "Beta" differs from audited Alpha | [`README.md`](../../README.md) "Status"; [`pyproject.toml`](../../pyproject.toml) classifier; ADR-208 clause 4 maps Beta to signed releases and simulation or hardware receipts | EI16 |
| EC14 has no artifact in this repository | Contract index row EC14, `current_schema_ref` "none"; no manifest or schema file under the repository | EI14 |
| Older architecture text overlaps this set | [`docs/architecture.md`](../architecture.md) and [`docs/diagrams.md`](../diagrams.md); reconciliation table above | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Role boundary between eVera and eFlow is not defined: eVera holds an agent runtime, workflow engine, crews, scheduler and connectors whose design homes are eFlow and eSyncBridge-Agents | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) S6, S7, S18, S21; ADR-207 clauses 3 and 4; register J10, I14, AO01, AO02, K08; catalog "Durable workflow", "Agent/MCP", "Enterprise" | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| eVera's memory and retrieval stores have no place in the context-fabric design | S14, S15; catalog "Context fabric"; register AO03, J11, V1019; flow F12; EC14 | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| eVera's model-provider routing is a parallel path to eAI and eLLM with no flow-matrix row | S10; ADR-207 clause 3; EC11; register V1018; flows F14 and F15 cover only the aid manager; EI20 does not list eVera | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Register owner columns for AO01 to AO07 omit eVera although EC14 and the catalog make eVera a producer | Capability register AO01 (eFlow/eAI), AO04 (eFlow/eAI), AO07 (eFlow/eSyncBridge-Agents); contract index EC14 producer list; catalog "Agent/MCP" home eVera/eFlow | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Hub voice-split scoping note conflicts with ADR-207 clause 2 | [`docs/hub-voice-split-scoping.md`](../hub-voice-split-scoping.md) section 3 "Path A"; ADR-207 clause 2; flows F13 and F28 | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| No flow-matrix row for an optional agent acting on third-party home-automation or messaging services outside EoS | [`vera/brain/agents/home_controller.py`](../../vera/brain/agents/home_controller.py) (Home Assistant REST API via `VERA_HA_URL`), [`vera/messaging.py`](../../vera/messaging.py); flow matrix rows F13 and F26 cover only proposals to `workflowd`; stage 10 "Do not" row | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| eVera's deployment surfaces outside the gateway profile have no zone, profile or build-DAG placement | Hosted configuration [`deploy/nginx/conf.d/evera.conf`](../../deploy/nginx/conf.d/evera.conf), [`docker-compose.prod.yml`](../../docker-compose.prod.yml); clients [`electron/`](../../electron), [`vscode-extension/`](../../vscode-extension), [`extension/`](../../extension), [`mobile/`](../../mobile) (Android Automotive, Wear OS, CarPlay); `diagrams/05-build-dag.mmd` has no node; EI30 lists only eVera's operating-mode names | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Deployment and distribution guides do not match the audited maturity or the current release | [`DEPLOYMENT.md`](../../DEPLOYMENT.md) title "Production Deployment Guide"; [`DISTRIBUTION.md`](../../DISTRIBUTION.md) v0.8.0 installer links under `github.com/srpatcha/eVera`; [`pyproject.toml`](../../pyproject.toml) version 3.0.1; ADR-208 clause 6; related EI16 | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
