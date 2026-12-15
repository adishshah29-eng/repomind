from abc import ABC, abstractmethod
from collections.abc import Iterable, Iterator

from numpy import float32
from numpy.typing import NDArray


Vector = NDArray[float32]


class EmbeddingProvider(ABC):
    """Common interface for all embedding providers."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the embedding model identifier."""
        raise NotImplementedError

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return the number of dimensions in each vector."""
        raise NotImplementedError

    @abstractmethod
    def embed_documents(
        self,
        documents: Iterable[str]
    ) -> Iterator[Vector]:
        """Convert documents into embedding vectors."""
        raise NotImplementedError

    @abstractmethod
    def embed_query(self, query: str) -> Vector:
        """Convert a search query into an embedding vector."""
        raise NotImplementedError