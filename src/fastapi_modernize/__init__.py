"""fastapi-modernize: version-accurate FastAPI modernization knowledge catalog, scanner, and fixer.

Reuses the engine from ``python-modernize`` and adds the FastAPI catalog (FastAPI 0.95 – 0.165,
including the Pydantic v1 -> v2 migration that FastAPI 0.100+ requires by 0.126).
"""

__version__ = "0.1.0"

__all__ = ["__version__"]
