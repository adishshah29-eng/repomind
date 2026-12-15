from .base import EmbeddingProvider
from .local import LocalEmbeddingProvider


def create_embedding_provider(
    provider: str = "local",
    **kwargs
) -> EmbeddingProvider:
    """Create the configured embedding provider."""

    if provider == "local":

        return LocalEmbeddingProvider(
            **kwargs
        )

    raise ValueError(
        f"Unsupported embedding provider: {provider}"
    )