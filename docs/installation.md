# Installation

## Requirements

- Python 3.11 or later. Developed on 3.11.9.
- SQLite with FTS5 (included in the python.org Windows builds).
- Git, to clone the repository.
- About 450 MiB of free memory while indexing (see
  [benchmarks](benchmarks.md)).

## Install

```powershell
git clone https://github.com/adishshah29-eng/repomind.git
cd repomind
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ".[mcp]"
repomind doctor
repomind model-setup
```

Leave out `[mcp]` if you only want the command line.

On macOS or Linux, activate with `source .venv/bin/activate`. Not tested yet.

## Offline use

`model-setup` is the step that downloads the model
(`BAAI/bge-small-en-v1.5`) to `~/.cache/repomind/models`. After that,
indexing and search load it from that folder only. This has not been tested
with the network physically disconnected.

## Uninstall

`python -m pip uninstall repomind`, then delete `~/.cache/repomind` and the
`.repomind/` folder in each project you indexed. `.repomind/memory.db` holds
your saved memories.

## Troubleshooting

| Message | What to do |
|---|---|
| `Repository index not found` | Run `repomind init <project>` |
| `Repository is already indexed` | Run `repomind index <project>` |
| `Chunking version mismatch` or `Embedding model mismatch` | Run `repomind index <project> --rebuild` |
| Model cannot be loaded | Run `repomind model-setup` while online |
