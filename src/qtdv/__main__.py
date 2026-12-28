"""Lets ``python -m qtdv`` and the portable builds start the app."""

import sys

from qtdv.cli import main

if __name__ == "__main__":
    sys.exit(main())
