# eVera: Architecture document set

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory is the architecture document set for eVera, written to the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns eVera the **full set**: all eight files, written from the repository's own code. The adoption map names no section of `architecture.md` that seeds this repository, so the target-state text comes from ADR-207, contract EC14, backlog item EI14 and the ownership, layer and trust-zone tables of [architecture.md](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md).

## Role in the ecosystem

eVera is the **optional local-first agent user interface** on runtime layer **L8** (agentic workflows), in operational domain I (intelligence) and trust zone **Z3** (model workers, apps, agents and parsers). The adoption map row reads "Optional local-first agent user interface (L8); active (decision of 2026-12-15)". The open-decisions register lists the eVera status as already decided: "Active; the optional local-first agent user interface at L8, under normal profile and security rules" (user decision, 2026-12-15).

| Field | Value (target, from `architecture.md` ownership table) |
| --- | --- |
| Authoritative responsibility | Optional local-first agent UI (L8), Z3 |
| Explicitly not owned | Release or device signing authority, direct device access |
| Current state recorded by the design | Active; the `.github` canon check will stop forbidding the name; "Wheel builds but cannot be imported"; excluded from deployable profiles until the EI14 Z3 criteria pass |
| Gateway unit | `eos-agentd` / eVera (optional), zone Z3, status "eVera exists; not admitted", backlog EI14 |

What the repository holds today (details in [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md)):

