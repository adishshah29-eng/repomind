from pathlib import Path
from collections.abc import Iterable, Iterator
from typing import TYPE_CHECKING

import numpy as np

from .base import EmbeddingProvider, Vector


if TYPE_CHECKING:
    from fastembed import TextEmbedding


DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"

DEFAULT_CACHE_DIR = (
    Path.home() / ".cache" / "repomind" / "models"
)

DEFAULT_BATCH_SIZE = 8

DEFAULT_THREADS = 2


class LocalEmbeddingProvider(EmbeddingProvider):
    """Generate embeddings locally using FastEmbed."""

    def __init__(
        self,
        model_name: str = DEFAULT_MODEL,
        cache_dir: Path = DEFAULT_CACHE_DIR,
        batch_size: int = DEFAULT_BATCH_SIZE,
        threads: int = DEFAULT_THREADS,
        offline: bool = True
    ):

        if batch_size < 1:
            raise ValueError(
                "Batch size must be positive."
            )

        if threads < 1:
            raise ValueError(
                "Threads must be positive."
            )

        self._model_name = model_name
        self.cache_dir = Path(cache_dir)
        self.batch_size = batch_size
        self.threads = threads
        self.offline = offline

        self._model: TextEmbedding | None = None

    @property
    def model_name(self) -> str:

        return self._model_name

    @property
    def dimension(self) -> int:

        from fastembed import TextEmbedding

        return TextEmbedding.get_embedding_size(
            self.model_name
        )

    def load_model(self) -> None:
        """Load model weights only when needed."""

        if self._model is not None:
            return

        from fastembed import TextEmbedding

        self.cache_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self._model = TextEmbedding(
            model_name=self.model_name,
            cache_dir=str(self.cache_dir),
            threads=self.threads,
            cuda=False,
            local_files_only=self.offline
        )

    def _validate_vector(
        self,
        vector
    ) -> Vector:
        """Validate and normalize the vector data type."""

        vector = np.asarray(
            vector,
            dtype=np.float32
        )

        if vector.shape != (self.dimension,):

            raise ValueError(
                f"Unexpected vector shape: "
                f"{vector.shape}"
            )

        if not np.all(np.isfinite(vector)):

            raise ValueError(
                "Embedding contains invalid values."
            )

        return vector

    def embed_documents(
        self,
        documents: Iterable[str]
    ) -> Iterator[Vector]:

        if isinstance(documents, str):

            raise TypeError(
                "Pass an iterable of documents, "
                "not a single string."
            )

        self.load_model()

        assert self._model is not None

        embeddings = self._model.passage_embed(
            documents,
            batch_size=self.batch_size,
            parallel=None
        )

        for embedding in embeddings:

            yield self._validate_vector(
                embedding
            )

    def embed_query(
        self,
        query: str
    ) -> Vector:

        if not query.strip():

            raise ValueError(
                "Query cannot be empty."
            )

        self.load_model()

        assert self._model is not None

        embedding = next(
            iter(
                self._model.query_embed(
                    query,
                    batch_size=1
                )
            )
        )

        return self._validate_vector(
            embedding
        )