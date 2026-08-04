# Architecture

## Design principle

AgentOps Workbench separates deterministic evidence collection from probabilistic report generation. The language model cannot choose arbitrary paths, execute shell commands, or access the host. It receives a normalized evidence package only after application code completes a fixed, bounded tool plan.

## Evidence pipeline

1. The user selects one synthetic incident and optionally edits its question.
2. The coordinator resolves the scenario from the restricted data repository.
3. Log search filters by service, time window, and scenario keywords.
4. Deployment lookup uses a fixed two-day lookback.
5. Git change inspection follows only commit IDs returned by deployment evidence.
6. Runbooks are split by heading and retrieved through local semantic embeddings.
7. Every result becomes typed evidence with a unique source ID.
8. The selected server-approved model receives the question, scenario summary, and serialized evidence package.
9. The report parser extracts citations and rejects references to unknown evidence IDs.

## Provider boundary

The default development runtime uses a local Ollama server bound to loopback. Installed chat models are discovered at runtime and can be selected in the UI. `nomic-embed-text` remains reserved for semantic retrieval, independently of the report model.

An optional OpenAI-compatible adapter supports services such as LM Studio, vLLM, OpenRouter, and hosted APIs. The server owns the base URL, API key, and optional model allowlist. The browser receives only provider labels and approved model IDs, so credentials and arbitrary endpoints never cross the browser boundary. CI uses a deterministic mock provider and requires neither model downloads nor external access.

## Current limitations

- Git changes are sanitized exported records rather than a live production repository.
- The semantic index is intentionally small and in-process; a distributed vector database is unnecessary for the synthetic corpus.
- Citation validation confirms source IDs exist; the evaluation milestone will also score whether each claim is actually supported by its cited source.
- All incidents are synthetic and demonstrate engineering behavior rather than production coverage.
