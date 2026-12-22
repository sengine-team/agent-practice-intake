"""Module entry point for ``python -m intake_cli``."""

from __future__ import annotations

import sys

from intake_cli.cli import main

if __name__ == "__main__":
    sys.exit(main())
