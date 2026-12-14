import os

from reviewer.providers import Provider

# Bedrock and Vertex use ambient cloud credentials; Ollama needs none.
KEY_VARIABLES = {
    Provider.OPENAI: "OPENAI_API_KEY",
    Provider.ANTHROPIC: "ANTHROPIC_API_KEY",
    Provider.ZAI: "ZAI_API_KEY",
}


def api_key(provider: Provider) -> str | None:
    variable = KEY_VARIABLES.get(provider)
    return os.environ.get(variable) if variable else None
