# Security

## Reporting

Report vulnerabilities privately through GitHub's "Report a vulnerability"
button on the Security tab of the repository. Please do not open a public
issue for them.

## What RepoMind does

- Reads files in the repository you point it at; writes only to `.repomind/`.
- Never executes indexed code.
- Skips symbolic links and Windows junctions.
- Excludes ignored files and common secret file names.

## What it does not do

- It does not detect secrets inside files.
- It does not encrypt `.repomind/`.
- It is not a sandbox. A file swapped between a path check and a read is not
  protected against.
- Retrieved code and memories are untrusted text. A repository can contain
  instructions aimed at your agent; review what the agent does with them.
