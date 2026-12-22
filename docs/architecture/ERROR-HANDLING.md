# eVera: Error handling

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Error model and codes

eVera uses Python exceptions internally and converts them to user-facing responses at three boundaries. There is no repository-wide error-code enumeration and no use of the organisation status and error contract EC17.

| Boundary | Behaviour | Defined in |
| --- | --- | --- |
| Pipeline | `VeraBrain.process()` catches any exception from the graph, logs it and returns a `VeraResponse` with `agent="system"`, `mood="error"` and an `error` entry in metadata; `confirm_action()` does the same for replays | [`vera/core.py`](../../vera/core.py) |
| HTTP API | `HTTPException` with 400 (missing multipart body, file, query or `path`; unsupported diagram format; unknown code action), 403 (request refused by a route's own check), 404 (document, directory or file not found), 413 (upload over 50 MB), 500 (`mmdc` failure; code-analysis exceptions), 504 (diagram export over 30 s); `network_zone_middleware` answers 403 when the caller's zone is disabled and returns the response of `check_zone_access` when access is refused | [`vera/app.py`](../../vera/app.py), [`vera/network_zones.py`](../../vera/network_zones.py) |
| Policy | `PolicyAction.DENY` produces a refusal message and skips the agent; `CONFIRM` routes to the confirmation node | [`vera/safety/policy.py`](../../vera/safety/policy.py), [`vera/brain/graph.py`](../../vera/brain/graph.py) |
| Tool results | Tools return dictionaries with a `status` key (for example `{"status": "error", "message": ...}` from the executor) | [`vera/action/executor.py`](../../vera/action/executor.py), [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py) |
| Workflows | Each step gets `status` `pending`, `running`, `completed` or `failed` with an error string; the run result includes `steps_completed` and `steps_failed` | [`vera/brain/workflow.py`](../../vera/brain/workflow.py) |

```mermaid
flowchart TB
  req["Request"] --> pipe["LangGraph pipeline"]
  pipe -->|"exception"| sys["VeraResponse agent=system, mood=error"]
  pipe --> agent["Agent.run"]
  agent -->|"LLM failure"| offline["respond_offline (metadata offline_mode)"]
  agent --> pm["ProviderManager.complete"]
  pm -->|"no model for tier"| esc["try another ModelTier"]
  pm -->|"model error"| nxt["try next model, record LLM error metric"]
  nxt -->|"all failed"| rt["RuntimeError: All models failed"]
  rt --> offline
  pipe -->|"agent not in mode"| blocked["offline message from ModeManager"]
  pipe -->|"agent not found"| comp["fallback to companion agent"]
```

## Timeouts and retries

| Mechanism | Value | Where |
| --- | --- | --- |
| Process self-recovery | Up to 10 attempts; delay starts at 5 s and doubles to at most 60 s; exit code 1 after the last attempt | [`main.py`](../../main.py) `main` |
| Model fallback | Falls back to another `ModelTier` when a tier has no available model, then tries each candidate model in order; each failure is recorded with `record_llm_call(error=True)` | [`vera/providers/manager.py`](../../vera/providers/manager.py) `complete` |
| Intent classification | Local LLM (accepted at confidence 0.6 or more), then cloud LLM, then keyword rules; parse failures give `companion`/`chat` at confidence 0.3 | [`vera/brain/router.py`](../../vera/brain/router.py) `TierRouter.classify` |
| Embedding service probe | 3 s for the Ollama tag list; 10 s per embedding request; falls back to TF-IDF | [`vera/memory/embedder.py`](../../vera/memory/embedder.py) |
| Desktop backend start | Health poll of `/health` every 1 s (`HEALTH_CHECK_INTERVAL`), 2 s per request, gives up after 120 s (`HEALTH_CHECK_TIMEOUT`) | [`electron/main.js`](../../electron/main.js) `waitForBackend` |
| Diagram export | `mmdc` subprocess with a 30 s timeout, mapped to HTTP 504 | [`vera/app.py`](../../vera/app.py) `/diagrams/export` |
| GUI dialogs | One tkinter window at a time; 5 s to acquire the lock, 300 s per dialog (`_GUI_TIMEOUT`) | [`vera/utils/gui_runner.py`](../../vera/utils/gui_runner.py) |
| Model availability probes | HTTP timeouts of 2 s and 3 s | [`vera/providers/virtual_router.py`](../../vera/providers/virtual_router.py) |
| Agent tool loop | At most `MAX_TOOL_LOOPS = 5` model and tool rounds per agent run | [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py) |
| Script tool | 30 s default; on timeout returns `status: error` | [`vera/action/executor.py`](../../vera/action/executor.py) |
| Event bus dispatch | Queue poll every 0.1 s; callback exceptions are logged and do not stop dispatch | [`vera/events/bus.py`](../../vera/events/bus.py) |
| Agent status stream | 5 s queue wait in the SSE stream | [`vera/app.py`](../../vera/app.py) |
| Container health | `HEALTHCHECK` every 30 s, 10 s timeout, 3 retries, on `/health` | [`Dockerfile`](../../Dockerfile) |

Retries of side-effecting actions are not automatic, with one explicit path: a confirmed pending action is replayed through the full pipeline by `confirm_action()` ([`vera/core.py`](../../vera/core.py)).

## Pass, fail and not run

ADR-208 clause 3: an unexpected timeout, missing tool, skipped, stale, incomplete or inconclusive result is never a pass, and a stub is never a pass. How eVera's outcomes compare:

| Place | Current behaviour | ADR-208 reading |
| --- | --- | --- |
| Agent LLM failure | Falls back to a canned offline response and marks `offline_mode` in metadata ([`vera/brain/agents/base.py`](../../vera/brain/agents/base.py)) | Visible in metadata; the response itself is a fallback, not a model result |
| Workflow run | Returns `"status": "success"` together with `steps_failed`, whatever the step outcomes ([`vera/brain/workflow.py`](../../vera/brain/workflow.py)); open issue [eVera#143](https://github.com/embeddedos-org/eVera/issues/143) covers the related step-completion bookkeeping | A run with failed steps must not be reported as success |
| Conditional workflow jump | Raises `NotImplementedError`, recorded as a failed step ([`vera/brain/workflow.py`](../../vera/brain/workflow.py)) | Correctly a failure |
| CI lint and type check | `continue-on-error: true` ([`evera.yml`](../../.github/workflows/evera.yml)) | Advisory, not required; acceptable only if labelled advisory |
| CI mobile builds | Gradle, `pod install` and Xcode steps end in `\|\| true`; the iOS job uploads an empty placeholder zip when no archive exists ([`evera.yml`](../../.github/workflows/evera.yml)) | A masked failure and a placeholder count as fail or not run, never pass |
| CI release | `release` job runs with `always()` after the build jobs ([`evera.yml`](../../.github/workflows/evera.yml)) | Publishing must follow a green run (end-to-end stage 7) |
| Tests | 4 unit test files contain skip or xfail markers (counted with `rg` for this document); skipped tests are not passes | Report as not run |
| Placeholder tests | The functional suite run by CI and [`tests/unit/test_unit_core.py`](../../tests/unit/test_unit_core.py) assert on constants or on classes defined in the test file ([`tests/functional/test_functional_e2e.py`](../../tests/functional/test_functional_e2e.py), [`tests/functional/test_gps_client.py`](../../tests/functional/test_gps_client.py)); the performance and simulation files are the same kind but are not run | A stub is never a pass: report as not run (EI28) |
| CI Android build | Skips every Gradle step because no `gradlew` is tracked, then uploads with `if-no-files-found: warn` ([`evera.yml`](../../.github/workflows/evera.yml)) | Not run, never pass (EI28) |
| Dispatch input `skip_tests` | Skips the test job ([`evera.yml`](../../.github/workflows/evera.yml)) | Not run, never pass |

## Recovery and rollback

- **Process restart.** [`main.py`](../../main.py) restarts the selected run mode after an unhandled exception; Docker restarts per the compose policy in [`docker-compose.yml`](../../docker-compose.yml).
- **Persistence fallback.** If `conversations.db` cannot be opened, the conversation store uses an in-memory SQLite database and logs a warning ([`vera/memory/persistence.py`](../../vera/memory/persistence.py)).
- **Graceful stop.** `VeraBrain.stop()` stops background services and saves memory ([`vera/core.py`](../../vera/core.py)).
- **Rollback.** There is no data-migration or rollback mechanism for the JSON and SQLite stores that this document could verify; [`docker-entrypoint.sh`](../../docker-entrypoint.sh) has a `migrate` command whose effect was not verified.

## Logging

- Root logging configured in [`main.py`](../../main.py) with `logging.basicConfig`; level `DEBUG` when `settings.debug` is true, otherwise `INFO`.
- Module loggers via `logging.getLogger(__name__)` throughout `vera/`.
- Metrics and alerts: [`vera/monitoring/metrics.py`](../../vera/monitoring/metrics.py), [`vera/monitoring/alerts.py`](../../vera/monitoring/alerts.py), exposed at `/metrics` and `/alerts`; health at `/health`, deep health in [`vera/monitoring/health.py`](../../vera/monitoring/health.py).
- Pipeline progress events through `emit_pipeline_event` ([`vera/events/bus.py`](../../vera/events/bus.py)) feed the UI streams.

## Current state

Errors are caught close to the user and turned into friendly responses, with model fallback and an offline response path. Outcomes are strings and dictionaries, not typed statuses. Health is reported as one endpoint plus a deep check; the four health states of the organisation design are not distinguished.

## Target state (v10.2.1)

- Typed outcomes using EC17 statuses (received, authorized, accepted, executing, completed, rejected, expired, outcome unknown), with transport or tool exit kept separate from result (`architecture.md` §5.2).
- Unknown outcomes are reconciled, never blindly retried after restart; a restart never authorizes command replay (`architecture.md` §5.1 and §5.2; AO02).
- Task budgets (token, spend, time and device) enforced per task and inherited by child tasks (`architecture.md` §5.3 and §5.4; AO04; EI14).
- Health that distinguishes process alive, service ready, stream fresh and workflow healthy (end-to-end stage 10; `architecture.md` §5.1).
- CI and release outcomes follow ADR-208: no masked failures, no placeholders, publish only from a green run (EI18).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Workflow run reports success when steps failed | `return {"status": "success", ...}` with `steps_failed` in [`vera/brain/workflow.py`](../../vera/brain/workflow.py); ADR-208 clause 3; related open issue [eVera#143](https://github.com/embeddedos-org/eVera/issues/143) covers only step bookkeeping | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| No typed outcome or EC17 status model | String and dictionary results in [`vera/core.py`](../../vera/core.py), [`vera/action/executor.py`](../../vera/action/executor.py); EC14 requires durable state and unknown outcomes | EI14 |
| No per-task budget (token, spend, time or device) | Only `MAX_TOOL_LOOPS = 5` in [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py) bounds an agent run; AO04; EC14 task budget | EI14 |
| Health does not separate alive, ready, fresh and healthy | `/health` in [`vera/app.py`](../../vera/app.py) and [`vera/monitoring/health.py`](../../vera/monitoring/health.py) | EI14 |
| CI masks failures and publishes placeholders | `\|\| true`, iOS placeholder and `always()` release in [`evera.yml`](../../.github/workflows/evera.yml) | EI18 |
| Placeholder tests and an Android job that builds nothing are reported as passes | [`tests/functional/`](../../tests/functional), [`tests/unit/test_unit_core.py`](../../tests/unit/test_unit_core.py), `build-android` in [`evera.yml`](../../.github/workflows/evera.yml); ADR-208 clause 3 | EI28 |
