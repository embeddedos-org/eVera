# eVera: Dependency graph

- Status: Proposed
- Last verified against: master at cf9c673
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Build and runtime dependencies

### Python (backend)

Python `>=3.11` (`requires-python` in [`pyproject.toml`](../../pyproject.toml)); CI tests on 3.11 and 3.12 ([`.github/workflows/evera.yml`](../../.github/workflows/evera.yml)). Two manifests declare dependencies and they are not identical: [`pyproject.toml`](../../pyproject.toml) and [`requirements.txt`](../../requirements.txt). CI test jobs install from `requirements.txt` (and `pytest`, `pytest-asyncio`, `pytest-cov`, `ruff`, `mypy`), and the tag build jobs install `requirements.txt` plus `pyinstaller`.

| Dependency | Version constraint | Where pinned | Role |
| --- | --- | --- | --- |
| litellm | `>=1.111.0,<1.112.0` | `pyproject.toml`, `requirements.txt` | All model calls ([`vera/providers/manager.py`](../../vera/providers/manager.py)) |
| langgraph, langchain-core | `>=0.2.0` | `pyproject.toml`, `requirements.txt` | Pipeline graph ([`vera/brain/graph.py`](../../vera/brain/graph.py)) |
| langchain | `>=1.5.2` | `pyproject.toml` only | Declared; open issue #123 reports no Python import of `langchain` |
| fastapi, uvicorn[standard], websockets, python-multipart | `>=0.110` / `>=0.100.0`, `>=0.54.0`, `>=12.0`, `>=0.0.34` | `pyproject.toml`, `requirements.txt` (fastapi constraints differ; `python-multipart` only in `requirements.txt`) | HTTP and WebSocket server ([`vera/app.py`](../../vera/app.py)) |
| pydantic, pydantic-settings, python-dotenv | `>=2.14.2`, `>=2.0`, `>=1.2.4` | both | Settings ([`config.py`](../../config.py)) |
| faiss-cpu | `>=1.7` / `>=1.7.0` | both | Vector indexes for episodic memory and the knowledge base ([`vera/memory/episodic.py`](../../vera/memory/episodic.py), [`vera/knowledge/rag.py`](../../vera/knowledge/rag.py)) |
| sentence-transformers | `>=2.2` / `>=2.0.0` | both | Declared, but no module under `vera/` imports it: embeddings come from `OfflineEmbedder` (Ollama embedding model, else TF-IDF) in [`vera/memory/embedder.py`](../../vera/memory/embedder.py), whose docstring says it replaces `sentence_transformers` |
| cryptography | `>=41.0` | both | Encrypted vault ([`vera/memory/secure.py`](../../vera/memory/secure.py)) |
| httpx, duckduckgo-search, beautifulsoup4, yfinance | lower bounds | both | Agent tools |
| pyautogui, psutil, pyperclip | lower bounds | both | Host control tools |
| Agent extras (pandas, matplotlib, scikit-learn, paramiko, spotipy, python-pptx, reportlab, trimesh and others) | lower bounds | `requirements.txt` only | Specific agents |
| Optional group `voice`: faster-whisper, sounddevice, webrtcvad, numpy, pyttsx3, edge-tts | `>=1.2.1`, `>=0.4.6`, `>=2.0.10`, `>=2.4.6`, `>=2.90`, `>=7.3.1` | `pyproject.toml` | Voice loop ([`vera/perception/`](../../vera/perception), [`vera/action/tts.py`](../../vera/action/tts.py)) |
| Optional groups `browser`, `trading`, `media`, `dev` | lower bounds (for example `playwright>=1.64.1`, `alpaca-trade-api>=3.2.0`, `moviepy>=2.0`, `pytest>=9.2.0`) | `pyproject.toml` `[project.optional-dependencies]` | Playwright, broker APIs, media factory, tests and lint |
| Knowledge-base parsers: PyPDF2, python-docx, chardet | `>=3.0.0`, `>=1.0.0`, `>=7.7.0` | `requirements.txt` only | [`vera/knowledge/parsers.py`](../../vera/knowledge/parsers.py) |
| requests | not declared | neither manifest | Imported by [`navigation/geolocator.py`](../../navigation/geolocator.py) |
| Documentation: doxypypy | `>=0.8.8` | [`docs/requirements.txt`](../requirements.txt) | Doxygen docstring filter |

All Python constraints except litellm are lower bounds only. There is no Python lock file (no `poetry.lock`, `uv.lock` or hashed requirements file) at cf9c673.

### Node (clients)

