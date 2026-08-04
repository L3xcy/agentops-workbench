# AgentOps Workbench

AgentOps Workbench is an evidence-driven incident investigation assistant with switchable local and API-backed models. It collects bounded evidence from synthetic logs, deployment records, Git changes, and operational runbooks before allowing the selected model to produce a cited incident report.

No cloud LLM API or API key is required. Ollama remains the recommended private default and exposes its local API at `http://127.0.0.1:11434`.

## Demo

[![AgentOps Workbench model selection and investigation summary](docs/assets/agentops-overview.png)](docs/assets/agentops-full.png)

The interface discovers installed Ollama models, runs a bounded evidence-collection workflow, and identifies every generated report with its selected provider and model. Click the image for the complete investigation view.

### Evidence trace and evaluation

![Agent trace and 100/100 evidence-grounding evaluation](docs/assets/agentops-evaluation.png)

The deterministic trace exposes each read-only investigation step. Generated reports are scored for expected root-cause concepts, critical evidence coverage, citation validity, and known unsupported-claim patterns.

## Milestone status

- [x] FastAPI application skeleton
- [x] Mock provider for tests and CI
- [x] Ollama `/api/chat` provider
- [x] Liveness and provider-aware readiness endpoints
- [x] Local web interface and OpenAPI documentation
- [x] Unit tests and GitHub Actions
- [x] Three synthetic incident scenarios
- [x] Read-only log, Git-change, deployment, and runbook tools
- [x] Bounded evidence-collection plan and visible execution trace
- [x] Evidence-bound local report generation with citation validation
- [x] Local `nomic-embed-text` semantic RAG with fingerprinted index cache
- [x] Explainable report evaluation and unsupported-claim patterns
- [x] Non-root container image and local Compose configuration
- [x] Runtime provider and model switching with Ollama auto-discovery
- [x] Optional server-side OpenAI-compatible API adapter and model allowlist

## Current investigation flow

```mermaid
flowchart LR
    Q["Incident question"] --> C["Bounded coordinator"]
    C --> L["Log search"]
    C --> D["Deployment lookup"]
    C --> G["Git change inspection"]
    C --> R["Runbook retrieval"]
    L --> E["Typed evidence package"]
    D --> E
    G --> E
    R --> E
    E --> O["Selected report model"]
    O --> V["Citation validator"]
    V --> P["Incident report + trace"]
```

The model never receives unrestricted filesystem or shell access. Deterministic application code selects and normalizes evidence first; the model only synthesizes the supplied package.

## Synthetic benchmark cases

| Scenario | Intended evidence pattern |
|---|---|
| Database port mismatch | A deployment and Git change conflict with the runtime database target |
| Upstream timeout | Dependency latency rises without a corresponding application change |
| Connection pool exhaustion | Request growth correlates with waiting connections and acquire timeouts |

The cases contain no production, employer, customer, or personal data.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` or the API documentation at `http://127.0.0.1:8000/docs`.

If port 8000 is already used by another local service, choose another port:

```bash
make run PORT=8001
```

The default provider is `mock`, so this works without Ollama.

## Enable Ollama

Start Ollama, download a local chat model, and update `.env`:

```bash
ollama serve
ollama pull qwen3.5:9b
```

```dotenv
AGENTOPS_PROVIDER=ollama
AGENTOPS_OLLAMA_CHAT_MODEL=qwen3.5:9b
```

Restart the FastAPI application after changing `.env`. The readiness endpoint returns HTTP 503 when Ollama is stopped or the configured model is missing, while liveness continues to confirm that the web application itself is running.

## Switch report models

The web interface discovers the installed Ollama chat models and provides separate **Model provider** and **Report model** selectors. The selected model is validated against the server-generated catalog on every investigation, so a request cannot inject an arbitrary provider, endpoint, or model ID.

Model switching affects only report synthesis. Semantic runbook retrieval continues to use the independently configured embedding provider and `nomic-embed-text` model, avoiding unnecessary index rebuilds when the report model changes.

To expose an OpenAI-compatible service, configure it only in the ignored `.env` file:

```dotenv
AGENTOPS_API_ENABLED=true
AGENTOPS_API_LABEL=My API provider
AGENTOPS_API_BASE_URL=https://provider.example/v1
AGENTOPS_API_KEY=replace-with-a-real-key
AGENTOPS_API_MODELS=model-a,model-b
```

Restart the application and select the provider in the UI. `AGENTOPS_API_MODELS` is a comma-separated server-side allowlist. It is also used when a compatible service does not implement `GET /models`. LM Studio or vLLM can use a loopback base URL and may not require a key.

The browser never receives the API key or base URL. Selecting a hosted provider sends the synthetic evidence package to that provider and may incur API charges; selecting Ollama keeps report generation local.

The semantic index is now implemented. It chunks runbooks by section, embeds them in one batch, stores a fingerprinted cache under ignored `runtime-data/`, and embeds only the query on subsequent searches. Changing a document or model automatically rebuilds the index.

## Container run

The image does not contain Ollama or any model weights. Compose connects to the Ollama service running on the host:

```bash
docker compose up --build
```

Open `http://127.0.0.1:8000`. The container runs as a non-root user, binds the published port to loopback, uses a named volume for the embedding index, and applies `no-new-privileges`.

On Linux, confirm that the Docker host can reach Ollama through `host.docker.internal` and that Ollama's bind policy remains restricted to trusted interfaces.

## Evaluation

Every generated report receives four explainable scores: expected root-cause concepts, critical evidence coverage, citation validity, and known unsupported-claim patterns. The UI displays the weighted result and individual metric details. See [docs/evaluation.md](docs/evaluation.md).

## Test

```bash
ruff check .
pytest -q
```

CI uses the deterministic mock provider and never downloads a model.

## Security defaults

- The documented server command binds FastAPI to loopback only.
- Cloud credentials are optional, remain in the ignored server-side `.env`, and are never returned by the model catalog.
- Browser requests can choose only providers and models discovered or allowlisted by the server.
- Provider calls have a bounded timeout.
- Input size is validated.
- Future investigation tools will be read-only and restricted to synthetic data.
- `.env` and runtime data are excluded from Git.

## License

MIT
