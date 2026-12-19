"""Entry point: python -B -m format_validator compare < input.json"""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
