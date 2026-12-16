import sys

from rich.console import Console

# Redirected Windows output uses a legacy code page that cannot
# encode spinner or source characters. Replace them, do not crash.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

console = Console()
