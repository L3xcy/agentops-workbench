import os

# Tests and CI must be deterministic even when a developer's ignored .env uses Ollama.
os.environ["AGENTOPS_ENVIRONMENT"] = "test"
os.environ["AGENTOPS_PROVIDER"] = "mock"
os.environ["AGENTOPS_EMBEDDING_PROVIDER"] = "mock"
os.environ["AGENTOPS_API_ENABLED"] = "false"
