# eVera: Component design

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Component table

Owner column: [`CODEOWNERS`](../../CODEOWNERS) assigns every path to `@embeddedos-org/maintainers`; no per-component owner and no named backup exist at cf9c673 (open decision OD-7 covers named owners and backups organisation-wide).

| Component | Path | Responsibility | Owner |
| --- | --- | --- | --- |
| Entry point | [`main.py`](../../main.py) | Parse `--mode`, `--host`, `--port`, `--unsafe-paths`; start text loop, voice loop, server or combinations; restart loop on crash | `@embeddedos-org/maintainers` |
| Settings | [`config.py`](../../config.py) | Pydantic settings classes with `VERA_*` environment prefixes; `.env` support; data-directory resolution (`_resolve_data_dir`) | same |
| Orchestrator | [`vera/core.py`](../../vera/core.py) | `VeraBrain` singleton: builds event bus, provider manager, memory vault, policy service, privacy guard, scheduler, vision monitor and the pipeline graph; `process()`, `confirm_action()`, `start()`, `stop()` | same |
| Pipeline graph | [`vera/brain/graph.py`](../../vera/brain/graph.py), [`vera/brain/state.py`](../../vera/brain/state.py) | LangGraph `StateGraph` with nodes `enrich_memory`, `classify`, `safety_check`, `tier0_handler`, `agent`, `confirmation`, `store_memory`, `synthesize` | same |
| Router and supervisor | [`vera/brain/router.py`](../../vera/brain/router.py), [`vera/brain/supervisor.py`](../../vera/brain/supervisor.py) | Intent classification: regex tier 0, local LLM, cloud LLM, keyword fallback | same |
| Agents | [`vera/brain/agents/`](../../vera/brain/agents) (`base.py`, `__init__.py` and one module per agent) | `BaseAgent` and `Tool` classes; 41 default agents plus five configuration-enabled agents; tool-calling loop bounded by `MAX_TOOL_LOOPS = 5` in `base.py` | same |
| Multi-agent execution | [`vera/brain/crew.py`](../../vera/brain/crew.py), [`vera/brain/orchestrator.py`](../../vera/brain/orchestrator.py), [`vera/brain/workflow.py`](../../vera/brain/workflow.py) | Crews (sequential, parallel, hierarchical, debate); task decomposition; stored multi-step workflows with dependencies | same |
| Plugins | [`vera/brain/plugins.py`](../../vera/brain/plugins.py), [`plugins/`](../../plugins) | Discover and load agent plugins from `plugins/` | same |
| Providers | [`vera/providers/manager.py`](../../vera/providers/manager.py), [`vera/providers/models.py`](../../vera/providers/models.py), [`vera/providers/virtual_router.py`](../../vera/providers/virtual_router.py) | Model registry (159 entries, 12 providers), tiers (`ModelTier` in `models.py`: `REFLEX`, `FAST`, `EXECUTOR`, `SPECIALIST`, `REASONING`, `VISION`, `EMBEDDING`, `CODE`, plus two aliases of `SPECIALIST`), tier escalation and per-model fallback through LiteLLM; task-type model selection | same |
| Operating mode | [`vera/operating_mode.py`](../../vera/operating_mode.py) | `ModeManager` with `local`, `lan`, `www` modes; agent availability per mode | same |
| Safety | [`vera/safety/policy.py`](../../vera/safety/policy.py), [`vera/safety/privacy.py`](../../vera/safety/privacy.py), [`vera/safety/mcp_policy.py`](../../vera/safety/mcp_policy.py) | Allow, confirm or deny per `agent.tool`; PII detection and anonymisation; MCP server-configuration gate | same |
| Access control | [`vera/rbac.py`](../../vera/rbac.py), [`vera/network_zones.py`](../../vera/network_zones.py) | Local users, roles and audit log; connection classification into LOCAL, LAN, WWW network zones with per-zone policy and rate limiter | same |
| Memory | [`vera/memory/`](../../vera/memory) | Working, episodic, semantic and fact memory (`vault.py`, `working.py`, `episodic.py`, `semantic.py`, `fact_extractor.py`), SQLite conversation store (`persistence.py`), encrypted key-value vault (`secure.py`), embeddings (`embedder.py`) | same |
| Knowledge base | [`vera/knowledge/`](../../vera/knowledge) | Document parsers, chunker and a separate FAISS index for retrieval-augmented answers (`rag.py`) | same |
| Emotional model | [`vera/emotional/`](../../vera/emotional) | Sentiment, mood tracking, pattern detection | same |
| Scheduler | [`vera/scheduler.py`](../../vera/scheduler.py) | `ProactiveScheduler` background loops (reminders, calendar, briefings, digests, monitors) and notification handlers | same |
| Event bus | [`vera/events/bus.py`](../../vera/events/bus.py) | In-process asynchronous publish and subscribe; bounded recent-event log; pipeline progress events | same |
| Perception and action | [`vera/perception/`](../../vera/perception), [`vera/action/`](../../vera/action) | Audio stream, VAD, STT, wake word, voice session; TTS, chime, tool executor | same |
| Messaging | [`vera/messaging.py`](../../vera/messaging.py), [`vera/messaging/`](../../vera/messaging) | Slack, Discord, Telegram handlers; WhatsApp bridge (`whatsapp_bridge.js`) and Twilio path | same |
| Monitoring | [`vera/monitoring/`](../../vera/monitoring) | Metrics, alerts, deep health check | same |
| HTTP and WebSocket API | [`vera/app.py`](../../vera/app.py) | `create_app()`: CORS, metrics and network-zone middleware; 57 route decorators (REST, SSE streams, WebSockets `/ws`, `/ws/voice`, `/ws/mobile`) | same |
| Web UI | [`vera/static/`](../../vera/static) | PWA with manifest and service worker, avatar (`face.js`), chat (`app.js`), agent views | same |
| Location helpers | [`evera/location/osm_client.py`](../../evera/location/osm_client.py), [`navigation/geolocator.py`](../../navigation/geolocator.py) | OpenStreetMap Nominatim client; geolocation helper | same |
| Desktop shell | [`electron/`](../../electron) | Window, tray, shortcuts; spawns the backend (`vera-server`) as a child process (`main.js`) | same |
| IDE and browser clients | [`vscode-extension/`](../../vscode-extension), [`extension/`](../../extension) | Chat, code actions, inline completion; browser popup and side panel | same |
| Mobile client | [`mobile/`](../../mobile) | React Native app with Android and iOS pieces; README describes it as incomplete | same |
| Packaging and deployment | [`build_backend.py`](../../build_backend.py), [`vera.spec`](../../vera.spec), [`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml), [`deploy/nginx/`](../../deploy/nginx) | PyInstaller bundle; container image; reverse proxy configuration | same |

## Public interfaces

| Interface | Defined in | Consumers |
| --- | --- | --- |
| Command line `python main.py --mode text\|cli\|server\|both\|all` | [`main.py`](../../main.py) | Users, [`docker-entrypoint.sh`](../../docker-entrypoint.sh), [`electron/main.js`](../../electron/main.js) |
| Console script `vera` (`main:main`) | [`pyproject.toml`](../../pyproject.toml) | Package installs (not verified, see Gaps) |
| REST, SSE and WebSocket API | [`vera/app.py`](../../vera/app.py); described in [`docs/api_reference.md`](../api_reference.md) | Web UI, Electron, VS Code extension ([`vscode-extension/src/apiClient.ts`](../../vscode-extension/src/apiClient.ts)), browser extension, mobile app |
| Mobile protocol over `/ws/mobile` | [`docs/mobile_protocol.md`](../mobile_protocol.md) | [`mobile/src/services/api.ts`](../../mobile/src/services/api.ts) |
| Webhooks `/webhook/slack`, `/webhook/discord`, `/webhook/telegram`, `/webhook/tradingview` | [`vera/app.py`](../../vera/app.py), [`vera/messaging.py`](../../vera/messaging.py) | External messaging services |
| Python library entry `VeraBrain().process(transcript, session_id, voice_mode)` returning `VeraResponse` | [`vera/core.py`](../../vera/core.py) | `main.py`, `vera/app.py`, tests |
| Environment configuration `VERA_*` | [`config.py`](../../config.py), [`.env.example`](../../.env.example) | Operators |

None of these interfaces is an organisation contract. The organisation contract assigned to eVera, EC14, has no implementation here (see Gaps).

## Component diagram

```mermaid
flowchart TB
  main["main.py (run modes)"] --> brain["VeraBrain (vera/core.py)"]
  app["FastAPI app (vera/app.py)"] --> brain
  app --> zones["network_zones.py + rbac.py"]
  brain --> pipe["LangGraph pipeline (vera/brain/graph.py)"]
  pipe --> router["TierRouter (vera/brain/router.py)"]
  pipe --> safety["PolicyService + PrivacyGuard (vera/safety)"]
  pipe --> mode["ModeManager (vera/operating_mode.py)"]
  pipe --> agents["Agents and tools (vera/brain/agents)"]
  pipe --> memory["MemoryVault (vera/memory)"]
  agents --> providers["ProviderManager + LiteLLM (vera/providers)"]
  router --> providers
  agents --> knowledge["RAG knowledge base (vera/knowledge)"]
  brain --> bus["EventBus (vera/events/bus.py)"]
  brain --> sched["ProactiveScheduler (vera/scheduler.py)"]
  plugins["PluginManager (vera/brain/plugins.py)"] --> agents
  crew["Crew, VeraOrchestrator, WorkflowEngine"] --> brain
```

## Extension points

- **Agents.** Subclass `BaseAgent` and `Tool` in [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py) and register in `AGENT_REGISTRY` ([`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py)).
- **Plugins.** Drop a module in [`plugins/`](../../plugins); the template is [`plugins/_example_plugin.py`](../../plugins/_example_plugin.py); loading is in [`vera/brain/plugins.py`](../../vera/brain/plugins.py).
- **Models and providers.** Add `ModelConfig` entries in [`vera/providers/models.py`](../../vera/providers/models.py); provider endpoints come from `LLMSettings` in [`config.py`](../../config.py).
- **Policy rules.** `DEFAULT_RULES` in [`vera/safety/policy.py`](../../vera/safety/policy.py) plus the lists in `SafetySettings` ([`config.py`](../../config.py)).
- **Workflows and crews.** Stored workflow definitions ([`vera/brain/workflow.py`](../../vera/brain/workflow.py)) and crew strategies ([`vera/brain/crew.py`](../../vera/brain/crew.py)).