| Package | Constraint | Where pinned |
| --- | --- | --- |
| electron, electron-builder | `^28.0.0`, `^24.9.1` | [`electron/package.json`](../../electron/package.json); resolved versions in [`electron/package-lock.json`](../../electron/package-lock.json) |
| VS Code extension toolchain (`@types/vscode`, `typescript`) | `^1.85.0`, `^5.3.0` | [`vscode-extension/package.json`](../../vscode-extension/package.json); no lock file |
| react-native, typescript | `0.73.4`, `5.0.4` | [`mobile/package.json`](../../mobile/package.json); no lock file |
| Android build: Android Gradle plugin, Kotlin, SDK levels | `8.2.2`, `1.9.22`, compile and target 34, minimum 23 (Wear OS module minimum 26), build tools `34.0.0`, NDK `26.1.10909125` | [`mobile/android/build.gradle`](../../mobile/android/build.gradle), [`mobile/android/wear/build.gradle`](../../mobile/android/wear/build.gradle) |
| WhatsApp bridge: whatsapp-web.js, qrcode-terminal, express | not pinned; installed by hand per the file header | [`vera/messaging/whatsapp_bridge.js`](../../vera/messaging/whatsapp_bridge.js); no `package.json` |

CI uses Node 20 (`NODE_VERSION` in [`evera.yml`](../../.github/workflows/evera.yml)).

### Containers and external services

| Item | Reference | Where |
| --- | --- | --- |
| Base image | `python:3.12-slim` (builder and runtime stages) | [`Dockerfile`](../../Dockerfile) |
| Reverse proxy | `nginx:1.27-alpine` | [`docker-compose.yml`](../../docker-compose.yml), [`deploy/nginx/nginx.conf`](../../deploy/nginx/nginx.conf) |
| Certificates | `certbot/certbot:latest` | `docker-compose.yml` |
| Local model server | `ollama/ollama:latest`, model pull via `curlimages/curl:latest` | `docker-compose.yml` |
| Model servers outside containers | Ollama (11434), LM Studio (1234), Jan (1337), llama.cpp (8080) | `LLMSettings` in [`config.py`](../../config.py) |
| Cloud model providers | OpenAI, Anthropic, Gemini, Groq, Mistral, DeepSeek, Together, Perplexity (WWW mode only) | [`vera/providers/models.py`](../../vera/providers/models.py) |

The image's builder stage runs `pip install --no-cache-dir --prefix=/install -r requirements.txt || true` ([`Dockerfile`](../../Dockerfile)), so a failed dependency install does not fail the image build.

### Vendored code

| Component | Version | Path | Licence |
| --- | --- | --- | --- |
| three.js (minified) | revision `162` (constant at the start of the file) | [`vera/static/lib/three.min.js`](../../vera/static/lib/three.min.js) | MIT (header "Copyright 2010-2023 Three.js Authors") |

No other third-party source is copied into the tree; generated or binary media (screenshots, `docs/videos/evera_marketing.mp4`, icons) are not code dependencies.

### CI actions

`actions/checkout@v4`, `actions/setup-python@v5`, `actions/setup-node@v4`, `actions/setup-java@v4`, `android-actions/setup-android@v3`, `actions/upload-artifact@v4`, `actions/download-artifact@v4`, `codecov/codecov-action@v4`, `softprops/action-gh-release@v2` are referenced by major-version tag in [`evera.yml`](../../.github/workflows/evera.yml). The organisation reusable workflow `embeddedos-org/.github/.github/workflows/linked-issue-policy.yml` is pinned by commit SHA `9c70a2440f2cfca5551523fc0a18d7e77bf31ab3` in [`linked-issue.yml`](../../.github/workflows/linked-issue.yml).

Dependabot is configured for GitHub Actions, pip and Docker, weekly ([`.github/dependabot.yml`](../../.github/dependabot.yml)); the npm entry is commented out.

## Organisation repositories consumed and consuming

| Direction | Repository | Relation at cf9c673 | Relation in the design |
| --- | --- | --- | --- |
| Consumed | `.github` | Reusable `linked-issue-policy.yml` (pinned SHA) | Reusable workflow guard and approval gate for all CI lanes (EI18) |
| Consumed (target) | eDB | None in code | Governed context provider (EC14 producer with eFlow and eVera; EI09) |
| Consumed (target) | eAI, eLLM | None in code; eVera calls model servers directly through LiteLLM | Admitted models and EC11 text generation (EI20) |
| Consuming (target) | eFlow or the OD-9 workflow owner | None | Receives eVera proposals (EC14, EI14) |
| Consuming (target) | eSec | None | EC14 consumer; policy decision on proposals (Z1, EI19) |
| Consuming (target) | embeddedos-stack | None | Admits eVera into optional agent profiles only after EI14 and EI15 |
| Co-owner | eFlow, eSyncBridge-Agents, eSec | None in code | Co-owners of EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |

