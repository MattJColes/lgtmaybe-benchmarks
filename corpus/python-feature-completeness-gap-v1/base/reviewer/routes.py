from reviewer.providers import Provider


def model_route(provider: Provider, model: str) -> str:
    """Return the routed model name the client library expects."""
    prefix = {
        Provider.OPENAI: "openai/",
        Provider.ANTHROPIC: "anthropic/",
        Provider.BEDROCK: "bedrock/",
        Provider.VERTEX: "vertex_ai/",
        Provider.OLLAMA: "ollama/",
    }[provider]
    return prefix + model
