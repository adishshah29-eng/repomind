from dataclasses import dataclass


@dataclass(frozen=True)
class Symbol:
    """A named structure discovered in source code."""

    name: str
    kind: str
    start_line: int
    end_line: int


@dataclass(frozen=True)
class Chunk:
    """A searchable unit of source code or documentation."""

    id: str
    file_path: str
    language: str
    symbol: str | None
    kind: str
    start_line: int
    end_line: int
    content: str

    @property
    def char_count(self) -> int:
        return len(self.content)

    @property
    def embedding_text(self) -> str:
        """Contextual representation for future embedding."""

        return (
            f"File: {self.file_path}\n"
            f"Language: {self.language}\n"
            f"Symbol: {self.symbol or 'Unknown'}\n"
            f"Type: {self.kind}\n\n"
            f"{self.content}"
        )