from enum import StrEnum


class Provider(StrEnum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    BEDROCK = "bedrock"
    VERTEX = "vertex"
    OLLAMA = "ollama"
    # Z.ai (GLM) takes an API key from ZAI_API_KEY and serves one global endpoint,
    # so it has no region.
    ZAI = "zai"
