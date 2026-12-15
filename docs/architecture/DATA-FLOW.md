# eVera: Data flow

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Data objects and formats

No eVera data object uses an organisation contract format at cf9c673. The cross-repository format eVera is expected to produce is EC14 (agent and context); it has no schema anywhere in the organisation yet (contract index, `current_schema_ref` "none").

| Object | Format | Defined in | Cross-repository contract |
| --- | --- | --- | --- |
| User input (transcript) | UTF-8 text from stdin, STT, HTTP body or WebSocket message | [`main.py`](../../main.py), [`vera/app.py`](../../vera/app.py), [`vera/perception/stt.py`](../../vera/perception/stt.py) | None |
| Pipeline state `VeraState` | Python `TypedDict` (transcript, session ID, intent, tier, agent name, safety flags, tool results, metadata) | [`vera/brain/state.py`](../../vera/brain/state.py) | None |
| Response `VeraResponse` | Python dataclass (response, agent, tier, intent, needs_confirmation, mood, metadata) | [`vera/core.py`](../../vera/core.py) | None |
| Model request and result | LiteLLM chat-completion messages and optional tool schemas (OpenAI function format from `Tool.to_openai_schema`) | [`vera/providers/manager.py`](../../vera/providers/manager.py), [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py) | None (EC11 belongs to eAI and eLLM) |
| Policy decision | `PolicyDecision` (action allow, confirm or deny; reason; agent; tool) | [`vera/safety/policy.py`](../../vera/safety/policy.py) | None |
| Pending action | Dictionary (agent, intent, transcript) held per session in memory | [`vera/brain/graph.py`](../../vera/brain/graph.py) `confirmation_node`, [`vera/core.py`](../../vera/core.py) `store_pending_action` | None |
| Pipeline and status events | `EventType` enum plus dictionary payload; recent events in a bounded deque | [`vera/events/bus.py`](../../vera/events/bus.py) | None |
| Mobile messages | JSON over `/ws/mobile` | [`docs/mobile_protocol.md`](../mobile_protocol.md) | None |
| Workflow definition | JSON file per workflow | [`vera/brain/workflow.py`](../../vera/brain/workflow.py) | None |
| Users and audit entries | JSON files | [`vera/rbac.py`](../../vera/rbac.py) | None |

## Flow diagram

Current request path for one transcript (`VeraBrain.process`, [`vera/core.py`](../../vera/core.py); graph edges in [`vera/brain/graph.py`](../../vera/brain/graph.py)).

```mermaid
flowchart LR
  in["Transcript (CLI, voice, HTTP, WebSocket)"] --> enrich["enrich_memory: recall episodes and facts"]
  mem[("Memory: FAISS index, semantic.json, conversations.db")] --> enrich
  enrich --> classify["classify: TierRouter"]
  classify --> safety["safety_check: PrivacyGuard + PolicyService"]
  safety -->|"tier 0"| t0["tier0_handler (no LLM)"]
  safety -->|"allowed"| agent["agent: mode gate, agent.run, tools"]
  safety -->|"confirm"| conf["confirmation: pending action"]
  safety -->|"denied"| store
  agent --> llm["ProviderManager to LiteLLM to local or cloud model"]
  agent --> kb[("Knowledge FAISS index (data/knowledge)")]
  t0 --> store["store_memory"]
  agent --> store
  conf --> store
  store --> mem
  store --> synth["synthesize"]
  synth --> out["VeraResponse to client"]
```

Model selection is constrained by the operating mode: in `local` and `lan` modes only the providers listed for that mode in `ZONE_PROVIDER_POLICY` are used ([`vera/providers/models.py`](../../vera/providers/models.py)). When `PrivacyGuard.should_process_locally` matches, the safety node sets the tier to `EXECUTOR` and marks `forced_local` in metadata, and the transcript is anonymised before later nodes run ([`vera/brain/graph.py`](../../vera/brain/graph.py) `safety_check_node`, [`vera/safety/privacy.py`](../../vera/safety/privacy.py)).

## Persistence

More than one data-root resolution exists in the code:

1. `settings.data_dir` from `_resolve_data_dir()` in [`config.py`](../../config.py): `data/` relative to the working directory for source runs, and an application-data or executable-relative directory for frozen builds. Used by the conversation store, memory settings and the knowledge base.
2. Module-level `DATA_DIR` constants computed from the source-file location. [`vera/rbac.py`](../../vera/rbac.py), [`vera/scheduler.py`](../../vera/scheduler.py) and most agent modules (for example [`vera/brain/agents/home_controller.py`](../../vera/brain/agents/home_controller.py)) resolve to `data/` beside the `vera` package, while [`vera/brain/workflow.py`](../../vera/brain/workflow.py) resolves to `vera/data/` inside the package. [`vera/brain/agents/local_agent.py`](../../vera/brain/agents/local_agent.py) uses `~/.evera/local_data`.

