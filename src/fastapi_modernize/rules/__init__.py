"""Executable rule detectors for FastAPI (bound 1:1 to ``track = "ast"`` passports by ``id``)."""

from python_modernize.engine.rule import Rule, registered_rules

from fastapi_modernize.rules import (  # noqa: F401  (importing registers the rules)
    app_config,
    params,
    pydantic_v2,
)

__all__ = ["Rule", "all_rules", "registered_rules"]


def all_rules() -> list[Rule]:
    return registered_rules("fastapi_modernize")
