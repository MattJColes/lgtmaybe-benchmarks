from reviewer.providers import Provider


def needs_region(provider: Provider) -> bool:
    """Whether the provider's client must be given a cloud region."""
    match provider:
        case Provider.BEDROCK | Provider.VERTEX:
            return True
        case Provider.OPENAI | Provider.ANTHROPIC | Provider.OLLAMA:
            return False
        case _:
            return False
