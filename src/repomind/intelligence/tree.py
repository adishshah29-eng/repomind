from pathlib import Path, PurePosixPath

from repomind.scanner import scan_repository


def repository_tree(
    root: Path,
    limit: int = 200,
) -> dict:

    if not 1 <= limit <= 1000:

        raise ValueError(
            "Limit must be between 1 and 1000"
        )

    root = root.resolve()

    files = sorted(
        scan_repository(root),
        key=lambda file: file.path,
    )

    selected = files[:limit]

    lines = [
        f"{root.name}/"
    ]

    seen_directories = set()

    for file in selected:

        parts = PurePosixPath(
            file.path
        ).parts

        for index in range(
            len(parts) - 1
        ):

            directory = "/".join(
                parts[:index + 1]
            )

            if directory in seen_directories:
                continue

            seen_directories.add(directory)

            indent = "    " * (index + 1)

            lines.append(
                f"{indent}{parts[index]}/"
            )

        indent = "    " * len(parts)

        lines.append(
            f"{indent}{parts[-1]}"
        )

    return {

        "repository": root.name,

        "total_files": len(files),

        "returned_files": len(selected),

        "truncated": len(files) > limit,

        "tree": "\n".join(lines),

        "files": [
            {
                "path": file.path,
                "language": file.language,
                "size": file.size,
            }

            for file in selected
        ],
    }