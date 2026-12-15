# eVera

[![Build](https://img.shields.io/github/actions/workflow/status/embeddedos-org/eVera/ci.yml?branch=master&style=for-the-badge&label=CI)](https://github.com/embeddedos-org/eVera/actions)
[![License](https://img.shields.io/badge/license-MIT-green?style=for-the-badge)](LICENSE)

eVera is a local-first, multi-agent personal AI assistant. A Python/FastAPI
backend routes each request to a specialized agent, runs on local models
(Ollama, LM Studio, Jan, llama.cpp) or on cloud LLMs, and serves a web UI with a
3D avatar and browser voice output. Electron desktop, VS Code, browser-extension
and mobile clients connect to the same backend.

## Status

**Beta / experimental.** Not production-ready.

- Package version in `pyproject.toml`: **3.0.1** (classifier `Development Status :: 4 - Beta`).
- The newest GitHub release tag is `v3.0.1`. The release currently marked
  *Latest* is `v2.3.0`. **No installer binaries are attached to the v2.x or v3.x
  releases** (the v3.x releases only carry a promo video). A few older releases
  (`v0.9.0`, `v1.0.3`) have 0.9.0-era desktop installers that are far behind the
  current code. The CI workflow has jobs to build installers on `v*` tags (see
  [CI](#ci)), but you should install from source for now.
- The Python test suite runs in CI on Python 3.11 and 3.12 on Ubuntu, macOS and
  Windows ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).
- The backend can take real actions on your computer and network (shell,
  mouse/keyboard, files, SSH). Use it on a machine you control. Before you expose
  the server beyond `localhost`, set an API key (`VERA_SERVER_API_KEY`) and review
  [docs/security.md](docs/security.md).
- Maturity differs by surface:

| Surface | Location | State |
|---|---|---|
| Backend + web UI (PWA) | `vera/`, `main.py` | Main, actively developed surface |
| Desktop app (Electron) | `electron/` | Wraps the backend. Built by CI on tags. |
| VS Code extension | `vscode-extension/` | Version 1.0.0. Built by CI on tags. |
| Browser extension (Manifest V3) | `extension/` | Version 1.0.0. No CI job. |
| Mobile (React Native) | `mobile/` | Incomplete. JS/TS app source, partial Android Gradle modules (phone, Android Auto, Wear OS), iOS CarPlay Swift files only. There is no complete Xcode project. |

## What it does

### Operating modes

Three modes control which agents and LLM providers are allowed. The default is
`local`. You can switch with `VERA_OPERATING_MODE=local|lan|www`, with
`POST /mode`, or with the selector in the web UI header
([`vera/operating_mode.py`](vera/operating_mode.py)).

| Mode | Allowed LLM providers | Notes |
|---|---|---|
| **LOCAL** | Ollama, LM Studio, Jan, llama.cpp | No internet needed. Only an allow-list of 18 agents runs (companion, coder, computer use, writer, planner and others). Internet agents such as browser, research, finance and travel are blocked. |
| **LAN** | LOCAL providers + LAN-hosted model servers | Adds the network, DevOps, database, automation and cybersecurity agents (23 in total). |
| **WWW** | All configured providers, including cloud | All agents available |

Provider lists come from `ZONE_PROVIDER_POLICY` in
[`vera/providers/models.py`](vera/providers/models.py). Separately, the server
classifies incoming connections as local, LAN or WWW. Each zone has its own
authentication and rate-limit settings (`vera/network_zones.py`, `config.py`).

### Agents and tools

- **41 agents registered by default** in
  [`vera/brain/agents/__init__.py`](vera/brain/agents/__init__.py). They cover
  companion chat, coding, git, writing, planning, calendar, research, browser
  automation, computer use, data analysis, spreadsheets, PDF, presentations,
  diagrams, translation, education, music, finance, shopping, travel, social
  media, DevOps, cybersecurity, databases, APIs, networking/LAN, and more.
- **Optional agents**, enabled through config: mobile control, job hunter,
  Jira + work pilot, and media factory.
- **Plugins** load from `plugins/` (example: `plugins/_example_plugin.py`; the
  repo ships `plugins/live_trading.py`).
- About **320 tool classes** across agents and plugins, as counted by `python audit.py`.
- Multi-agent crews ([`vera/brain/crew.py`](vera/brain/crew.py)) and a workflow
  engine ([`vera/brain/workflow.py`](vera/brain/workflow.py)).
- A rule-based safety policy decides whether each action is allowed, needs
  confirmation, or is denied ([`vera/safety/policy.py`](vera/safety/policy.py)).
  There is also a PII/privacy guard (`vera/safety/privacy.py`).

### Models and routing

- [`vera/providers/models.py`](vera/providers/models.py) defines **159 model
  entries across 12 providers**. 123 of them are offline (Ollama, LM Studio,
  Jan, llama.cpp). The cloud providers are OpenAI, Anthropic, Google Gemini,
  Groq, Mistral, DeepSeek, Together and Perplexity. Calls go through LiteLLM.
- A virtual router ([`vera/providers/virtual_router.py`](vera/providers/virtual_router.py))
  picks a model by task type. It checks whether each model is available and
  falls back to the next candidate. First-choice candidates:

| Task | First offline candidate | Cloud candidates (WWW mode only) |
|---|---|---|
| Fast / chat | `qwen3:0.6b` | `gpt-4o-mini`, `claude-3-5-haiku`, `gemini-2.0-flash` |
| Coding | `qwen2.5-coder:7b` | `gpt-4o`, `claude-3-5-sonnet`, `gpt-4.1` |
| Reasoning / math | `qwq:32b` | `gpt-4o`, `gemini-2.5-pro`, `gpt-4.1`, `o3-mini` (math: `gemini-2.5-pro`, `o3-mini`) |
| Vision | `llava:13b` | `gpt-4o`, `gemini-2.0-flash` |
| Long context | `llama3.3:70b` | `claude-3-5-sonnet`, `gemini-2.5-pro` |
| Embedding | `mxbai-embed-large` | none (offline only) |

### Memory and knowledge

- Working, episodic, semantic and fact memory, plus an encrypted vault
  (`vera/memory/`).
- RAG knowledge base with document parsers and a chunker (`vera/knowledge/`).
- Mood and sentiment tracking (`vera/emotional/`).
- A scheduler with background loops: reminders, briefings, alerts and digests
  (`vera/scheduler.py`).

### Interfaces

- **Web UI / PWA** (`vera/static/`) with a manifest and a service worker.
  - Three.js 3D avatar (`face.js`) with idle, thinking, speaking, happy,
    excited, sad, error and listening states. It falls back to a 2D canvas face
    when WebGL is unavailable.
  - Voice output uses the browser's speech-synthesis voices, which you pick in a
    voice selector.
- **Server**: FastAPI with REST endpoints plus WebSockets at `/ws`, `/ws/voice`
  and `/ws/mobile` (`vera/app.py`). Health check at `/health`.
- **Voice loop** on the host (`--mode cli`): microphone, VAD, STT
  (faster-whisper), brain, TTS (`vera/perception/`, `vera/action/`). Needs the
  `voice` extra.
- **Messaging** (`vera/messaging.py`, `vera/messaging/`):
  - Slack, Discord and Telegram webhook handlers.
  - WhatsApp, either through a local `whatsapp-web.js` bridge or through Twilio.
- **VS Code extension** (`vscode-extension/`):
  - Commands: Open Chat, Explain Selected Code, Fix Selected Code, Generate Code
    from Comment, Review This File, Add File to Knowledge Base, Switch AI Model,
    Switch Operating Mode, Open Dashboard.
  - Inline completion provider.
  - Default keys: `Ctrl/Cmd+Shift+E` opens chat. With a selection,
    `Ctrl/Cmd+Shift+X` explains and `Ctrl/Cmd+Shift+F` fixes.
- **Browser extension** (`extension/`): popup, side panel and text actions
  against any eVera server.

## Where it fits in EoS

In the EmbeddedOS architecture design, eVera is an optional service in the
services tier (agents and workflows layer). The planned role is an isolated,
untrusted agent worker (`eos-agentd`) in agent-enabled EoS profiles only. It
gets only the tool calls it is granted, and it is never a safety supervisor.
This integration is a design target; this repository does not contain
`eos-agentd` code.

## Quick start

### Install from source (Linux / macOS)

```bash
git clone https://github.com/embeddedos-org/eVera.git
cd eVera
bash setup.sh                 # options: --minimal, --no-ollama, --build-desktop
source .venv/bin/activate
python main.py --mode server  # then open http://localhost:8000
```

`setup.sh` does the following:

- Checks for Python 3.11+ and creates `.venv`.
- Installs the Python requirements.
- Installs system packages with `apt`/`dnf`/`pacman` (uses `sudo`) or `brew`.
  These include tesseract, ffmpeg, portaudio and, on Linux, xdotool.
- Installs Playwright Chromium (skipped with `--minimal`).
- Installs Ollama and, if no models are present yet, pulls `qwen3:0.6b`
  (skipped with `--no-ollama`).
- Installs Node.js 20 if needed, then Electron npm dependencies.

The script needs network access.

A remote installer exists (`install.sh`). It clones the branch `main` by
default, but this repository's default branch is `master`. Set `EVERA_BRANCH`
when you use it:

```bash
curl -fsSL https://raw.githubusercontent.com/embeddedos-org/eVera/master/install.sh | EVERA_BRANCH=master bash
```

### Windows

```powershell
git clone https://github.com/embeddedos-org/eVera.git
cd eVera
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

### Docker

```bash
make build   # docker compose build
make up      # starts eVera and the services in docker-compose.yml
make health  # checks /health and Ollama
```

### Run modes

`python main.py --mode <mode>` (default: `text`):

| Mode | What runs |
|---|---|
| `text` | Text in/out in the terminal (no mic/speaker) |
| `cli` | Voice loop: mic → VAD → STT → brain → TTS |
| `server` | FastAPI server with REST, WebSocket and web UI |
| `both` | Voice loop and server together |
| `all` | Voice, server and CLI text together |

### Offline models

```bash
ollama pull qwen3:0.6b        # smallest; the default pulled by setup.sh
ollama pull qwen3:8b          # general use
ollama pull qwen2.5-coder:7b  # coding
```

eVera also talks to LM Studio (port 1234), Jan (port 1337) and llama.cpp
`llama-server` (port 8080) on their default ports.

### Tests

```bash
pip install -e ".[dev]"
pytest tests/unit/ -v         # what CI runs first
pytest tests/functional/ -v
ruff check .
```

`tests/` contains unit, functional, performance and simulation tests, about 435
test functions in 46 files (counted from source; this is not a pass count).
Extra checks: `python audit.py` (project inventory) and `python verify.py`.

## Configuration

Settings are Pydantic models in [`config.py`](config.py), read from environment
variables. `config.py` also points pydantic-settings at `.env` (copy
[`.env.example`](.env.example)). `VERA_OPERATING_MODE` is read directly from the
process environment by `vera/operating_mode.py`, so set it as a real environment
variable. Common variables:

| Variable | Default | Description |
|---|---|---|
| `VERA_OPERATING_MODE` | `local` | `local`, `lan` or `www` |
| `VERA_LLM_OLLAMA_URL` | `http://localhost:11434` | Ollama server |
| `VERA_LLM_LM_STUDIO_URL` | `http://localhost:1234` | LM Studio server |
| `VERA_LLM_JAN_URL` | `http://localhost:1337` | Jan server |
| `VERA_LLM_LLAMACPP_URL` | `http://localhost:8080` | llama.cpp server |
| `VERA_LLM_OPENAI_API_KEY` | empty | OpenAI (optional) |
| `VERA_LLM_ANTHROPIC_API_KEY` | empty | Anthropic (optional) |
| `VERA_LLM_GEMINI_API_KEY` | empty | Google Gemini (optional) |
| `VERA_SERVER_HOST` | `0.0.0.0` | Bind address. Use `127.0.0.1` for local-only use. |
| `VERA_SERVER_PORT` | `8000` | Web server port |
| `VERA_SERVER_API_KEY` | empty | API key for requests. Set it before any LAN/WWW exposure. |

## CI

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs on pushes to
`master`/`develop`, on pull requests to `master`, nightly, on manual dispatch,
and on `v*` tags. On a pull request its jobs wait for an approving review; until
then only the workflow guard (which rejects any workflow file outside the org
allowlist, `governance/workflows.json` in embeddedos-org/.github) and
[`.github/workflows/pr-policy.yml`](.github/workflows/pr-policy.yml) (the
linked-issue policy) run.

- **Every run**:
  - ruff and mypy, both non-blocking.
  - `pytest tests/unit/` and `pytest tests/functional/` on Python 3.11/3.12 ×
    Ubuntu/macOS/Windows.
- **`v*` tags only**, build jobs for:
  - Windows NSIS installer, macOS DMG, Linux AppImage/deb (PyInstaller backend +
    Electron).
  - Android APKs (phone, Auto, Wear).
  - Unsigned iOS archive (a placeholder is uploaded if the archive build fails).
  - The VS Code `.vsix`.
  - A GitHub Release job that attaches the build outputs.

## Repository layout

```
main.py, config.py     Entry point and settings
vera/                  Backend: app.py (FastAPI), brain/ (agents, router, crew,
                       workflow, plugins), providers/, memory/, knowledge/,
                       safety/, perception/ (voice in), action/ (TTS),
                       messaging/, monitoring/, static/ (web UI)
plugins/               Drop-in agent plugins
electron/              Desktop wrapper (electron-builder)
vscode-extension/      VS Code extension (TypeScript)
extension/             Browser extension (Manifest V3)
mobile/                React Native app + Android Auto / Wear OS / CarPlay pieces
tests/                 unit, functional, performance, simulation
docs/                  Documentation, wiki snapshot, book
deploy/, Dockerfile, docker-compose*.yml, Makefile   Container deployment
setup.sh, install.sh, scripts/setup.ps1              Installers
```

## Documentation

- [INSTALL.md](INSTALL.md) for full installation steps and
  [SETUP_GUIDE.md](SETUP_GUIDE.md) for setup.
- [DEPLOYMENT.md](DEPLOYMENT.md) and [DISTRIBUTION.md](DISTRIBUTION.md) for
  deployment and packaging.
- [docs/getting_started.md](docs/getting_started.md),
  [docs/architecture.md](docs/architecture.md),
  [docs/agents.md](docs/agents.md),
  [docs/configuration.md](docs/configuration.md),
  [docs/api_reference.md](docs/api_reference.md),
  [docs/mobile_protocol.md](docs/mobile_protocol.md),
  [docs/faq.md](docs/faq.md).
- [docs/security.md](docs/security.md) and [SECURITY.md](SECURITY.md) for
  security notes and how to report vulnerabilities.
- [CHANGELOG.md](CHANGELOG.md) for release history.
- [mobile/README.md](mobile/README.md) and
  [vscode-extension/README.md](vscode-extension/README.md) for client-specific
  notes.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [AGENTS.md](AGENTS.md) and
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

- Pull requests must link an issue in this repository with a closing keyword
  (for example `Fixes #123`).
- Tests must mock LLMs, messaging, trading, browsers and OS-control boundaries.

Report security issues privately as described in [SECURITY.md](SECURITY.md).

## License

MIT License. Copyright (c) 2024-2026 EmbeddedOS (EoS) Research Foundation. See
[LICENSE](LICENSE) and [NOTICE](NOTICE).

---

*eVera is built by [embeddedOS](https://github.com/embeddedos-org) — open, local-first, and under your control.*
