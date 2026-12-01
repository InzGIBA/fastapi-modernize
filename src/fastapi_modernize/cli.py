"""Entry point for the ``fastapi-modernize`` console script."""

import sys

from python_modernize.engine.app import run_cli

from fastapi_modernize.flavor import FLAVOR


def main(argv: list[str] | None = None) -> int:
    return run_cli(FLAVOR, argv)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
