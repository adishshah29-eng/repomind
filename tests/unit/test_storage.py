import numpy as np
import pytest

from repomind.storage import (
    serialize_vector,
    deserialize_vector
)


def test_vector_serialization():

    vector = np.ones(
        384,
        dtype=np.float32
    )

    binary = serialize_vector(
        vector,
        384
    )

    assert isinstance(binary, bytes)

    assert len(binary) == 1536


def test_vector_roundtrip():

    vector = np.array(
        [0.12, -0.45, 0.78],
        dtype=np.float32
    )

    binary = serialize_vector(
        vector,
        3
    )

    restored = deserialize_vector(
        binary,
        3
    )

    np.testing.assert_array_equal(
        vector,
        restored
    )


def test_invalid_vector_dimensions():

    with pytest.raises(ValueError):

        serialize_vector(
            [1, 2, 3],
            384
        )


def test_invalid_binary_length():

    with pytest.raises(ValueError):

        deserialize_vector(
            b"invalid",
            384
        )


def test_rejects_invalid_values():

    with pytest.raises(ValueError):

        serialize_vector(
            [np.nan, 1],
            2
        )


def test_rejects_zero_vector():

    with pytest.raises(ValueError):

        serialize_vector(
            [0, 0, 0],
            3
        )