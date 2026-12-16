import re
import sqlite3

from repomind.storage import (
    iter_keyword_matches,
    iter_symbol_matches
)

from .freshness import CandidateFilter


STOP_WORDS = {
    "a",
    "an",
    "the",
    "is",
    "are",
    "was",
    "were",
    "do",
    "does",
    "did",
    "how",
    "where",
    "what",
    "when",
    "which",
    "to",
    "of",
    "in",
    "on",
    "for",
    "and",
    "or",
    "with",
    "me",
    "please",
}


def build_match_query(query: str) -> str:
    """Convert natural language into a safe FTS5 query."""

    words = re.findall(
        r"[^\W_]+",
        query.lower()
    )

    meaningful_words = [
        word
        for word in words
        if word not in STOP_WORDS
    ]

    terms = meaningful_words or words

    # Deduplicate while preserving order.
    terms = list(
        dict.fromkeys(terms)
    )[:24]

    return " OR ".join(
        f'"{term}"'
        for term in terms
    )


def extract_symbol_terms(query: str) -> set[str]:
    """Identify explicit code identifiers within a query."""

    tokens = re.findall(
        r"[\w]+(?:\.[\w]+)*",
        query
    )

    if len(tokens) == 1:

        return {
            tokens[0].casefold()
        }

    identifiers = set()

    for token in tokens:

        is_identifier = (
            "_" in token
            or "." in token
            or bool(
                re.search(
                    r"[a-z0-9][A-Z]",
                    token
                )
            )
        )

        if is_identifier:

            identifiers.add(
                token.casefold()
            )

    return identifiers


def rank_keyword(
    connection: sqlite3.Connection,
    query: str,
    candidate_filter: CandidateFilter,
    limit: int
) -> list[tuple[str, float]]:
    """Rank eligible chunks using BM25."""

    match_query = build_match_query(query)

    if not match_query:
        return []

    results = []

    for row in iter_keyword_matches(
        connection,
        match_query
    ):

        if not candidate_filter.allows(
            row["file_path"],
            row["content_hash"]
        ):
            continue

        results.append(
            (
                row["chunk_id"],

                # Convert SQLite's lower-is-better
                # BM25 score into higher-is-better.
                -float(row["bm25_score"])
            )
        )

        if len(results) >= limit:
            break

    return results


def rank_symbols(
    connection: sqlite3.Connection,
    query: str,
    candidate_filter: CandidateFilter,
    limit: int
) -> list[str]:
    """Retrieve exact function and class symbol matches."""

    terms = extract_symbol_terms(query)

    if not terms:
        return []

    results = []

    for row in iter_symbol_matches(
        connection,
        query.strip()
    ):

        symbol = row["symbol"].casefold()

        short_name = symbol.rsplit(".", 1)[-1]

        if (
            symbol not in terms
            and short_name not in terms
        ):
            continue

        if not candidate_filter.allows(
            row["file_path"],
            row["content_hash"]
        ):
            continue

        results.append(
            row["chunk_id"]
        )

        if len(results) >= limit:
            break

    return results