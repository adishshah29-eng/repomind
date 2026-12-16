from collections import defaultdict


RRF_CONSTANT = 60

SEMANTIC_WEIGHT = 1.0

KEYWORD_WEIGHT = 1.2

SYMBOL_WEIGHT = 2.0


def reciprocal_rank_fusion(
    rankings: list[tuple[list[str], float]],
    rank_constant: int = RRF_CONSTANT
) -> list[tuple[str, float]]:
    """Combine multiple ranked result lists."""

    if rank_constant < 1:

        raise ValueError(
            "Rank constant must be positive."
        )

    scores = defaultdict(float)

    for ranked_ids, weight in rankings:

        if weight <= 0:

            raise ValueError(
                "Ranking weights must be positive."
            )

        seen = set()

        for rank, chunk_id in enumerate(
            ranked_ids,
            start=1
        ):

            if chunk_id in seen:
                continue

            seen.add(chunk_id)

            scores[chunk_id] += (
                weight / (rank_constant + rank)
            )

    return sorted(
        scores.items(),
        key=lambda item: (
            -item[1],
            item[0]
        )
    )


def fuse_search_results(
    semantic_ids: list[str],
    keyword_ids: list[str],
    symbol_ids: list[str]
) -> list[tuple[str, float]]:
    """Combine semantic, keyword and symbol rankings."""

    return reciprocal_rank_fusion(
        [
            (semantic_ids, SEMANTIC_WEIGHT),
            (keyword_ids, KEYWORD_WEIGHT),
            (symbol_ids, SYMBOL_WEIGHT)
        ]
    )