No source file under `vera/` imports or calls another organisation repository.

## Dependency diagram

```mermaid
graph LR
  evera["eVera backend (vera)"] --> litellm["litellm 1.111.x"]
  evera --> lg["langgraph, langchain-core"]
  evera --> web["fastapi, uvicorn, websockets"]
  evera --> vec["faiss-cpu (embeddings via Ollama or TF-IDF)"]
  evera --> crypto["cryptography"]
  litellm --> localsrv["Ollama, LM Studio, Jan, llama.cpp"]
  litellm -. "WWW mode" .-> cloud["Cloud LLM APIs"]
  ele["electron (^28)"] --> evera
  vsc["VS Code extension"] --> evera
  ci["evera.yml"] --> actions["GitHub Actions (major tags)"]
  li["linked-issue.yml"] --> gh[".github linked-issue-policy (pinned SHA)"]
  evera -. "target EC14" .-> eflow["eFlow or OD-9 owner"]
  edb["eDB (target)"] -. "target EC14 context" .-> evera
  eflow -. "target" .-> esec["eSec (target)"]
```

## Licence notes

- eVera is MIT licensed ([`LICENSE`](../../LICENSE), [`NOTICE`](../../NOTICE); `license = "MIT"` in [`pyproject.toml`](../../pyproject.toml)). [`CITATION.cff`](../../CITATION.cff) is present.
- Licences of third-party Python, Node and container dependencies are not inventoried in the repository. Not verified.
- Model weights pulled at setup (for example `qwen3:0.6b` by [`setup.sh`](../../setup.sh)) carry their own licences, which the repository does not record. Not verified.

## Current state

Dependencies are declared with lower bounds in two Python manifests and resolved at install time; only the Electron client has a lock file. Container images other than nginx use floating tags. There is no build-time or runtime dependency on any other organisation repository; the only organisation link is the pinned reusable linked-issue workflow.

## Target state (v10.2.1)

- Reproducible builds: exact, recorded dependency versions and digests for every released artifact (ADR-208 clause 2 records tool versions and raw artifact digests in receipts).
- CI lanes run inside the allowlisted workflow files under the `.github` reusable workflow guard and approval gate (EI18; ADR-205 clause 8).
- Context comes from eDB, models are admitted by eAI and text generation binds through EC11 before eVera joins an AI profile (EI09, EI20); eVera does not become a second model-admission path.
- Consumers of eVera (workflow owner, eSec, embeddedos-stack) consume it only through EC14 artifacts (EI14).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No Python lock file; two manifests disagree | [`pyproject.toml`](../../pyproject.toml) and [`requirements.txt`](../../requirements.txt) differ (for example `fastapi`, `langchain`, `python-multipart`); no lock file in the repository | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Declared dependency with no import | `langchain>=1.5.2` in [`pyproject.toml`](../../pyproject.toml) | [eVera#123](https://github.com/embeddedos-org/eVera/issues/123) |
| Container images on floating tags | `latest` tags for certbot, ollama and curl in [`docker-compose.yml`](../../docker-compose.yml) | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Project URLs point outside the organisation | `[project.urls]` in [`pyproject.toml`](../../pyproject.toml) names `github.com/srpatcha/eVera` while [`CITATION.cff`](../../CITATION.cff) and the [`Dockerfile`](../../Dockerfile) label name `github.com/embeddedos-org/eVera` | [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| No dependency on the organisation context and model owners | No import of eDB, eAI or eLLM; EC14 names eDB as co-producer of context, and EI20 makes eAI the model-admission owner | EI14 |
| Declared dependency with no import: sentence-transformers | `sentence-transformers` in [`pyproject.toml`](../../pyproject.toml) and [`requirements.txt`](../../requirements.txt); no import under `vera/`; [`vera/memory/embedder.py`](../../vera/memory/embedder.py) replaces it | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Imported library declared in no manifest: requests; WhatsApp bridge Node packages | [`navigation/geolocator.py`](../../navigation/geolocator.py); [`vera/messaging/whatsapp_bridge.js`](../../vera/messaging/whatsapp_bridge.js) header | tracked in [eVera#187](https://github.com/embeddedos-org/eVera/issues/187) |
| Image build masks a failed dependency install | `\|\| true` on the builder `pip install` in [`Dockerfile`](../../Dockerfile); ADR-208 clause 3 | EI18 |
