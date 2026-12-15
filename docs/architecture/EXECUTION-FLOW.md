# eVera: Execution flow

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Entry points

| Entry point | Defined in | What starts |
| --- | --- | --- |
| `python main.py --mode text` (default) | [`main.py`](../../main.py) `text_loop` | `VeraBrain`, then a stdin and stdout loop |
| `python main.py --mode cli` | [`main.py`](../../main.py) `voice_loop` | Microphone, VAD, STT, wake word, brain, TTS (needs the `voice` extra) |
| `python main.py --mode server` | [`main.py`](../../main.py) `start_server` | `create_app(VeraBrain())` served by uvicorn on `--host` and `--port` (defaults from `ServerSettings` in [`config.py`](../../config.py)); opens a browser unless running under Electron or as a frozen executable |
| `--mode both`, `--mode all` | [`main.py`](../../main.py) `run_both`, `run_all` | Voice loop and server; plus a CLI text loop for `all` |
| Console script `vera` | [`pyproject.toml`](../../pyproject.toml) `main:main` | Same as `main.py` (installability not verified, see [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md#gaps)) |
| Container | [`Dockerfile`](../../Dockerfile) `ENTRYPOINT` tini plus [`docker-entrypoint.sh`](../../docker-entrypoint.sh) (`server`, `text`, `cli`, `both`, `test`, `benchmark`, `shell`, `migrate`) | Default command `server`; container health check on `/health` |
| Desktop | [`electron/main.js`](../../electron/main.js) | Spawns the backend (`vera-server` executable or Python) as a child process and loads the web UI |
| Library | [`vera/core.py`](../../vera/core.py) `VeraBrain().process(...)` | One pipeline run per call |

## Main sequence diagrams

### Server request (`POST /chat`)

Route in [`vera/app.py`](../../vera/app.py); pipeline in [`vera/core.py`](../../vera/core.py) and [`vera/brain/graph.py`](../../vera/brain/graph.py).

```mermaid
sequenceDiagram
  participant C as Client
  participant MW as Middleware (metrics, network zone)
  participant API as FastAPI /chat
  participant B as VeraBrain
  participant G as LangGraph pipeline
  participant P as ProviderManager
  participant M as Model server
  C->>MW: HTTP request
  MW->>API: request within zone policy
  API->>B: process(transcript, session_id)
  B->>G: ainvoke(initial_state)
  G->>G: enrich_memory, classify, safety_check
  alt tier 0
    G->>G: tier0_handler (no LLM)
  else allowed
    G->>P: complete(messages, tier, tools)
    P->>M: LiteLLM call (fallback across models)
    M-->>P: completion or error
    P-->>G: CompletionResult
  else needs confirmation
    G->>B: store_pending_action(session_id)
  end
  G->>G: store_memory, synthesize
  G-->>B: final state
  B-->>API: VeraResponse
  API-->>C: ChatResponse
```

### Startup and shutdown

`VeraBrain.__init__` creates the data directories and all subsystems once per process (singleton). `start()` starts the event bus, the proactive scheduler and the vision monitor; `stop()` stops them in reverse order and saves memory ([`vera/core.py`](../../vera/core.py)).

```mermaid
sequenceDiagram
  participant Main as main.py
  participant B as VeraBrain
  participant EB as EventBus
  participant S as ProactiveScheduler
  participant V as VisionMonitor
  Main->>B: VeraBrain() (singleton init, build graph)
  Main->>B: start()
  B->>EB: start()
  B->>S: start()
  B->>V: start()
  Note over Main,B: run mode loop or uvicorn server
  Main->>B: stop()
  B->>V: stop()
  B->>S: stop()
  B->>EB: stop()
  B->>B: memory_vault.save_all()
```

### Confirmation

When the policy decision is "confirm", the pipeline stores a pending action for the session and asks the user. A later confirmation received by the `/ws` WebSocket handler in [`vera/app.py`](../../vera/app.py) calls `VeraBrain.confirm_action(session_id)`, which replays the stored transcript through `process()` ([`vera/core.py`](../../vera/core.py)).

## Build, test and release flow

All CI/CD for the backend and clients is in [`.github/workflows/evera.yml`](../../.github/workflows/evera.yml); [`.github/workflows/linked-issue.yml`](../../.github/workflows/linked-issue.yml) runs the organisation linked-issue policy on pull requests. Neither file name is in the organisation workflow allowlist (`ci.yml`, `pr-policy.yml`, `codeql.yml`, `scorecard.yml`, `scheduled.yml`, `release.yml`, `docs.yml`), and neither calls the reusable workflow guard or approval gate. Open issue [eVera#183](https://github.com/embeddedos-org/eVera/issues/183) tracks the consolidation.

```mermaid
flowchart TB
  trig["push master or develop, PR to master, nightly 02:00 UTC, dispatch, v* tag"] --> test["test: matrix Python 3.11 and 3.12 on Ubuntu, macOS, Windows"]
  test --> lint["ruff and mypy (continue-on-error)"]
  test --> unit["pytest tests/unit with coverage"]
  test --> func["pytest tests/functional"]
  test --> cov["Codecov upload (continue-on-error)"]
  test -->|"v* tag only"| builds["build-windows, build-macos, build-linux, build-android, build-ios, build-vscode"]
  builds --> rel["release: download artifacts, changelog, GitHub Release (runs with always())"]
```

| Lane | Trigger | Jobs | Evidence |
| --- | --- | --- | --- |
| Test | Every trigger except a dispatch with `skip_tests=true` | Lint (non-blocking), type check (non-blocking), unit tests with coverage, functional tests | Coverage gate `fail_under = 10` from [`.coveragerc`](../../.coveragerc) applies because it shadows the `fail_under = 45` in [`pyproject.toml`](../../pyproject.toml) (open issue [eVera#60](https://github.com/embeddedos-org/eVera/issues/60)) |
| Desktop, mobile, IDE builds | `v*` tags, after `test` did not fail | PyInstaller plus electron-builder; Gradle; Xcode archive; `vsce` package | Uploaded artifacts; some build steps end in `\|\| true`, and the iOS job uploads an empty placeholder when no archive exists |
| Release | `v*` tags, `always()` | `softprops/action-gh-release@v2` attaches downloaded artifacts | GitHub Release; no checksum, SBOM, provenance or signature step |

Tests not run by CI: `tests/performance/`, `tests/simulation/`, the files directly under `tests/` (for example [`tests/test_mcp_tool_use_policy.py`](../../tests/test_mcp_tool_use_policy.py) and [`tests/test_privacy_guard.py`](../../tests/test_privacy_guard.py)), the root-level scripts ([`test_api_e2e.py`](../../test_api_e2e.py), [`test_features.py`](../../test_features.py), [`test_zones_e2e.py`](../../test_zones_e2e.py)) and the 51 files in [`tests_backup/`](../../tests_backup). The most recent push and scheduled runs for cf9c673 concluded "success" on GitHub Actions; that result covers only the test lane.

Releases: tags up to `v3.0.1` exist (newest by version); [`README.md`](../../README.md) states that the release marked Latest is `v2.3.0` and that no installer binaries are attached to v2.x or v3.x releases. Version strings disagree inside the repository: `3.0.1` in [`pyproject.toml`](../../pyproject.toml), [`electron/package.json`](../../electron/package.json) and [`mobile/package.json`](../../mobile/package.json); `1.0.0` in [`vera/__init__.py`](../../vera/__init__.py) (reported by `get_status()` in [`vera/core.py`](../../vera/core.py)); a "v0.6.0" banner in [`main.py`](../../main.py); "v0.5.1" in [`build_backend.py`](../../build_backend.py).

## Place in the end-to-end flow

| Stage | What the flow says about eVera | Current state |
| --- | --- | --- |
| Stage 5 Verification | Component owners run their own suites; required jobs run without `continue-on-error` and without masking a failing command (EI18) | Test lane exists in `evera.yml`; lint and type-check steps are non-blocking |
| Stage 7 Release | Each producing repository releases through one tag-triggered `release.yml` with tag-equals-version check, dry run, checksums, SBOM and provenance | Release job lives in `evera.yml`; no tag-equals-version check or supply-chain records |
| Stage 9 Deploy | Optional agent unit `eos-agentd` / eVera added only when qualified; G9 gate: EI14; EC14 for optional profiles only; "its packaging and test coverage need work before it can enter a profile (EI14)" | Not in any profile |
| Stage 10 Operate | Owning repository for the optional agent UI; workflow and agents (Z3) "propose typed requests within budgets and allowlists" and must not "reach HAL or actuators; enlarge delegated authority; sign or program" (flows F13, F26, F28, F33) | Runs as a standalone application; no proposal interface |

## Current state

eVera runs as one long-lived Python process started by a CLI, a container entrypoint or the Electron shell. Each request passes through a fixed eight-node pipeline. CI runs the unit and functional test suites on six platform combinations and builds client artifacts on tags.

## Target state (v10.2.1)

- Lanes move into the allowlisted files (`ci.yml`, `release.yml`, `scheduled.yml` and others), with the reusable workflow guard and approval gate (EI18, [eVera#183](https://github.com/embeddedos-org/eVera/issues/183)).
- Required jobs have no `continue-on-error` and no `|| true`; a missing artifact is a failure, never a placeholder (ADR-208 clauses 3 and 5).
- One tag-triggered release path with tag-equals-version, checksums, SBOM and provenance; signing only in `release.yml` and never in pull-request runs (end-to-end stage 7; ADR-205 clause 8).
- As an `eos-agentd` unit in an optional profile, eVera has readiness and restart fields in `gateway.units[]` and boundary tests for EI14 (stage 9; `architecture.md` §5.1).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Workflow files outside the organisation allowlist; no guard or approval gate | [`.github/workflows/evera.yml`](../../.github/workflows/evera.yml), [`.github/workflows/linked-issue.yml`](../../.github/workflows/linked-issue.yml) | [eVera#183](https://github.com/embeddedos-org/eVera/issues/183) |
| Non-blocking or masked steps and a placeholder artifact | `continue-on-error: true` on ruff, mypy and Codecov; `\|\| true` on Gradle, `pod install` and Xcode steps; iOS placeholder zip in [`evera.yml`](../../.github/workflows/evera.yml); ADR-208 clauses 3 and 5 | EI18 |
| Release path lacks tag-equals-version check, checksums, SBOM and provenance | `release` job in [`evera.yml`](../../.github/workflows/evera.yml); end-to-end stage 7 evidence lane | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Several test suites are not run by CI | `evera.yml` runs only `tests/unit/` and `tests/functional/`; see the list above | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Coverage gate is shadowed and low | [`.coveragerc`](../../.coveragerc) `fail_under = 10` versus [`pyproject.toml`](../../pyproject.toml) `fail_under = 45` | [eVera#60](https://github.com/embeddedos-org/eVera/issues/60) |
| Version strings disagree | `pyproject.toml` 3.0.1; `vera/__init__.py` 1.0.0; `main.py` banner v0.6.0; `build_backend.py` v0.5.1 | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
