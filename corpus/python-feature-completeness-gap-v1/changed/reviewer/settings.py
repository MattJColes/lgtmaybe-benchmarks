from reviewer.auth import api_key
from reviewer.providers import Provider
from reviewer.regions import needs_region
from reviewer.routes import model_route


def client_settings(provider: Provider, model: str, region: str | None) -> dict[str, str]:
    if needs_region(provider) and region is None:
        raise ValueError(f"{provider} needs a region")
    settings = {"model": model_route(provider, model)}
    if (key := api_key(provider)) is not None:
        settings["api_key"] = key
    if region is not None:
        settings["region"] = region
    return settings