## Current state

The backend is one Python process that holds every component in memory, with `VeraBrain` as a process-wide singleton ([`vera/core.py`](../../vera/core.py)). Tool execution happens inside that process, governed by the local policy service and operating mode. Clients are thin and reach the backend over HTTP and WebSocket. There is no separate agent worker, no unit manifest and no component that emits EC14 artifacts.

Interface defaults differ between client and server: the VS Code extension's `evera.serverUrl` default is `http://localhost:8765` ([`vscode-extension/package.json`](../../vscode-extension/package.json), [`vscode-extension/src/extension.ts`](../../vscode-extension/src/extension.ts)), while the server's default port is 8000 (`ServerSettings` in [`config.py`](../../config.py); `EXPOSE 8000` in [`Dockerfile`](../../Dockerfile)).

## Target state (v10.2.1)

- An agent registry that records version, owner, purpose, prompt, model, tools, permissions, memory and retention, budgets, approval and evaluation (`architecture.md` §5.4 "Agents"; AO01) and is exported as the EC14 agent manifest.
- A proposal interface: agents emit typed requests to the durable workflow (OD-9) rather than acting on devices; approval is bound to the actual arguments (EC14 minimum semantics; `architecture.md` §5.2 "Agent tools").
- Scoped tools through MCP or a typed local API with allowlisted schemas (`architecture.md` §5.2; AO07).
- Inherited task budgets and durable task state, checkpoints, cancellation and unknown-result reconciliation (AO02, AO04).
- Separate identity and isolation as an `eos-agentd` unit in Z3 (EI14; AO05).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No agent registry export or EC14 agent manifest | `AGENT_REGISTRY` in [`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py) holds instances only; contract index EC14 `current_schema_ref` "none" | EI14 |
| No proposal (typed request) interface toward workflow and policy; agent tools act inside the backend process | [`vera/brain/graph.py`](../../vera/brain/graph.py) `agent_node` calls `agent.run(state)`; ADR-207 clause 2 and end-to-end flow stage 10 require agents to propose only | EI14 |
| Task budgets are not modelled beyond a fixed tool-loop bound | `MAX_TOOL_LOOPS = 5` in [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py); EC14 requires a task budget; `architecture.md` §5.3 lists token, spend, time and device budgets | EI14 |
| No named component owner or backup | [`CODEOWNERS`](../../CODEOWNERS) has one team entry | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| VS Code extension default server URL does not match the server default port | [`vscode-extension/package.json`](../../vscode-extension/package.json) `http://localhost:8765`; [`config.py`](../../config.py) port 8000 | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
