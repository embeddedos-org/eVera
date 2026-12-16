# eVera: Component design

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This file has one subsection per top-level subsystem of the repository (template rule 9). The coverage table at the end of [README.md](README.md#subsystem-coverage) lists the same 38 subsystems with their status. Counts in this file were taken with `rg` and `git ls-files` at cf9c673 for this document.

## Component table

Owner column: [`CODEOWNERS`](../../CODEOWNERS) assigns every path to `@embeddedos-org/maintainers`; no per-component owner and no named backup exist at cf9c673 (open decision OD-7 covers named owners and backups organisation-wide).

| ID | Component | Path | Responsibility | Owner |
| --- | --- | --- | --- | --- |
| S1 | Entry point | [`main.py`](../../main.py) | Run modes, restart loop, logging setup | `@embeddedos-org/maintainers` |
| S2 | Settings | [`config.py`](../../config.py), [`.env.example`](../../.env.example) | 22 pydantic settings classes, data-directory resolution | same |
| S3 | Orchestrator | [`vera/core.py`](../../vera/core.py) | `VeraBrain` singleton that owns every backend subsystem | same |
| S4 | HTTP and WebSocket API | [`vera/app.py`](../../vera/app.py) | `create_app()`; 57 route decorators; middleware | same |
| S5 | Pipeline and routing | [`vera/brain/graph.py`](../../vera/brain/graph.py), [`state.py`](../../vera/brain/state.py), [`router.py`](../../vera/brain/router.py), [`supervisor.py`](../../vera/brain/supervisor.py), [`language.py`](../../vera/brain/language.py) | Eight-node LangGraph pipeline, intent classification, language helpers | same |
| S6 | Agent framework and agents | [`vera/brain/agents/`](../../vera/brain/agents) | `BaseAgent`, `Tool`, 41 default agents, five conditional agents | same |
| S7 | Multi-agent execution | [`vera/brain/crew.py`](../../vera/brain/crew.py), [`orchestrator.py`](../../vera/brain/orchestrator.py), [`workflow.py`](../../vera/brain/workflow.py) | Crews, task decomposition, stored workflows | same |
| S8 | Plugins | [`vera/brain/plugins.py`](../../vera/brain/plugins.py), [`plugins/`](../../plugins) | Discover and load agent plugins | same |
| S9 | Code-analysis tools | [`vera/brain/tools/`](../../vera/brain/tools) | Dependency-graph extraction for the code viewer | same |
| S10 | Providers | [`vera/providers/`](../../vera/providers) | Model registry, tier routing, fallback, task routing | same |
| S11 | Operating mode | [`vera/operating_mode.py`](../../vera/operating_mode.py) | `local`, `lan`, `www` modes and agent availability | same |
| S12 | Safety | [`vera/safety/`](../../vera/safety) | Policy engine, privacy guard, MCP server-configuration gate | same |
| S13 | Access control and network zones | [`vera/rbac.py`](../../vera/rbac.py), [`vera/network_zones.py`](../../vera/network_zones.py) | Local users and roles; connection classification | same |
| S14 | Memory | [`vera/memory/`](../../vera/memory) | Working, episodic, semantic, secure and conversation memory | same |
| S15 | Knowledge base | [`vera/knowledge/`](../../vera/knowledge) | Document parsing, chunking and retrieval | same |
| S16 | Emotional model | [`vera/emotional/`](../../vera/emotional) | Sentiment, mood history, mood patterns | same |
| S17 | Event bus | [`vera/events/`](../../vera/events) | In-process publish and subscribe | same |
| S18 | Proactive scheduler | [`vera/scheduler.py`](../../vera/scheduler.py) | 15 background loops | same |
| S19 | Voice perception | [`vera/perception/`](../../vera/perception) | Audio capture, VAD, STT, wake word, voice session | same |
| S20 | Action | [`vera/action/`](../../vera/action) | TTS engines, chime, tool executor | same |
| S21 | Messaging | [`vera/messaging.py`](../../vera/messaging.py), [`vera/messaging/`](../../vera/messaging) | Slack, Discord, Telegram, WhatsApp | same |
| S22 | Monitoring | [`vera/monitoring/`](../../vera/monitoring) | Metrics, alerts, deep health check | same |
| S23 | Utilities | [`vera/utils/`](../../vera/utils) | `.env` writer, GUI thread runner | same |
| S24 | Web UI | [`vera/static/`](../../vera/static) | PWA served by the backend | same |
| S25 | Location helpers | [`evera/location/`](../../evera/location), [`navigation/`](../../navigation) | OpenStreetMap Nominatim clients | same |
| S26 | Desktop shell | [`electron/`](../../electron) | Electron window, tray, backend child process | same |
| S27 | VS Code extension | [`vscode-extension/`](../../vscode-extension) | Chat, code actions, inline completion | same |
| S28 | Browser extension | [`extension/`](../../extension) | Manifest V3 popup, side panel, page actions | same |
| S29 | Mobile, automotive and wearable clients | [`mobile/`](../../mobile) | React Native app, Android Automotive, Wear OS, CarPlay | same |
| S30 | Container and hosted deployment | [`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml), [`docker-compose.prod.yml`](../../docker-compose.prod.yml), [`docker-compose.staging.yml`](../../docker-compose.staging.yml), [`docker-entrypoint.sh`](../../docker-entrypoint.sh), [`deploy/nginx/`](../../deploy/nginx), [`Makefile`](../../Makefile), [`vercel.json`](../../vercel.json) | Container image, compose stacks, reverse proxy | same |
| S31 | Desktop packaging and installers | [`build_backend.py`](../../build_backend.py), [`vera.spec`](../../vera.spec), [`deploy.py`](../../deploy.py), [`setup.sh`](../../setup.sh), [`install.sh`](../../install.sh), [`setup_vera.py`](../../setup_vera.py), [`scripts/`](../../scripts), [`generate_icons.py`](../../generate_icons.py) | PyInstaller bundle, platform installers, setup | same |
| S32 | CI workflows and repository policy | [`.github/`](../../.github), [`CODEOWNERS`](../../CODEOWNERS), [`.coveragerc`](../../.coveragerc), [`codecov.yml`](../../codecov.yml), [`.codecov.yml`](../../.codecov.yml) | CI/CD, Dependabot, PR template, coverage configuration | same |
| S33 | Test suites | [`tests/`](../../tests) | Unit, functional, performance and simulation tests | same |
| S34 | Archived tests | [`tests_backup/`](../../tests_backup) | 51 older test files, not collected by CI | same |
| S35 | Root verification scripts | [`test_api_e2e.py`](../../test_api_e2e.py), [`test_features.py`](../../test_features.py), [`test_zones_e2e.py`](../../test_zones_e2e.py), [`validate_e2e.py`](../../validate_e2e.py), [`verify.py`](../../verify.py), [`run_all_tests.py`](../../run_all_tests.py), [`audit.py`](../../audit.py) | Manual end-to-end and pre-push checks | same |
| S36 | Documentation collection | [`docs/`](..), [`mkdocs.yml`](../../mkdocs.yml), root guides, [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt) | User, API, design and book documentation | same |
| S37 | Engineering-agent scaffold | [`.ai/`](../../.ai), [`AGENTS.md`](../../AGENTS.md), [`CLAUDE.md`](../../CLAUDE.md), [`ORCHESTRATION.md`](../../ORCHESTRATION.md), [`MODES.md`](../../MODES.md), [`TASKS.md`](../../TASKS.md), [`MEMORY.md`](../../MEMORY.md), [`HANDOFF.md`](../../HANDOFF.md), [`QUALITY.md`](../../QUALITY.md), [`VERIFY.md`](../../VERIFY.md) | Instructions for coding agents that work on this repository | same |
| S38 | Promotional media | [`promo/`](../../promo) | Narration and promo-video scripts | same |

## Public interfaces

| Interface | Defined in | Consumers |
| --- | --- | --- |
| Command line `python main.py --mode text\|cli\|server\|both\|all [--host] [--port] [--unsafe-paths]` | [`main.py`](../../main.py) `main` | Users, [`docker-entrypoint.sh`](../../docker-entrypoint.sh), [`electron/main.js`](../../electron/main.js) |
| Console script `vera` (`main:main`) | [`pyproject.toml`](../../pyproject.toml) `[project.scripts]` | Package installs (installability not verified, see [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md#gaps)) |
| REST, SSE and WebSocket API (57 route decorators) | [`vera/app.py`](../../vera/app.py); described in [`docs/api_reference.md`](../api_reference.md) | Web UI, Electron, VS Code extension ([`vscode-extension/src/apiClient.ts`](../../vscode-extension/src/apiClient.ts)), browser extension, mobile app |
| Mobile protocol over `/ws/mobile` | [`docs/mobile_protocol.md`](../mobile_protocol.md) | [`mobile/src/services/api.ts`](../../mobile/src/services/api.ts) |
| Webhooks `/webhook/slack`, `/webhook/discord`, `/webhook/telegram`, `/webhook/tradingview` | [`vera/app.py`](../../vera/app.py), [`vera/messaging.py`](../../vera/messaging.py) | External messaging and alert services |
| Python library `VeraBrain().process(transcript, session_id, voice_mode) -> VeraResponse` | [`vera/core.py`](../../vera/core.py) | `main.py`, `vera/app.py`, tests |
| Agent extension API `BaseAgent`, `Tool`, `AGENT_REGISTRY`, `get_agent`, `reload_plugins` | [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py), [`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py) | Agent modules, plugins |
| Environment configuration `VERA_*` | [`config.py`](../../config.py), [`.env.example`](../../.env.example) | Operators |

None of these interfaces is an organisation contract. The organisation contract assigned to eVera, EC14, has no implementation here (see Gaps), and no other repository's code consumes these interfaces at cf9c673 as far as this document could verify.

## Component diagram

```mermaid
flowchart TB
  main["main.py (run modes)"] --> brain["VeraBrain (vera/core.py)"]
  app["FastAPI app (vera/app.py)"] --> brain
  app --> zones["network_zones.py + rbac.py"]
  brain --> pipe["LangGraph pipeline (vera/brain/graph.py)"]
  pipe --> router["SupervisorAgent + TierRouter"]
  pipe --> safety["PolicyService + PrivacyGuard (vera/safety)"]
  pipe --> mode["ModeManager (vera/operating_mode.py)"]
  pipe --> agents["Agents and tools (vera/brain/agents)"]
  pipe --> memory["MemoryVault (vera/memory)"]
  agents --> providers["ProviderManager + LiteLLM (vera/providers)"]
  router --> providers
  app --> knowledge["RAGPipeline (vera/knowledge)"]
  brain --> bus["EventBus (vera/events/bus.py)"]
  brain --> sched["ProactiveScheduler (vera/scheduler.py)"]
  plugins["PluginManager (vera/brain/plugins.py)"] --> agents
  app --> crew["Crew, VeraOrchestrator, WorkflowEngine"]
  crew --> brain
  clients["Clients: vera/static, electron, vscode-extension, extension, mobile"] --> app
```

## Subsystems

### S1 Entry point (`main.py`)

- **Responsibility.** Parse arguments, configure logging and start one of five run modes; restart the selected mode after an unhandled exception.
- **Public interface.** `main()` with `--mode` (`text`, `cli`, `server`, `both`, `all`), `--host`, `--port` (defaults from `ServerSettings`), `--unsafe-paths`.
- **Internal structure.** `text_loop()` (stdin and stdout), `voice_loop()` (microphone, VAD, wake word, STT, brain, TTS), `start_server()` (uvicorn over `create_app`), `run_both()`, `run_all()`, `_is_electron()` (suppresses the browser launch under Electron).
- **Dependencies.** S2, S3, S4, S19, S20.
- **Tests.** No test imports `main` in `tests/`; not verified by CI.

### S2 Settings (`config.py`)

- **Responsibility.** Typed settings with environment prefixes, `.env` discovery (`_resolve_env_file`) and data-root resolution (`_resolve_data_dir`).
- **Public interface.** The module-level `settings = Settings()` object, with nested classes `LLMSettings` (`VERA_LLM_`), `VoiceSettings`, `VisionSettings`, `MobileSettings`, `JobHunterSettings`, `MemorySettings`, `SafetySettings`, `ServerSettings`, `PlannerSettings`, `WellnessSettings`, `EmotionalSettings`, `DigestSettings`, `JiraSettings`, `ChannelMonitorSettings`, `CodebaseIndexerSettings`, `MeetingSettings`, `MediaSettings`, `SpotifySettings`, `SSHSettings`, `BrokerSettings`, `MonitoringSettings` (each with its own `VERA_<NAME>_` prefix) and the root `Settings` (`VERA_`); `settings.ensure_data_dirs()`.
- **Internal structure.** One file; feature flags such as `job_hunter.enabled`, `jira.enabled`, `media.enabled` and `mobile.control_enabled` gate agent registration (S6) and scheduler loops (S18).
- **Dependencies.** `pydantic-settings`, `python-dotenv`.
- **Tests.** Indirect only (every unit test imports modules that import `config`).

### S3 Orchestrator (`vera/core.py`)

- **Responsibility.** Own every backend subsystem in one process and expose one call per user turn.
- **Public interface.** `VeraBrain` (singleton through `__new__`), `process()`, `confirm_action()`, `store_pending_action()`, `start()`, `stop()`, `get_status()`, `get_event_log()`; dataclass `VeraResponse` (`response`, `agent`, `tier`, `intent`, `needs_confirmation`, `mood`, `metadata`).
- **Internal structure.** `__init__` builds `EventBus`, `ProviderManager`, `MemoryVault`, `PolicyService`, `PrivacyGuard`, `ProactiveScheduler`, `VisionMonitor` (from [`vera/brain/agents/vision.py`](../../vera/brain/agents/vision.py), off unless `VERA_VISION_MONITOR_ENABLED`) and the compiled graph from `build_graph()`. `process()` emits `pipeline` start and end events around `graph.ainvoke`.
- **Dependencies.** S5, S10, S12, S14, S17, S18.
- **Tests.** No test in `tests/unit/` imports `vera.core`. Despite its name, [`tests/unit/test_unit_core.py`](../../tests/unit/test_unit_core.py) defines its own helper classes and imports no eVera module.

### S4 HTTP and WebSocket API (`vera/app.py`)

- **Responsibility.** Serve the web UI and every client protocol; translate requests into `VeraBrain`, crew, workflow, knowledge and tool calls.
- **Public interface.** `create_app(brain=None) -> FastAPI` with a lifespan that calls `brain.start()` and `brain.stop()`. Route families (57 decorators): health and monitoring (`/health`, `/metrics`, `/alerts`, `/network/zones`, `/info`); chat (`/chat`, `/chat/stream`, WebSockets `/ws`, `/ws/voice`, `/ws/mobile`); streams (`/events/stream`, `/agents/stream`); agents, models and mode (`/agents`, `/models`, `/models/select`, `/models/health`, `/mode`); multi-agent (`/crew`, `/workflows`, `/workflows/{name}/run`); memory (`/memory/facts`, `/api/memory/graph`); knowledge (`/knowledge/upload`, `/knowledge/documents`, `/knowledge/documents/{doc_id}`, `/knowledge/query`); browser-extension actions (`/extension/summarize`, `translate`, `rewrite`, `explain`, `grammar`); automation (`/automation/plan`, `execute`, `scrape`); code viewer (`/code-viewer`, `/api/code/files`, `/api/code/file`, `/api/code/analyze`, `/api/code/dependency-graph`); diagrams (`/diagrams`, `/diagrams/export`); admin (`/admin/users`, `/admin/audit`); location (`/location/update`, `/location/current`); i18n (`/i18n/languages`, `/i18n/strings/{lang_code}`); webhooks (see Public interfaces); system (`/status`, `/api/system/info`).
- **Internal structure.** CORS middleware, `metrics_middleware` and `network_zone_middleware` (S13); the static UI is mounted at `/static`; extension and automation routes call agent modules that are not in `AGENT_REGISTRY` (`browser_planner.py`, `browser_executor.py`, `scraper.py`, `code_analysis.py`, `brokers.py`).
- **Dependencies.** S3, S6, S7, S13, S15, S21, S22, S24.
- **Tests.** No file in `tests/unit/` builds the app; the root script [`test_api_e2e.py`](../../test_api_e2e.py) and archived [`tests_backup/test_api.py`](../../tests_backup/test_api.py) do, and neither runs in CI.

```mermaid
flowchart LR
  subgraph clients["Clients"]
    webui["Web UI"]
    ele["Electron"]
    vsc["VS Code extension"]
    bext["Browser extension"]
    mob["Mobile app"]
    ext["Messaging services"]
  end
  subgraph api["vera/app.py"]
    mw["CORS, metrics_middleware, network_zone_middleware"]
    chat["/chat, /chat/stream, /ws, /ws/voice, /ws/mobile"]
    ops["/agents, /models, /mode, /status, /health"]
    kb["/knowledge/*"]
    tools["/extension/*, /automation/*, /api/code/*"]
    multi["/crew, /workflows/*"]
    hooks["/webhook/*"]
  end
  clients --> mw
  mw --> chat
  mw --> ops
  mw --> kb
  mw --> tools
  mw --> multi
  ext --> hooks
  chat --> brain["VeraBrain.process"]
  multi --> brain
  kb --> rag["RAGPipeline"]
  tools --> agentmods["Agent modules outside the registry"]
```

### S5 Pipeline and routing (`vera/brain/graph.py` and neighbours)

- **Responsibility.** Run each transcript through a fixed graph and decide the agent, intent and model tier.
- **Public interface.** `build_graph(provider_manager, memory_vault, policy_service, privacy_guard)` returns a compiled `StateGraph`; `VeraState` (`TypedDict`); `SupervisorAgent.classify(state)`; `TierRouter.classify(transcript)`, `try_tier0()`, `classify_by_keywords()`; `RouteDecision`; language helpers `correct_spelling()`, `detect_language()`, `get_multilingual_system_prompt()`, `SUPPORTED_LANGUAGES`.
- **Internal structure.** Nodes `enrich_memory`, `classify`, `safety_check`, `tier0_handler`, `agent`, `confirmation`, `store_memory`, `synthesize`; `route_after_safety` picks the branch. `TierRouter.classify` tries `TIER0_PATTERNS` (regex), then an LLM classification at `ModelTier.EXECUTOR` (accepted at confidence 0.6 or more), then at `ModelTier.SPECIALIST`, then `KEYWORD_PATTERNS` and `INTENT_AGENT_MAP` plus plugin intents; `_agent_tier()` maps each agent to its execution tier. `SupervisorAgent` reuses the last agent for follow-up phrases. `store_memory` runs `extract_facts()` when `MemorySettings.fact_extraction_enabled`.
- **Dependencies.** S6, S10, S11, S12, S14, S16, S17, `langgraph`.
- **Tests.** [`test_language_detect.py`](../../tests/unit/test_language_detect.py), [`test_fact_extractor.py`](../../tests/unit/test_fact_extractor.py); graph and router tests exist only in [`tests_backup/`](../../tests_backup) (`test_graph.py`, `test_router.py`).

```mermaid
stateDiagram-v2
  [*] --> enrich_memory
  enrich_memory --> classify
  classify --> safety_check
  safety_check --> store_memory: "denied (agent_response set)"
  safety_check --> confirmation: needs_confirmation
  safety_check --> tier0_handler: tier REFLEX
  safety_check --> agent: otherwise
  tier0_handler --> store_memory
  agent --> store_memory
  confirmation --> store_memory
  store_memory --> synthesize
  synthesize --> [*]
```

### S6 Agent framework and agents (`vera/brain/agents/`)

- **Responsibility.** Hold every agent and tool, and run the model-and-tool loop for one agent turn.
- **Public interface.** `Tool` (`name`, `description`, `parameters`, `execute(**kwargs)`, `to_openai_schema()`); `BaseAgent` (`name`, `tier`, `tools`, `get_tool()`, `run(state)`, `respond_offline(state)`); `AGENT_REGISTRY`, `PLUGIN_INTENTS`, `get_agent()`, `list_agents()`, `reload_plugins()`.
- **Internal structure.** 56 Python modules including `__init__.py` and `base.py`. `AGENT_REGISTRY` has 41 default entries; `mobile_controller`, `job_hunter`, `jira`, `work_pilot` and `media_factory` are added when their settings flags are on; plugin agents are merged from S8. `rg "class \w+\(Tool\)"` counts 321 tool classes across `vera/brain/agents/` and `plugins/`. Helper modules outside the registry: `brokers.py` (used by `income.py` and the TradingView webhook), `browser_planner.py` and `browser_executor.py`, `scraper.py`, `code_analysis.py`, `diagram_tools.py`, `email_manager.py` (used by `life_manager.py`), `vision.py` (`VisionMonitor`). `BaseAgent.run` builds messages from the system prompt, conversation history and transcript, calls `ProviderManager.complete(..., tools=...)` up to `MAX_TOOL_LOOPS = 5` times, runs native tool calls after a per-tool `PolicyService.check(agent, tool, args)`, falls back to `[TOOL: name(args)]` regex parsing, and uses `respond_offline` when the model call fails.
- **Dependencies.** S10, S12, S17, S22, and per-agent libraries from [`requirements.txt`](../../requirements.txt) (see [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md)).
- **Tests.** 20 of the 41 unit test files under `tests/unit/` import from `vera.brain.agents`, and one more stubs agent modules by name (for example [`test_new_agents.py`](../../tests/unit/test_new_agents.py), [`test_companion_offline_intro.py`](../../tests/unit/test_companion_offline_intro.py), [`test_calendar_availability.py`](../../tests/unit/test_calendar_availability.py), [`test_spotify_play_resume.py`](../../tests/unit/test_spotify_play_resume.py), [`test_work_pilot_pr_failure.py`](../../tests/unit/test_work_pilot_pr_failure.py)).

```mermaid
sequenceDiagram
  participant G as agent node
  participant A as BaseAgent.run
  participant P as ProviderManager
  participant S as PolicyService
  participant T as Tool.execute
  G->>A: run(state)
  loop up to MAX_TOOL_LOOPS = 5
    A->>P: complete(messages, tier, tools)
    alt native tool calls
      A->>S: check(agent, tool, args)
      S-->>A: PolicyDecision
      A->>T: execute(**arguments) when permitted
      T-->>A: result dictionary
    else text answer
      A-->>G: agent_response, mood
    end
  end
  A-->>G: respond_offline on model failure
```

### S7 Multi-agent execution (`crew.py`, `orchestrator.py`, `workflow.py`)

- **Responsibility.** Run several agents for one goal, and store and run named multi-step workflows.
- **Public interface.** `Crew(tasks, strategy)` with `STRATEGIES = ("sequential", "parallel", "hierarchical", "debate")` and `execute(brain) -> CrewResult`; `TaskDecomposer.decompose()`; `run_crew()`; `VeraOrchestrator.orchestrate()`, `get_history()`, `get_plans()`; `WorkflowEngine.create()`, `get()`, `list_all()`, `delete()`, `execute(name, brain, variables)`; dataclasses `AgentTask`, `SubTask`, `TaskPlan`, `WorkflowStep`, `Workflow`.
- **Internal structure.** Workflows are JSON files under `vera/data/workflows` (`WORKFLOWS_DIR` in `workflow.py`); steps carry `status` and `error`; `{{steps.N.output}}` templates are substituted between steps. Exposed through `/crew` and `/workflows*` (S4).
- **Dependencies.** S3, S6, S10.
- **Tests.** [`test_orchestrator_failed_deps.py`](../../tests/unit/test_orchestrator_failed_deps.py), [`test_workflow_templates.py`](../../tests/unit/test_workflow_templates.py).
- **Design placement.** The design gives durable workflow and the agent task runtime to eFlow or the OD-9 owner (catalog "Durable workflow"; register I14, J10, AO02); see the Gaps table.

### S8 Plugins (`vera/brain/plugins.py`, `plugins/`)

- **Responsibility.** Load agent plugins from the top-level `plugins/` directory (`PLUGINS_DIR`).
- **Public interface.** `PluginManager.discover()`, `load_all()`, `get_agents()`, `get_intents()`, `reload_plugin()`; `get_plugin_manager()`.
- **Internal structure.** Files whose name starts with `_` are templates ([`plugins/_example_plugin.py`](../../plugins/_example_plugin.py)); [`plugins/live_trading.py`](../../plugins/live_trading.py) bridges an external `stocks_plugin` framework for broker trading.
- **Dependencies.** S6.
- **Tests.** Only [`tests_backup/test_plugins.py`](../../tests_backup/test_plugins.py) (not run by CI).

### S9 Code-analysis tools (`vera/brain/tools/`)

- **Responsibility.** Extract a file, class and function dependency graph for the code viewer.
- **Public interface.** `parse_dependencies(root, ...)` returning JSON nodes and edges.
- **Internal structure.** Python files through `ast` (`_parse_python`, `_class_methods`, `_compound_bodies`), JavaScript through regular expressions (`_parse_js`); used by `/api/code/dependency-graph` and [`vera/brain/agents/code_analysis.py`](../../vera/brain/agents/code_analysis.py).
- **Dependencies.** Standard library only.
- **Tests.** [`test_dependency_parser.py`](../../tests/unit/test_dependency_parser.py).

### S10 Providers (`vera/providers/`)

- **Responsibility.** Choose a model and call it through LiteLLM with fallback.
- **Public interface.** `ProviderManager.complete(messages, tier, max_tokens, temperature, tools, model_override)`, `stream()`, `select_model(task_type)`, `get_available_models()`, `provider_health_check()`, `get_usage()`; `CompletionResult`, `ToolCall`, `TokenUsage`; `ModelTier`; `ModelConfig`; `VirtualRouter.select()`, `classify_task()`, `get_router()`.
- **Internal structure.** [`models.py`](../../vera/providers/models.py) holds 159 `ModelConfig` entries for 12 providers (123 for the four offline providers), `DEFAULT_MODELS`, `LOW_RAM_DEFAULTS`, `PROVIDER_KEY_MAP`, `TASK_MODEL_ROUTING` and `ZONE_PROVIDER_POLICY`. `ModelTier` has `REFLEX`, `FAST`, `EXECUTOR`, `SPECIALIST`, `REASONING`, `VISION`, `EMBEDDING`, `CODE`, plus `STRATEGIST` and `ARCHITECT`, which the source comments call aliases of `SPECIALIST` but which carry their own enum values. `complete()` filters models by operating mode and configured keys, falls back to another tier when a tier has none, and tries each candidate in turn. [`virtual_router.py`](../../vera/providers/virtual_router.py) classifies a task (`TaskType`) and probes availability with a 60 s cache (`_HEALTH_CACHE_TTL`).
- **Dependencies.** `litellm`, `httpx`, S2, S11, S22.
- **Tests.** Only [`tests_backup/test_provider_stream.py`](../../tests_backup/test_provider_stream.py) and [`tests_backup/test_scheduler_and_providers.py`](../../tests_backup/test_scheduler_and_providers.py) (not run by CI).
- **Design placement.** Model admission belongs to eAI and text generation to eLLM through EC11 (ADR-207 clause 3); cloud provider routing is register V1018 (eAI/eFlow). See the Gaps table.

```mermaid
flowchart TB
  call["complete(messages, tier, tools)"] --> ovr{"model_override set?"}
  ovr -->|"yes"| one["_call_model(override)"]
  ovr -->|"no"| filt["_get_available_models_for_tier: ZONE_PROVIDER_POLICY + configured keys"]
  filt --> empty{"models found?"}
  empty -->|"no"| esc["try another ModelTier"]
  empty -->|"yes"| loop["try each model: _call_model via litellm.acompletion"]
  esc --> loop
  loop -->|"success"| res["CompletionResult + usage + metrics"]
  loop -->|"all failed"| err["RuntimeError: All models failed"]
```

### S11 Operating mode (`vera/operating_mode.py`)

- **Responsibility.** Hold the current mode and decide which agents and providers may run.
- **Public interface.** `OperatingMode` (`local`, `lan`, `www`), `MODE_DESCRIPTIONS`, `mode_manager` (`ModeManager` singleton) with `mode`, `set_mode()`, `is_agent_available()`, `get_allowed_providers()`, `get_status()`, `get_offline_message()`; HTTP `/mode`.
- **Internal structure.** One file; the provider list per mode lives in `ZONE_PROVIDER_POLICY` (S10).
- **Dependencies.** S2, S10.
- **Tests.** [`test_operating_mode.py`](../../tests/unit/test_operating_mode.py).

### S12 Safety (`vera/safety/`)

- **Responsibility.** Decide allow, confirm or deny for an agent action; detect and mask personal data; gate MCP server configurations.
- **Public interface.** `PolicyService.check(agent_name, tool_name, args) -> PolicyDecision`, `PolicyAction` (`ALLOW`, `CONFIRM`, `DENY`), `DEFAULT_RULES`; `PrivacyGuard.detect_pii()`, `anonymize()`, `has_pii()`, `should_process_locally()`; `check_server_config(cfg, allowlist)` and `MCP_ALLOWLIST` in [`mcp_policy.py`](../../vera/safety/mcp_policy.py).
- **Internal structure.** `PolicyService.check` evaluates `agent.tool` rules, then `agent.*` wildcards, then the `SafetySettings` denied, confirm and allowed lists, with `CONFIRM` as the default. No module under `vera/` calls `check_server_config` at cf9c673; it is a policy gate prepared for MCP use, specified by [`docs/mcp-tool-use-policy.md`](../mcp-tool-use-policy.md).
- **Dependencies.** S2.
- **Tests.** [`test_policy_service.py`](../../tests/unit/test_policy_service.py) (CI); [`tests/test_privacy_guard.py`](../../tests/test_privacy_guard.py) and [`tests/test_mcp_tool_use_policy.py`](../../tests/test_mcp_tool_use_policy.py) (not collected by CI).

### S13 Access control and network zones (`vera/rbac.py`, `vera/network_zones.py`)

- **Responsibility.** Classify each connection as LOCAL, LAN or WWW and apply the per-zone policy; manage local users, roles and an audit log.
- **Public interface.** `NetworkZone`, `classify_ip()`, `classify_request()`, `get_client_ip()`, `check_zone_access()`, `check_ws_zone_access()`, `ZoneRateLimiter`, `ZonePolicy`, `DEFAULT_POLICIES`, `PUBLIC_PATHS`, `get_zone_status()`; `RBACManager.create_user()`, `authenticate()`, `authenticate_api_key()`, `check_permission()`, `list_users()`, `update_role()`, `disable_user()`, `get_audit_log()`; `Role`, `ROLE_PERMISSIONS`.
- **Internal structure.** Zone checks run in `network_zone_middleware` (S4); users and audit entries are JSON under `data/rbac/`.
- **Dependencies.** S2, FastAPI request types.
- **Tests.** Root script [`test_zones_e2e.py`](../../test_zones_e2e.py) and [`tests_backup/test_rbac.py`](../../tests_backup/test_rbac.py); neither runs in CI.

### S14 Memory (`vera/memory/`)

- **Responsibility.** Give the pipeline conversational context and remember facts across sessions.
- **Public interface.** `MemoryVault` with `enrich(transcript, session_id) -> MemoryContext`, `store_interaction()`, `remember_fact()`, `recall_fact()`, `query()`, `load_session()`, `save_all()`, `get_stats()`; layers `WorkingMemory`, `EpisodicMemory` (`store`, `recall`, `save_to_disk`, `load_from_disk`), `SemanticMemory` (`remember`, `recall`, `search`, `forget`, `save`, `load`), `SecureVault`, `ConversationStore` (`save_turn`, `load_turns`, `list_sessions`, `delete_session`, `prune`); `OfflineEmbedder`; `extract_facts()`.
- **Internal structure.** Working memory keeps 20 turns by default; episodic memory keeps up to `MAX_EVENTS = 10_000` events in a FAISS `IndexFlatL2`; embeddings come from an Ollama embedding model when one answers, otherwise from a 384-dimension TF-IDF embedder (`_TFIDFEmbedder`), so the `embedding_model` setting is kept only for compatibility ([`episodic.py`](../../vera/memory/episodic.py)); semantic facts are a JSON map; the secure vault is Fernet-encrypted; conversation turns go to SQLite table `turns`.
- **Dependencies.** `faiss-cpu`, `numpy`, `cryptography`, `httpx`, S2, S10.
- **Tests.** [`test_working_memory.py`](../../tests/unit/test_working_memory.py), [`test_fact_extractor.py`](../../tests/unit/test_fact_extractor.py).

```mermaid
flowchart LR
  vault["MemoryVault"] --> wm["WorkingMemory (20 turns, process memory)"]
  vault --> ep["EpisodicMemory (FAISS IndexFlatL2)"]
  vault --> sem["SemanticMemory (semantic.json)"]
  vault --> sec["SecureVault (vault.enc, Fernet)"]
  vault --> conv["ConversationStore (conversations.db, table turns)"]
  ep --> emb["OfflineEmbedder: Ollama embedding or TF-IDF 384-d"]
  rag["RAGPipeline (vera/knowledge)"] --> emb
  rag --> kidx["FAISS index + metadata (data_dir/knowledge)"]
  parse["parse_document: pdf, docx, txt, csv"] --> chunk["chunk_text"]
  chunk --> rag
```

### S15 Knowledge base (`vera/knowledge/`)

- **Responsibility.** Ingest user documents and answer questions from them.
- **Public interface.** `RAGPipeline.ingest_document()`, `list_documents()`, `remove_document()`, `query(query, top_k=5)`; `parse_document()` (`parse_pdf`, `parse_docx`, `parse_txt`, `parse_csv`); `chunk_text()`, `DocumentChunk`; HTTP `/knowledge/*`.
- **Internal structure.** Stores under `KNOWLEDGE_DIR = settings.data_dir / "knowledge"`; shares `OfflineEmbedder` with S14 (diagram above).
- **Dependencies.** `faiss-cpu`, `PyPDF2`, `python-docx`, `chardet`, S10, S14.
- **Tests.** [`test_chunker.py`](../../tests/unit/test_chunker.py).

### S16 Emotional model (`vera/emotional/`)

- **Responsibility.** Estimate the user's mood and detect patterns over time.
- **Public interface.** `analyze_sentiment()`, `keyword_sentiment()`, `llm_sentiment()`, `SentimentResult`; `MoodTracker`, `MoodEntry`; `detect_patterns()`, `MoodPattern`.
- **Internal structure.** Mood history in `mood_history.json` under `settings.data_dir` (created in `build_graph`); pattern detectors for day of week, time of day, trend, recurring triggers and negative streaks.
- **Dependencies.** S10.
- **Tests.** [`test_sentiment_keywords.py`](../../tests/unit/test_sentiment_keywords.py).

### S17 Event bus (`vera/events/`)

- **Responsibility.** Decouple producers and consumers inside the process and feed UI streams.
- **Public interface.** `EventBus.subscribe()`, `unsubscribe()`, `publish()`, `publish_sync()`, `start()`, `stop()`, `get_recent_events()`; `EventType` (16 values from `SPEECH_START` to `ERROR`); `emit_pipeline_event(node, status, **data)`.
- **Internal structure.** An asyncio queue drained by a dispatcher task; a bounded deque of recent events.
- **Dependencies.** Standard library.
- **Tests.** [`test_event_bus.py`](../../tests/unit/test_event_bus.py).

### S18 Proactive scheduler (`vera/scheduler.py`)

- **Responsibility.** Run periodic checks and push notifications without a user request.
- **Public interface.** `ProactiveScheduler.start()`, `stop()`, `add_notification_handler()`.
- **Internal structure.** Seven loops always start (`_reminder_loop`, `_calendar_loop`, `_stock_alert_loop`, `_daily_briefing_loop`, `_scheduled_tasks_loop`, `_content_publisher_loop`, `_spending_alert_loop`); eight start when their settings are on (`_job_scan_loop`, `_morning_plan_loop`, `_break_reminder_loop`, `_digest_loop`, `_daily_review_reminder_loop`, `_mood_check_loop`, `_ticket_scan_loop`, `_channel_monitor_loop`). All state is JSON under the module constant `DATA_DIR` ([`docs/scheduler-coverage-scoping.md`](../scheduler-coverage-scoping.md)).
- **Dependencies.** S2, S6 tool modules (imported inside functions), S21, S22.
- **Tests.** [`test_scheduler.py`](../../tests/unit/test_scheduler.py), [`test_scheduler_s3.py`](../../tests/unit/test_scheduler_s3.py), [`test_scheduler_s4.py`](../../tests/unit/test_scheduler_s4.py), [`test_scheduler_s5.py`](../../tests/unit/test_scheduler_s5.py), [`test_scheduler_alerts.py`](../../tests/unit/test_scheduler_alerts.py), [`test_reminder_utc_offset.py`](../../tests/unit/test_reminder_utc_offset.py).

### S19 Voice perception (`vera/perception/`)

- **Responsibility.** Turn microphone audio into transcripts for the CLI voice loop and the voice WebSocket.
- **Public interface.** `AudioStream.start()`, `stop()`; `VoiceActivityDetector` (`VADState`, `VADResult`); `SpeechToText`; `WakeWordDetector`; `VoiceSession` with `SessionState` `LISTENING`, `ACTIVE`, `PROCESSING`.
- **Internal structure.** `sounddevice` capture at 16 kHz, `webrtcvad` segmentation, `faster-whisper` transcription; the wake word is detected by transcribing short segments and fuzzy-matching the phrase ([`docs/hub-voice-split-scoping.md`](../hub-voice-split-scoping.md) section 1).
- **Dependencies.** Optional `voice` extra in [`pyproject.toml`](../../pyproject.toml).
- **Tests.** [`test_vad_buffer.py`](../../tests/unit/test_vad_buffer.py); `audio_stream.py` and `vad.py` are omitted from coverage in `pyproject.toml`.

```mermaid
flowchart LR
  mic["AudioStream (sounddevice, 16 kHz)"] --> vad["VoiceActivityDetector (webrtcvad)"]
  vad --> ww{"wake word enabled?"}
  ww -->|"yes"| wwd["WakeWordDetector (STT + fuzzy match)"]
  ww -->|"no"| stt
  wwd --> sess["VoiceSession LISTENING to ACTIVE"]
  sess --> stt["SpeechToText (faster-whisper)"]
  stt --> brain["VeraBrain.process(voice_mode=True)"]
  brain --> tts["TextToSpeech: pyttsx3 or edge-tts"]
```

### S20 Action (`vera/action/`)

- **Responsibility.** Speak responses and run generic tool executions with an audit list.
- **Public interface.** `TextToSpeech`, `get_tts_engine()`, `TTSEngine` protocol, `LocalTTSEngine` (pyttsx3), `EdgeTTSEngine` (edge-tts); `play_activation_chime()`; `ToolExecutor.execute_tool()`, `get_audit_log()`, `ToolResult`.
- **Internal structure.** Three modules; `edge-tts` is a network service call when selected ([`docs/hub-voice-split-scoping.md`](../hub-voice-split-scoping.md)).
- **Dependencies.** Optional `voice` extra.
- **Tests.** None in `tests/`; `chime.py` is omitted from coverage.

### S21 Messaging (`vera/messaging.py`, `vera/messaging/`)

- **Responsibility.** Receive chat-platform events and send notifications.
- **Public interface.** `handle_slack_event()`, `send_slack_notification()`, `fetch_channel_history()`, `fetch_channel_info()`, `get_user_info()`, `handle_discord_interaction()`, `send_discord_message()`, `handle_telegram_update()`, `send_telegram_message()`, `broadcast_notification()`; `WhatsAppManager`, `WhatsAppTwilio`, `WhatsAppWebJS`, `get_whatsapp()`.
- **Internal structure.** The WhatsApp Web path talks to a separate Node process, [`whatsapp_bridge.js`](../../vera/messaging/whatsapp_bridge.js), built on `whatsapp-web.js` and `express` (installed by hand per its header; not in any manifest).
- **Dependencies.** `httpx`, S3.
- **Tests.** None in `tests/`.

### S22 Monitoring (`vera/monitoring/`)

- **Responsibility.** Count requests, model calls, agent dispatches and scheduler runs; raise alerts; report health.
- **Public interface.** `metrics` (`MetricsCollector`: `record_request`, `record_llm_call`, `record_scheduler_run`, `record_agent_dispatch`, `get_metrics`, `get_request_error_rate`, `get_llm_error_rate`, `get_scheduler_consecutive_failures`); `AlertManager.get_alerts()`; `deep_health_check(brain)`; HTTP `/metrics`, `/alerts`, `/health`.
- **Internal structure.** In-memory counters; no exporter to an external monitoring system.
- **Dependencies.** `psutil`, S3.
- **Tests.** [`test_health.py`](../../tests/unit/test_health.py), [`test_request_error_rate_window.py`](../../tests/unit/test_request_error_rate_window.py), [`test_scheduler_alerts.py`](../../tests/unit/test_scheduler_alerts.py).

### S23 Utilities (`vera/utils/`)

- **Responsibility.** Shared helpers for setup wizards and desktop dialogs.
- **Public interface.** `update_env_file(key, value, env_path)`, `read_env_value()`; `run_in_gui_thread(fn, *args, timeout)`.
- **Internal structure.** Two modules; the GUI runner keeps one tkinter window at a time on a daemon thread.
- **Dependencies.** Standard library (`tkinter`).
- **Tests.** Only [`tests_backup/test_env_writer.py`](../../tests_backup/test_env_writer.py) and [`tests_backup/test_gui.py`](../../tests_backup/test_gui.py).

### S24 Web UI (`vera/static/`)

- **Responsibility.** Browser front end served at `/` and `/static`.
- **Public interface.** [`index.html`](../../vera/static/index.html), PWA [`manifest.json`](../../vera/static/manifest.json) and service worker [`sw.js`](../../vera/static/sw.js); separate pages [`diagrams.html`](../../vera/static/diagrams.html) and [`code-viewer.html`](../../vera/static/code-viewer.html).
- **Internal structure.** Vanilla JavaScript modules: `app.js` (chat over `/ws`), `face.js` (avatar), `agents-view.js`, `pipeline-view.js`, `listener.js`, `waveform.js`, `gesture-engine.js`, `graphify.js`, `geolocation.js`, `i18n.js`, `diagram-viewer.js`, `code-viewer.js`; vendored [`lib/three.min.js`](../../vera/static/lib/three.min.js) (three.js revision 162, MIT).
- **Dependencies.** S4.
- **Tests.** None.

### S25 Location helpers (`evera/location/`, `navigation/`)

- **Responsibility.** Reverse geocoding through the OpenStreetMap Nominatim API.
- **Public interface.** `OSMNominatimClient.reverse_geocode(lat, lon)` ([`osm_client.py`](../../evera/location/osm_client.py)); `VeraGeolocator` ([`geolocator.py`](../../navigation/geolocator.py)).
- **Internal structure.** Two single-file packages outside `vera/`; `pyproject.toml` packages only `vera*`, so neither ships in the wheel. No module under `vera/` imports either; the `/location/*` routes in S4 do not use them.
- **Dependencies.** `urllib.request` (`osm_client.py`); `requests` (`geolocator.py`), which neither Python manifest declares.
- **Tests.** [`test_osm_client.py`](../../tests/unit/test_osm_client.py) covers `OSMNominatimClient`; [`tests/functional/test_gps_client.py`](../../tests/functional/test_gps_client.py) asserts on a constant string and imports neither module.

### S26 Desktop shell (`electron/`)

- **Responsibility.** Package the backend and web UI as a desktop application.
- **Public interface.** IPC channels `window:minimize`, `window:maximize`, `window:close`, `notify`, `get-version`, `get-backend-status`, `restart-backend`; the `veraDesktop` bridge exposed by [`preload.js`](../../electron/preload.js); global shortcut `CommandOrControl+Shift+V`.
- **Internal structure.** [`main.js`](../../electron/main.js): `startBackend()` spawns the PyInstaller `vera-server` executable or Python, `waitForBackend()` polls it, `createSplashWindow()`, `createWindow()`, `createTray()`, `openDiagramWindow()`, `openCodeViewerWindow()`, `stopBackend()`. electron-builder targets NSIS, DMG, AppImage and deb ([`package.json`](../../electron/package.json), app ID `com.vera.desktop`).
- **Dependencies.** `electron`, `electron-builder`; S4, S31.
- **Tests.** None.

### S27 VS Code extension (`vscode-extension/`)

- **Responsibility.** Bring chat, code actions and inline completion into the editor.
- **Public interface.** Commands `evera.chat`, `evera.explainCode`, `evera.fixCode`, `evera.generateCode`, `evera.reviewCode`, `evera.addToKnowledge`, `evera.switchModel`, `evera.switchMode`, `evera.openDashboard`; views `evera.chatView`, `evera.modelsView`, `evera.agentsView`; settings `evera.serverUrl`, `evera.apiKey`, `evera.mode`, `evera.model`, `evera.autoReview`, `evera.inlineCompletions`, `evera.streamResponses` ([`package.json`](../../vscode-extension/package.json)).
- **Internal structure.** [`extension.ts`](../../vscode-extension/src/extension.ts), [`apiClient.ts`](../../vscode-extension/src/apiClient.ts), [`chatViewProvider.ts`](../../vscode-extension/src/chatViewProvider.ts), [`agentsViewProvider.ts`](../../vscode-extension/src/agentsViewProvider.ts), [`modelsViewProvider.ts`](../../vscode-extension/src/modelsViewProvider.ts), [`inlineCompletionProvider.ts`](../../vscode-extension/src/inlineCompletionProvider.ts).
- **Dependencies.** VS Code API `^1.85.0`; S4.
- **Tests.** None.

### S28 Browser extension (`extension/`)

- **Responsibility.** Page-level actions (summarise, translate, rewrite, explain, grammar) and a side panel.
- **Public interface.** Manifest V3 "eVera AI Copilot" with permissions `activeTab`, `contextMenus`, `sidePanel`, `storage`, `notifications` ([`manifest.json`](../../extension/manifest.json)); calls `POST {serverUrl}/extension/{action}`.
- **Internal structure.** [`background.js`](../../extension/background.js), [`content.js`](../../extension/content.js), popup, side panel and options pages.
- **Dependencies.** S4.
- **Tests.** None; no CI job builds or packages it.

### S29 Mobile, automotive and wearable clients (`mobile/`)

- **Responsibility.** Phone, car and watch front ends for the backend; [`README.md`](../../README.md) describes the mobile app as incomplete.
- **Public interface.** React Native screens [`ChatScreen.tsx`](../../mobile/src/screens/ChatScreen.tsx) and [`SettingsScreen.tsx`](../../mobile/src/screens/SettingsScreen.tsx); services [`api.ts`](../../mobile/src/services/api.ts) (REST and `/ws/mobile`), [`voice.ts`](../../mobile/src/services/voice.ts), [`notifications.ts`](../../mobile/src/services/notifications.ts), [`permissions.ts`](../../mobile/src/services/permissions.ts).
- **Internal structure.** Android modules `app`, `automotive` (`VeraCarAppService`, `VeraCarScreen`, `VeraAutoClient`) and `wear` (`WearMainActivity`, `VeraTile`, `VeraWearClient`); iOS CarPlay scene (`CarPlaySceneDelegate.swift`, `VeraCarPlayClient.swift`). Android build settings in [`mobile/android/build.gradle`](../../mobile/android/build.gradle): compile and target SDK 34, minimum SDK 23, Android Gradle plugin 8.2.2, Kotlin 1.9.22.
- **Dependencies.** React Native 0.73.4 and the packages in [`mobile/package.json`](../../mobile/package.json); S4.
- **Tests.** None.

### S30 Container and hosted deployment

- **Responsibility.** Build and run the backend as a container, alone or behind nginx with certificates and a local Ollama.
- **Public interface.** `docker-entrypoint.sh` commands `server`, `text`, `cli`, `both`, `test`, `benchmark`, `shell`, `migrate`; `Makefile` targets (`build`, `up`, `down`, `logs`, `test`, `bench`, `prod-up`, `staging-up`, `staging-test`, `health` and others).
- **Internal structure.** Two-stage [`Dockerfile`](../../Dockerfile) on `python:3.12-slim` (runs as user `vera`, `EXPOSE 8000`, tini entrypoint, health check on `/health`); compose services `vera`, `nginx`, `certbot`, `ollama`, `ollama-pull` with volumes `vera-data` and `ollama-models` and networks `evera-internal` and `evera-public` ([`docker-compose.yml`](../../docker-compose.yml)); production and staging overrides; [`deploy/nginx/conf.d/evera.conf`](../../deploy/nginx/conf.d/evera.conf) names `evera.embeddedos.org` and `evera-api.embeddedos.org`. Whether a hosted instance runs is not verified. [`vercel.json`](../../vercel.json) disables Vercel builds.
- **Dependencies.** Container images listed in [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md).
- **Tests.** `make staging-test` runs [`test_zones_e2e.py`](../../test_zones_e2e.py) against staging; not run in CI.

### S31 Desktop packaging and installers

- **Responsibility.** Produce the frozen backend and set up developer machines.
- **Public interface.** `python build_backend.py [--clean]` with [`vera.spec`](../../vera.spec); `python deploy.py [--desktop] [--mobile] [--platform]`; `setup.sh`, `install.sh`, `setup_vera.py [--minimal] [--check]`, `scripts/setup.ps1`, `scripts/build_windows.ps1`; `generate_icons.py` (placeholder icons).
- **Internal structure.** Scripts only; CI calls `build_backend.py` and electron-builder in the tag jobs (see [EXECUTION-FLOW.md](EXECUTION-FLOW.md)).
- **Dependencies.** `pyinstaller`, Node, S26.
- **Tests.** None.

### S32 CI workflows and repository policy

- **Responsibility.** Test, build and release automation and contribution policy.
- **Public interface.** [`evera.yml`](../../.github/workflows/evera.yml) jobs `test`, `build-windows`, `build-macos`, `build-linux`, `build-android`, `build-ios`, `build-vscode`, `release`; [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) job `policy`; [`dependabot.yml`](../../.github/dependabot.yml); [`PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md).
- **Internal structure.** Described in [EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow).
- **Dependencies.** GitHub Actions; `.github` reusable `linked-issue-policy.yml`.
- **Tests.** Not applicable.

### S33 Test suites (`tests/`)

- **Responsibility.** Automated tests for the backend.
- **Public interface.** `pytest` with `asyncio_mode = "auto"` and `testpaths = ["tests"]` ([`pyproject.toml`](../../pyproject.toml)); shared fixtures in [`tests/conftest.py`](../../tests/conftest.py).
- **Internal structure.** `tests/unit/` (41 test files), `tests/functional/` (2), `tests/performance/` (1), `tests/simulation/` (1), and three files directly under `tests/`. The functional, performance and simulation files hold one to two test functions each that assert on constants and import no eVera module ([`test_functional_e2e.py`](../../tests/functional/test_functional_e2e.py), [`test_performance_benchmarks.py`](../../tests/performance/test_performance_benchmarks.py), [`test_emulation_simulation.py`](../../tests/simulation/test_emulation_simulation.py)).
- **Dependencies.** `pytest`, `pytest-asyncio`, `pytest-cov`.
- **Tests.** Which suites CI runs is in [EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow).

### S34 Archived tests (`tests_backup/`)

- **Responsibility.** None at cf9c673; 51 older test files (for example `test_graph.py`, `test_router.py`, `test_rbac.py`, `test_safety.py`, `test_voice_server.py`) kept in the tree.
- **Public interface.** None; outside `testpaths` and not run by CI.
- **Dependencies.** Same as S33.
- **Tests.** Not applicable.

### S35 Root verification scripts

- **Responsibility.** Manual checks run by developers.
- **Public interface.** `python verify.py` (syntax, import and other pre-push checks), `python validate_e2e.py` (mocked end-to-end validation, banner "v0.8.0"), `python run_all_tests.py` (runs `pytest` on unit, functional, performance and simulation), `python audit.py` (project audit, banner "v0.5.1"), `test_api_e2e.py`, `test_zones_e2e.py`, `test_features.py` (HTTP checks against `http://localhost:8000`).
- **Internal structure.** Stand-alone scripts; [`tests/test_audit_tool_count.py`](../../tests/test_audit_tool_count.py) is a regression test for `audit.py`.
- **Dependencies.** S3, S4.
- **Tests.** Not run by CI.

### S36 Documentation collection

- **Responsibility.** User, developer, API and design documentation and the published site.
- **Public interface.** MkDocs site configured by [`mkdocs.yml`](../../mkdocs.yml) (`site_url` `https://embeddedos-org.github.io/eVera/`); Doxygen configuration [`docs/Doxyfile`](../Doxyfile) and [`docs/doxygen_main_page.md`](../doxygen_main_page.md); [`docs/manifest.json`](../manifest.json); [`llms.txt`](../../llms.txt) and [`llms-full.txt`](../../llms-full.txt).
- **Internal structure.** Guides ([`getting_started.md`](../getting_started.md), [`configuration.md`](../configuration.md), [`development.md`](../development.md), [`faq.md`](../faq.md), [`agents.md`](../agents.md), [`api_reference.md`](../api_reference.md), [`mobile_protocol.md`](../mobile_protocol.md), [`security.md`](../security.md)); design notes reconciled in [README.md](README.md#in-repository-design-documents-and-local-adrs); a book in [`docs/book/`](../book) (`book.md`, `references.bib`, `ieee.csl`, images); a wiki in [`docs/wiki/`](../wiki); a static site in [`docs/site/`](../site); screenshots and a marketing video in `docs/screenshots/` and `docs/videos/`; [`docs/generate_diagrams.py`](../generate_diagrams.py) renders [`docs/diagrams.md`](../diagrams.md) with mermaid-cli. Root guides: [`README.md`](../../README.md), [`INSTALL.md`](../../INSTALL.md), [`SETUP_GUIDE.md`](../../SETUP_GUIDE.md), [`DEPLOYMENT.md`](../../DEPLOYMENT.md), [`DISTRIBUTION.md`](../../DISTRIBUTION.md), [`TESTING.md`](../../TESTING.md), [`SECURITY.md`](../../SECURITY.md), [`SECURITY-STANDARDS.md`](../../SECURITY-STANDARDS.md), [`CONTRIBUTING.md`](../../CONTRIBUTING.md), [`CHANGELOG.md`](../../CHANGELOG.md), [`RELEASE_NOTES_v0.9.0.md`](../../RELEASE_NOTES_v0.9.0.md).
- **Dependencies.** `doxypypy` for Doxygen ([`docs/requirements.txt`](../requirements.txt)); the MkDocs theme `material` named in `mkdocs.yml` is not pinned in the repository.
- **Tests.** No CI job builds the site.

### S37 Engineering-agent scaffold

- **Responsibility.** Working rules for coding agents and contributors (modes, orchestration roles, verification states `PASS`, `FAIL`, `NOT RUN`, `UNKNOWN`).
- **Public interface.** Role prompts [`.ai/architect.md`](../../.ai/architect.md) to [`.ai/testing.md`](../../.ai/testing.md) (10 files); [`AGENTS.md`](../../AGENTS.md), [`CLAUDE.md`](../../CLAUDE.md); [`ORCHESTRATION.md`](../../ORCHESTRATION.md) and [`MODES.md`](../../MODES.md) (marked "generated: eos-ai-scaffold"); [`TASKS.md`](../../TASKS.md), [`MEMORY.md`](../../MEMORY.md), [`HANDOFF.md`](../../HANDOFF.md), [`QUALITY.md`](../../QUALITY.md), [`VERIFY.md`](../../VERIFY.md).
- **Internal structure.** Documents only. These govern engineering agents in zone Z5 (register V1034), not eVera's runtime agents.
- **Dependencies.** None.
- **Tests.** Not applicable.

### S38 Promotional media (`promo/`)

- **Responsibility.** Generate narration ([`generate_audio.py`](../../promo/generate_audio.py), edge-tts) and a promo scene ([`promo_scene.py`](../../promo/promo_scene.py)).
- **Public interface.** Scripts only; excluded from `ruff` (`exclude = ["promo/"]` in `pyproject.toml`).
- **Internal structure.** The narration segments in `generate_audio.py` describe a formal-verification product (model checking, SMT, TLA+) rather than this repository; see the Gaps table.
- **Dependencies.** `edge-tts`.
- **Tests.** Not applicable.

## Extension points

- **Agents.** Subclass `BaseAgent` and `Tool` in [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py) and register in `AGENT_REGISTRY` ([`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py)); add an execution tier in `TierRouter._agent_tier` and intents in `INTENT_AGENT_MAP` ([`vera/brain/router.py`](../../vera/brain/router.py)).
- **Plugins.** Drop a module in [`plugins/`](../../plugins); template [`plugins/_example_plugin.py`](../../plugins/_example_plugin.py); loader [`vera/brain/plugins.py`](../../vera/brain/plugins.py).
- **Models and providers.** Add `ModelConfig` entries in [`vera/providers/models.py`](../../vera/providers/models.py); endpoints and keys come from `LLMSettings` in [`config.py`](../../config.py).
- **Policy rules.** `DEFAULT_RULES` in [`vera/safety/policy.py`](../../vera/safety/policy.py) plus the lists in `SafetySettings` ([`config.py`](../../config.py)).
- **Workflows and crews.** Stored workflow definitions ([`vera/brain/workflow.py`](../../vera/brain/workflow.py)) and crew strategies ([`vera/brain/crew.py`](../../vera/brain/crew.py)).
- **Clients.** Any HTTP or WebSocket client of [`vera/app.py`](../../vera/app.py).

## Current state

The backend is one Python process that holds every component in memory, with `VeraBrain` as a process-wide singleton ([`vera/core.py`](../../vera/core.py)). Tool execution happens inside that process, governed by the local policy service and operating mode. Clients are thin and reach the backend over HTTP and WebSocket. There is no separate agent worker, no unit manifest and no component that emits EC14 artifacts. The repository also contains its own workflow engine, scheduler, memory and retrieval stores, model-provider routing and chat-platform connectors; the organisation design assigns each of those roles to another repository (see Gaps and the [traceability table](README.md#design-flow-traceability)).

Interface defaults differ between client and server: the VS Code extension's `evera.serverUrl` default is `http://localhost:8765` ([`vscode-extension/package.json`](../../vscode-extension/package.json)), while the server's default port is 8000 (`ServerSettings` in [`config.py`](../../config.py); `EXPOSE 8000` in [`Dockerfile`](../../Dockerfile)).

## Target state (v10.2.1)

- An agent registry that records version, owner, purpose, prompt, model, tools, permissions, memory and retention, budgets, approval and evaluation (`architecture.md` §5.4 "Agents"; AO01) and is exported as the EC14 agent manifest.
- A proposal interface: agents emit typed requests to the durable workflow (OD-9) rather than acting; approval is bound to the actual arguments (EC14 minimum semantics; `architecture.md` §5.2 "Agent tools"; flow F13).
- Context from eDB through a bounded authorized view (flow F12; EC14), scoped tools through MCP or a typed local API with allowlisted schemas (`architecture.md` §5.2; AO07).
- Inherited task budgets and durable task state, checkpoints, cancellation and unknown-result reconciliation (AO02, AO04).
- Separate identity and isolation as an `eos-agentd` unit in Z3 (EI14; AO05); model calls through eAI and eLLM (EC11, EI20).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No agent registry export or EC14 agent manifest | `AGENT_REGISTRY` in [`vera/brain/agents/__init__.py`](../../vera/brain/agents/__init__.py) holds instances only; contract index EC14 `current_schema_ref` "none" | EI14 |
| No proposal (typed request) interface toward workflow and policy | [`vera/brain/graph.py`](../../vera/brain/graph.py) `agent_node` calls `agent.run(state)`; ADR-207 clause 2, flow F13 and end-to-end stage 10 require agents to propose only | EI14 |
| Task budgets are not modelled beyond a fixed tool-loop bound | `MAX_TOOL_LOOPS = 5` in [`vera/brain/agents/base.py`](../../vera/brain/agents/base.py); EC14 task budget; AO04 | EI14 |
| Agent runtime, workflow engine, scheduler and connectors overlap roles the design gives eFlow and eSyncBridge-Agents, and the design does not say which parts stay in eVera | S6, S7, S18, S21 above; ADR-207 clauses 3 and 4 ("agent user interface in eVera", "agent code to eFlow"); register J10, I14, AO01, AO02, K08; catalog "Durable workflow" and "Enterprise" | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Local memory and retrieval stores have no place in the context-fabric design | S14, S15 above; catalog "Context fabric" (eDB/eSec/eFlow); register AO03, J11, V1019; flow F12; EC14 names eDB as context co-producer | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Model-provider routing is a second path beside eAI and eLLM | S10 above; ADR-207 clause 3; EC11; register V1018 (eAI/eFlow); EI20 does not list eVera | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| No named component owner or backup | [`CODEOWNERS`](../../CODEOWNERS) has one team entry | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| VS Code extension default server URL does not match the server default port | [`vscode-extension/package.json`](../../vscode-extension/package.json) `http://localhost:8765`; [`config.py`](../../config.py) port 8000 | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Promotional narration describes a different product | [`promo/generate_audio.py`](../../promo/generate_audio.py) `SEGMENTS` (formal verification, SMT, TLA+); ADR-208 clause 6 and register V1032 (claims follow evidence) | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Two location packages sit outside the shipped package and are not used by the backend | [`evera/location/osm_client.py`](../../evera/location/osm_client.py), [`navigation/geolocator.py`](../../navigation/geolocator.py) (docstring "autonomous vehicle navigation"); `include = ["vera*"]` in [`pyproject.toml`](../../pyproject.toml) | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
