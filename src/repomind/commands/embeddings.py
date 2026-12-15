import time

import typer
from rich.table import Table
from rich.panel import Panel

from repomind.embeddings import (
    create_embedding_provider
)

from repomind.chunker import chunk_file

from repomind.utils.vector_math import (
    cosine_similarity
)

from repomind.utils.console import console


def model_setup():
    """Download and prepare the local embedding model."""

    provider = create_embedding_provider(
        offline=False
    )

    console.print(
        Panel(
            f"Model: {provider.model_name}\n"
            "Device: CPU",
            title="RepoMind Model Setup"
        )
    )

    start_time = time.perf_counter()

    try:

        with console.status(
            "Preparing embedding model..."
        ):

            vector = provider.embed_query(
                "RepoMind model initialization"
            )

    except Exception as error:

        console.print(
            f"Model setup failed: {error}",
            markup=False
        )

        raise typer.Exit(code=1) from error

    elapsed = time.perf_counter() - start_time

    console.print(
        Panel(
            f"Model: {provider.model_name}\n"
            f"Dimensions: {vector.size}\n"
            f"Data type: {vector.dtype}\n"
            f"Setup duration: {elapsed:.2f}s",
            title="Model Ready",
            border_style="green"
        )
    )


def embed_demo(
    query: str = typer.Argument(
        "Where are user passwords validated?",
        help="Search query for the embedding demo."
    )
):
    """Demonstrate local semantic code retrieval."""

    source_files = {
        "backend/auth.py": (
            "def authenticate_user(username, password):\n"
            "    user = database.find_user(username)\n"
            "    return verify_password(user, password)\n"
        ),

        "backend/payment.py": (
            "def process_payment(amount, card):\n"
            "    transaction = gateway.charge(card, amount)\n"
            "    return transaction.status\n"
        ),

        "frontend/dashboard.py": (
            "def render_dashboard(user):\n"
            "    return render_template('dashboard.html', user=user)\n"
        ),
    }

    chunks = []

    for file_path, content in source_files.items():

        chunks.extend(
            chunk_file(
                file_path=file_path,
                language="Python",
                content=content
            )
        )

    provider = create_embedding_provider(
        offline=True
    )

    start_time = time.perf_counter()

    try:

        with console.status(
            "Generating document and query embeddings..."
        ):

            vectors = list(
                provider.embed_documents(
                    chunk.embedding_text
                    for chunk in chunks
                )
            )

            query_vector = provider.embed_query(
                query
            )

    except Exception as error:

        console.print(
            f"Embedding failed: {error}",
            markup=False
        )

        console.print(
            "Run 'repomind model-setup' "
            "if the model has not been downloaded."
        )

        raise typer.Exit(code=1) from error

    if len(vectors) != len(chunks):

        raise RuntimeError(
            "Embedding count does not match chunk count."
        )

    results = []

    for chunk, vector in zip(
        chunks,
        vectors
    ):

        similarity = cosine_similarity(
            query_vector,
            vector
        )

        results.append(
            (chunk, similarity)
        )

    results.sort(
        key=lambda result: result[1],
        reverse=True
    )

    table = Table(
        title="Semantic Retrieval Results"
    )

    table.add_column("Rank")
    table.add_column("File")
    table.add_column("Symbol")
    table.add_column("Lines")
    table.add_column("Similarity")

    for rank, (chunk, score) in enumerate(
        results,
        start=1
    ):

        table.add_row(
            str(rank),
            chunk.file_path,
            chunk.symbol or "Unknown",
            f"{chunk.start_line}-{chunk.end_line}",
            f"{score:.4f}"
        )

    console.print(table)

    elapsed = time.perf_counter() - start_time

    console.print(
        Panel(
            f"Query: {query}\n"
            f"Model: {provider.model_name}\n"
            f"Dimensions: {query_vector.size}\n"
            f"Vector data type: {query_vector.dtype}\n"
            f"Chunks embedded: {len(chunks)}\n"
            f"Bytes per vector: {query_vector.nbytes}\n"
            f"Total duration: {elapsed:.3f}s",
            title="Embedding Experiment",
            border_style="green"
        ),
        markup=False
    )

    console.print("\nFirst 10 query vector values:")

    console.print(
        query_vector[:10].tolist()
    )