- a Python 3.11+ backend: entry point [`main.py`](../../main.py), settings [`config.py`](../../config.py), FastAPI application [`vera/app.py`](../../vera/app.py), the `VeraBrain` orchestrator [`vera/core.py`](../../vera/core.py) and a LangGraph pipeline [`vera/brain/graph.py`](../../vera/brain/graph.py);
- 41 default agents registered in [`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py), plus plugins from [`plugins/`](../../plugins);
- a provider layer over LiteLLM with 159 model entries for 12 providers ([`vera/providers/models.py`](../../vera/providers/models.py));
- clients: web UI [`vera/static/`](../../vera/static), Electron [`electron/`](../../electron), VS Code extension [`vscode-extension/`](../../vscode-extension), browser extension [`extension/`](../../extension) and an incomplete React Native app [`mobile/`](../../mobile);
- one CI workflow [`.github/workflows/evera.yml`](../../.github/workflows/evera.yml) and a linked-issue policy workflow [`.github/workflows/linked-issue.yml`](../../.github/workflows/linked-issue.yml).

The repository README states that `eos-agentd` integration "is a design target; this repository does not contain `eos-agentd` code" ([`README.md`](../../README.md), section "Where it fits in EoS").

```mermaid
flowchart LR
  user["User (voice, text, web, IDE, browser)"] --> evera["eVera (L8, Z3, optional)"]
  evera --> llm["Local LLM servers (Ollama, LM Studio, Jan, llama.cpp)"]
  evera -. "WWW mode only" .-> cloud["Cloud LLM providers via LiteLLM"]
  evera -. "target: proposal only (EC14, EI14)" .-> wf["Durable workflow Z2 (eFlow or new owner, OD-9)"]
  wf -. "target" .-> sec["eSec policy Z1 (target)"]
  ctx["eDB governed context (target)"] -. "target (EC14)" .-> evera
```

## Audited maturity

**Alpha** (Phase 1 audit, 2026-12-15, as printed in the adoption map). The adoption map prints no audit IDs for eVera. The repository's own labels differ: the README says "Beta / experimental. Not production-ready." ([`README.md`](../../README.md), section "Status") and `pyproject.toml` carries the classifier `Development Status :: 4 - Beta` ([`pyproject.toml`](../../pyproject.toml)). This document uses the audited level; the difference is recorded as a gap below.

## Document index

| File | Content |
| --- | --- |
| [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) | Purpose, scope, context, build and deployment targets |
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | Components, public interfaces, extension points |
| [DATA-FLOW.md](DATA-FLOW.md) | Request pipeline, memory and knowledge, persistence, provenance |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Python, Node and container dependencies, pins, licences, organisation links |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | Run modes, request sequence, CI and release flow, end-to-end stages |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | Error model, fallbacks, pass, fail and not-run semantics, logging |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, trust boundaries, controls present and required |

## Organisation ADRs

| ADR | Relation | Ratification status in this repository |
| --- | --- | --- |
| [ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) Keep C/I/O/A domains, seven trust zones and local control authority | Reference (ref), per the adoption map | Not started: there is no `decisions/` directory at cf9c673, so `decisions/RATIFY-ADR-207.md` does not exist. Repository consequence in ADR-207: "Z3 admission criteria in EI14". Clause 9 applies directly: eVera enters a profile under the same profile and security rules as every component |
| [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) Separate draft, evidence, generation, signing and field authority | Not listed for eVera in the adoption map; cited here because clause 8 (signing lanes in allowlisted workflows) and clause 9 (no autonomous agent invokes an irreversible operation) bind every repository | No record required |
| [ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md) Typed evidence per target, operation and artifact | Not listed for eVera in the adoption map; cited for its pass, fail and not-run rules and its maturity mapping | No record required |

## Contracts

| Contract | Role of eVera | Counterparts | Schema at cf9c673 |
| --- | --- | --- | --- |
| EC14 Agent and context | Producer (with eFlow and eDB); authority shared by eFlow, eVera, eDB and eSec | Consumers: eSec, gateway units | None. The contract index records `current_schema_ref` as "none", and this repository has no agent-manifest, task-budget or retrieval-policy artifact. Backlog refs: EI02, EI09, EI14, EI20 |

eVera consumes no organisation contract at cf9c673. The HTTP and WebSocket API in [`vera/app.py`](../../vera/app.py) and the mobile protocol in [`docs/mobile_protocol.md`](../mobile_protocol.md) are repository-local interfaces, not EC contracts.

## Backlog items owned

| Item | Title | Role | GitHub issue |
| --- | --- | --- | --- |
| EI14 | Optional agent/site/enterprise profile containment | Co-owner with eFlow, eSyncBridge-Agents and eSec (P2, gate G9) | [embeddedos-org/eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30) |

Items this repository depends on but does not own: EI15 (private-advisory security track, [embeddedos-org/.github#56](https://github.com/embeddedos-org/.github/issues/56)), EI16 (claims and evidence cleanup, [embeddedos-org/.github#57](https://github.com/embeddedos-org/.github/issues/57)), EI18 (evidence store and CI hygiene, [embeddedos-org/.github#58](https://github.com/embeddedos-org/.github/issues/58)) and EI09 (authenticated runtime events, model admission, context, [embeddedos-org/eSec#21](https://github.com/embeddedos-org/eSec/issues/21)). EI14 depends on EI09 and EI10.

Organisation-side action from the adoption map that is not owned here: the `.github` canon check is to be changed to stop forbidding the name eVera (owned by `.github`).

## Repository-local ADRs

None. The repository has no `decisions/` or `docs/adr/` directory at cf9c673. Related design notes that are not ADRs: [`docs/mcp-tool-use-policy.md`](../mcp-tool-use-policy.md), [`docs/track1/on-device-system-service.md`](../track1/on-device-system-service.md) (labelled "Design sketch"), [`docs/hub-voice-split-scoping.md`](../hub-voice-split-scoping.md) and [`docs/scheduler-coverage-scoping.md`](../scheduler-coverage-scoping.md). The older single-file description [`docs/architecture.md`](../architecture.md) and [`docs/diagrams.md`](../diagrams.md) remain in place.

## How to keep the set current

1. When a change touches an entry point, a component listed in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md), a dependency manifest or `.github/workflows/`, update the affected file in the same pull request.
2. Re-verify every cited path and update the "Last verified against" line to the new commit.
3. Keep current state and target state apart; cite ADR, EC, EI or OD IDs for target state.
4. Add each new gap to the file's Gaps table with its tracking item or issue, or "untracked".
5. Never record a security weakness in these files (see [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md)).
6. Lint with `npx -y markdownlint-cli2 "docs/architecture/*.md"` using the organisation configuration.

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Adoption issue: <https://github.com/embeddedos-org/eVera/issues/185>
- Backlog issues: EI14 <https://github.com/embeddedos-org/eFlow/issues/30>

## Gap tracking

The gaps in this set that no existing backlog item covered are tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) (one checklist; P1 gaps have their own linked issues). Organisation-level gaps found in the same pass became backlog items EI27 to EI35 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No ADR directory and no ADR-207 reference record | No `decisions/` or `docs/adr/` at cf9c673; ADR-207 ratification table expects `decisions/RATIFY-ADR-207.md` (ref) | [eVera#185](https://github.com/embeddedos-org/eVera/issues/185) |
| Self-declared maturity "Beta" differs from audited Alpha | [`README.md`](../../README.md) "Status"; [`pyproject.toml`](../../pyproject.toml) classifier; ADR-208 clause 4 maps Beta to signed releases and simulation or hardware receipts | EI16 |
| EC14 has no artifact in this repository | Contract index row EC14, `current_schema_ref` "none"; no manifest or schema file under the repository | EI14 |
| Older architecture text overlaps this set | [`docs/architecture.md`](../architecture.md) and [`docs/diagrams.md`](../diagrams.md) describe the same system without current-state and target-state separation | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
