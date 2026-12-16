# Command reference

Generated from each command's `--help` output.

## repomind doctor

```text

 Usage: repomind doctor [OPTIONS]

 Check system and dependency compatibility.

┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --help        <bool>  Show this message and exit.                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind scan

```text

 Usage: repomind scan [OPTIONS] [path]

 Scan a repository and discover indexable files.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│   path      <dir>  Project directory to scan. [default: .]                            │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --show-files        <bool>  Display every eligible file.                              │
│ --help              <bool>  Show this message and exit.                               │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind chunks

```text

 Usage: repomind chunks [OPTIONS] [path]

 Parse and preview intelligent repository chunks.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│   path      <dir>  Project directory to inspect. [default: .]                         │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --limit               <int range> [x>=1]  Maximum number of chunks to display.        │
│                                           [default: 20]                               │
│ --show-content        <bool>              Display source code inside each chunk.      │
│ --help                <bool>              Show this message and exit.                 │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind model-setup

```text

 Usage: repomind model-setup [OPTIONS]

 Download and prepare the local embedding model.

┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --help        <bool>  Show this message and exit.                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind embed-demo

```text

 Usage: repomind embed-demo [OPTIONS] [query]

 Demonstrate local semantic code retrieval.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│   query      <str>  Search query for the embedding demo.                              │
│                     [default: Where are user passwords validated?]                    │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --help        <bool>  Show this message and exit.                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind init

```text

 Usage: repomind init [OPTIONS] [path]

 Initialize and index a repository.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│   path      <dir>  [default: .]                                                       │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --help        <bool>  Show this message and exit.                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind index

```text

 Usage: repomind index [OPTIONS] [path]

 Incrementally update an existing repository index.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│   path      <dir>  [default: .]                                                       │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --rebuild        <bool>  Force a complete repository rebuild.                         │
│ --help           <bool>  Show this message and exit.                                  │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind status

```text

 Usage: repomind status [OPTIONS] [path]

 Display repository indexing statistics.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│   path      <dir>  [default: .]                                                       │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --help        <bool>  Show this message and exit.                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind search

```text

 Usage: repomind search [OPTIONS] {query}

 Search indexed repository code using semantic, keyword, or hybrid retrieval.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│ *    query      <str>  Natural language query to search. [required]                   │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --path                  <dir>                    Indexed repository directory.        │
│                                                  [default: .]                         │
│ --top-k         -k      <int range> [1<=x<=100]  Maximum number of results.           │
│                                                  [default: 5]                         │
│ --show-content          <bool>                   Display retrieved source code.       │
│ --mode                  <str>                    Search mode: semantic, keyword or    │
│                                                  hybrid.                              │
│                                                  [default: hybrid]                    │
│ --source-only           <bool>                   Exclude tests and documentation from │
│                                                  results.                             │
│ --json                  <bool>                   Return machine-readable JSON.        │
│ --help                  <bool>                   Show this message and exit.          │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind visualize

```text

 Usage: repomind visualize [OPTIONS]

 Show the indexed embeddings as a 3D picture in the browser.

┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --path                 <dir>   Repository directory. [default: .]                     │
│ --open    --no-open    <bool>  [default: open]                                        │
│ --help                 <bool>  Show this message and exit.                            │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind serve

```text

 Usage: repomind serve [OPTIONS]

 Start the RepoMind MCP server.

┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --path        <dir>   Repository directory. [default: .]                              │
│ --help        <bool>  Show this message and exit.                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind tree

```text

 Usage: repomind tree [OPTIONS]

 Display the repository structure.

┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --path         <dir>                     [default: .]                                 │
│ --limit        <int range> [1<=x<=1000]  [default: 200]                               │
│ --json         <bool>                                                                 │
│ --help         <bool>                    Show this message and exit.                  │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind deps

```text

 Usage: repomind deps [OPTIONS] {file_path}

 Inspect internal file dependencies.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│ *    file_path      <str>  [required]                                                 │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --path             <dir>                    [default: .]                              │
│ --direction        <str>                    [default: outgoing]                       │
│ --depth            <int range> [1<=x<=10]   [default: 1]                              │
│ --limit            <int range> [1<=x<=500]  [default: 100]                            │
│ --json             <bool>                                                             │
│ --help             <bool>                   Show this message and exit.               │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind remember

```text

 Usage: repomind remember [OPTIONS] {title} {content}

 Save persistent project memory.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│ *    title        <str>  [required]                                                   │
│ *    content      <str>  [required]                                                   │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --kind        <str>   [default: note]                                                 │
│ --path        <dir>   [default: .]                                                    │
│ --help        <bool>  Show this message and exit.                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind memories

```text

 Usage: repomind memories [OPTIONS]

 Search or list saved project memories.

┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --query  -q      <str>                                                                │
│ --kind           <str>                                                                │
│ --limit          <int range> [1<=x<=20]  [default: 10]                                │
│ --path           <dir>                   [default: .]                                 │
│ --help           <bool>                  Show this message and exit.                  │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

## repomind forget

```text

 Usage: repomind forget [OPTIONS] {memory_id}

 Delete a saved project memory by ID.

┌─ Arguments ───────────────────────────────────────────────────────────────────────────┐
│ *    memory_id      <int>  [required]                                                 │
└───────────────────────────────────────────────────────────────────────────────────────┘
┌─ Options ─────────────────────────────────────────────────────────────────────────────┐
│ --path        <dir>   [default: .]                                                    │
│ --help        <bool>  Show this message and exit.                                     │
└───────────────────────────────────────────────────────────────────────────────────────┘
```
