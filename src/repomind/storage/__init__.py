from .database import (
    connect_database,
    get_database_path,
)

from .schema import (
    initialize_schema,
    validate_schema,
)

from .metadata_store import (
    IndexStatus,
    insert_file,
    insert_chunk,
    save_index_metadata,
    get_index_status,
    get_file_hashes,
    delete_indexed_file,
)

from .vector_store import (
    VECTOR_FORMAT,
    VectorRecord,
    serialize_vector,
    deserialize_vector,
    insert_embedding,
    iter_vector_batches,
    read_chunk,
)

from .keyword_store import (
    iter_keyword_matches,
    iter_symbol_matches,
)


__all__ = [
    # Database
    "connect_database",
    "get_database_path",

    # Schema
    "initialize_schema",
    "validate_schema",

    # Metadata storage
    "IndexStatus",
    "insert_file",
    "insert_chunk",
    "save_index_metadata",
    "get_index_status",
    "get_file_hashes",
    "delete_indexed_file",

    # Vector storage
    "VECTOR_FORMAT",
    "VectorRecord",
    "serialize_vector",
    "deserialize_vector",
    "insert_embedding",
    "iter_vector_batches",
    "read_chunk",

    # Keyword storage
    "iter_keyword_matches",
    "iter_symbol_matches",
]