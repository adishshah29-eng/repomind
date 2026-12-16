import pytest

from repomind.retrieval.hybrid import (
    reciprocal_rank_fusion,
    fuse_search_results
)

from repomind.retrieval.keyword import (
    build_match_query,
    extract_symbol_terms
)

from repomind.retrieval.freshness import (
    is_source_path
)


def test_rrf_combines_rankings():
    """Verify that RRF combines multiple ranked lists."""

    results = reciprocal_rank_fusion(
        [
            (["a", "b", "c"], 1.0),
            (["b", "c", "a"], 1.0)
        ]
    )

    assert results[0][0] == "b"


def test_symbol_weight():
    """Exact symbol matches should receive additional weight."""

    results = fuse_search_results(
        semantic_ids=["test", "implementation"],
        keyword_ids=["test", "implementation"],
        symbol_ids=["implementation"]
    )

    assert results[0][0] == "implementation"


def test_rrf_empty_rankings():
    """Empty rankings should return an empty result."""

    assert reciprocal_rank_fusion([]) == []


def test_rrf_duplicate_candidates():
    """Duplicate candidates should not receive extra scores."""

    results = reciprocal_rank_fusion(
        [
            (["a", "a", "b"], 1.0)
        ]
    )

    scores = dict(results)

    assert len(results) == 2

    assert scores["a"] == pytest.approx(
        1 / 61
    )


def test_rrf_invalid_constant():
    """Reject invalid ranking constants."""

    with pytest.raises(ValueError):

        reciprocal_rank_fusion(
            [(["a", "b"], 1.0)],
            rank_constant=0
        )


def test_rrf_invalid_weight():
    """Reject invalid retrieval weights."""

    with pytest.raises(ValueError):

        reciprocal_rank_fusion(
            [(["a", "b"], -1.0)]
        )


def test_build_keyword_query():
    """Remove stop words and construct an FTS5 query."""

    result = build_match_query(
        "Where are sensitive files excluded?"
    )

    assert result == (
        '"sensitive" OR "files" OR "excluded"'
    )


def test_keyword_query_handles_punctuation():
    """Handle code identifiers and punctuation safely."""

    result = build_match_query(
        'is_sensitive("path")'
    )

    assert '"sensitive"' in result

    assert '"path"' in result


def test_empty_keyword_query():
    """Punctuation-only queries should not generate FTS syntax."""

    assert build_match_query("!!!") == ""


def test_keyword_query_removes_duplicates():
    """Repeated words should not duplicate search terms."""

    result = build_match_query(
        "authentication authentication authentication"
    )

    assert result == '"authentication"'


def test_extract_symbol():
    """Extract snake_case identifiers from natural language."""

    result = extract_symbol_terms(
        "Find the is_sensitive function"
    )

    assert "is_sensitive" in result


def test_extract_qualified_symbol():
    """Extract qualified class and method names."""

    result = extract_symbol_terms(
        "Find AuthService.validate_token"
    )

    assert (
        "authservice.validate_token"
        in result
    )


def test_extract_camel_case_symbol():
    """Extract JavaScript and TypeScript identifiers."""

    result = extract_symbol_terms(
        "Find handleLogin function"
    )

    assert "handlelogin" in result


def test_extract_single_symbol():
    """Single-word symbol queries should remain searchable."""

    result = extract_symbol_terms(
        "serialize_vector"
    )

    assert result == {
        "serialize_vector"
    }


def test_source_scope():
    """Verify implementation, test and document classification."""

    assert is_source_path(
        "src/repomind/scanner.py"
    )

    assert not is_source_path(
        "tests/unit/test_scanner.py"
    )

    assert not is_source_path(
        "progress.md"
    )

    assert not is_source_path(
        "src/Login.test.tsx"
    )


@pytest.mark.parametrize(
    "file_path",
    [
        "tests/auth.py",
        "test/auth.py",
        "__tests__/Login.tsx",
        "docs/example.py",
        "documentation/setup.md",
        "benchmarks/benchmark.py",
        "examples/demo.py",
        "fixtures/sample.py",
        "README.md",
        "AGENTS.md",
        "CONTEXT.md",
        "progress.md",
        "notes.txt",
        "src/test_auth.py",
        "src/auth_test.py",
        "src/Login.test.tsx",
        "src/Login.spec.ts",
    ]
)
def test_non_source_files_are_excluded(file_path):
    """Regression test for source-only exclusions."""

    assert is_source_path(file_path) is False


@pytest.mark.parametrize(
    "file_path",
    [
        "src/repomind/scanner/repository.py",
        "src/repomind/retrieval/semantic.py",
        "src/repomind/retrieval/hybrid.py",
        "backend/auth.py",
        "frontend/Login.tsx",
        "src/services/auth.ts",
        "main.go",
        "src/main.rs",
    ]
)
def test_implementation_files_are_allowed(file_path):
    """Implementation files should remain searchable."""

    assert is_source_path(file_path) is True