| Store | Location (default) | Format | Writer |
| --- | --- | --- | --- |
| Conversation turns | `data_dir/conversations.db` | SQLite; falls back to an in-memory database if the file cannot be opened | [`vera/memory/persistence.py`](../../vera/memory/persistence.py), wired in [`vera/memory/vault.py`](../../vera/memory/vault.py) |
| Episodic memory | `data/faiss_index` (`MemorySettings.faiss_index_path`) | FAISS index | [`vera/memory/episodic.py`](../../vera/memory/episodic.py) |
| Semantic facts | `data/semantic.json` | JSON | [`vera/memory/semantic.py`](../../vera/memory/semantic.py) |
| Encrypted vault | `data/vault.enc` | Encrypted file using the `cryptography` package | [`vera/memory/secure.py`](../../vera/memory/secure.py) |
| Knowledge base | `data_dir/knowledge` | FAISS index plus document metadata | [`vera/knowledge/rag.py`](../../vera/knowledge/rag.py) |
| Workflows | `DATA_DIR/workflows` | JSON | [`vera/brain/workflow.py`](../../vera/brain/workflow.py) |
| Users and audit | `DATA_DIR/rbac/users.json`, `DATA_DIR/rbac/audit.json` | JSON | [`vera/rbac.py`](../../vera/rbac.py) |
| Scheduler and agent state | `DATA_DIR/*.json` (reminders, calendar, todos, scheduled tasks and posts, finance, wellness, mood history, monitor state) | JSON | [`vera/scheduler.py`](../../vera/scheduler.py), agent modules |
| Event log | Process memory only | Bounded deque | [`vera/events/bus.py`](../../vera/events/bus.py) |
| Container volumes | `vera-data`, `ollama-models` | Docker named volumes | [`docker-compose.yml`](../../docker-compose.yml) |

On `VeraBrain.stop()` the memory vault is saved with `save_all()` ([`vera/core.py`](../../vera/core.py)). No store carries a schema version field that this document could verify.

## Provenance and evidence records produced

- **Runtime context provenance.** Memory recall and knowledge retrieval return text and scores; no store records source, freshness, owner or access policy as the context fabric requires (`architecture.md` §5.4 "Context fabric"). Not produced.
- **Audit records.** Local user-management actions are appended to `rbac/audit.json` ([`vera/rbac.py`](../../vera/rbac.py) `_audit`); the tool executor keeps an in-memory audit list ([`vera/action/executor.py`](../../vera/action/executor.py)). These are application logs, not EoS audit records (Z1 `eos-auditd` is the target audit owner, EI19).
- **Build and release evidence (ADR-205, ADR-208).** CI uploads a coverage report to Codecov and build artifacts on tags ([`.github/workflows/evera.yml`](../../.github/workflows/evera.yml)). No EC06 test receipt, checksum, SBOM, provenance or signature record is produced. Not produced.

## Current state

Data stays inside one backend process and its local data directory, except for model calls (local servers, or cloud providers in `www` mode), agent calls to external services, and messaging webhooks. Context given to the model is assembled from memory and knowledge stores without provenance metadata.

## Target state (v10.2.1)

- **EC14 artifacts.** Agent manifest (version, owner, model, tools, access rights), task budget and retrieval policy; fresh and provenanced context; approval bound to the actual arguments; durable state. Negative tests: prompt injection, tool authority escalation, blind replay and stale context (contract index row EC14).
- **Governed context from eDB.** Retrieval inherits permissions and rejects or labels stale or conflicting inputs (`architecture.md` §5.4; EI09).
- **Typed proposals out, not actions.** Output toward the gateway is a typed request to the workflow (OD-9), with application statuses received, authorized, accepted, executing, completed, rejected, expired and outcome unknown (`architecture.md` §5.2; EC17).
- **Scoped memory and data rights** (AO03) and audit of request, authorization, action and observed outcome (`architecture.md` §5.4 "Agents").
- **Evidence.** Release and test evidence follow ADR-208 (EC06 receipts) once eVera has a release path that the organisation recognises.

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No EC14 agent manifest, task budget or retrieval policy is produced | Contract index EC14 `current_schema_ref` "none"; no such file in the repository | EI14 |
| Context passed to models carries no provenance or freshness metadata | [`vera/memory/vault.py`](../../vera/memory/vault.py) `enrich`, [`vera/knowledge/rag.py`](../../vera/knowledge/rag.py); EC14 requires "fresh and provenanced context" | EI14 |
| Persistence root is resolved in several different ways | `_resolve_data_dir()` in [`config.py`](../../config.py) (working directory or frozen-build path) versus `DATA_DIR` constants (`vera/data/` in `workflow.py`, `data/` beside the package elsewhere) in [`vera/brain/workflow.py`](../../vera/brain/workflow.py), [`vera/rbac.py`](../../vera/rbac.py), [`vera/scheduler.py`](../../vera/scheduler.py) | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| No test receipts or release evidence records | [`.github/workflows/evera.yml`](../../.github/workflows/evera.yml) uploads coverage and build artifacts only; ADR-208 clause 2 (EC06 receipt fields) | EI18 |
