"""Shared helpers for the FastAPI rule detectors."""

import ast

from python_modernize.engine import sugg
from python_modernize.engine.astutil import dotted_name
from python_modernize.engine.context import FileContext, Tri
from python_modernize.engine.rule import Edit
from python_modernize.engine.scopes import Binding

# FastAPI parameter markers: `from fastapi import X` / `fastapi.X` / `fastapi.params.X`.
PARAM_MARKERS = ("Query", "Path", "Header", "Cookie", "Body", "Form", "File", "Depends", "Security")
DEPENDENCY_MARKERS = ("Depends", "Security")
ROUTE_METHODS = frozenset(
    {"get", "put", "post", "delete", "options", "head", "patch", "trace", "api_route", "websocket"}
)
PYDANTIC_BASES = ("pydantic.BaseModel", "pydantic.BaseSettings", "pydantic.generics.GenericModel")

# Pydantic v1 `Config` keys -> Pydantic v2 `model_config` / `ConfigDict` keys (None = no equivalent).
CONFIG_KEY_MAP: dict[str, str | None] = {
    "orm_mode": "from_attributes",
    "allow_population_by_field_name": "populate_by_name",
    "allow_population_by_field_alias": None,
    "schema_extra": "json_schema_extra",
    "validate_all": "validate_default",
    "anystr_lower": "str_to_lower",
    "anystr_upper": "str_to_upper",
    "anystr_strip_whitespace": "str_strip_whitespace",
    "min_anystr_length": "str_min_length",
    "max_anystr_length": "str_max_length",
    "keep_untouched": "ignored_types",
    "allow_mutation": "frozen",  # inverted!
    "smart_union": None,
    "underscore_attrs_are_private": None,
    "json_encoders": None,
    "error_msg_templates": None,
    "fields": None,
    "getter_dict": None,
    "copy_on_model_validation": None,
    "use_enum_values": "use_enum_values",
    "extra": "extra",
    "arbitrary_types_allowed": "arbitrary_types_allowed",
    "validate_assignment": "validate_assignment",
    "populate_by_name": "populate_by_name",
    "from_attributes": "from_attributes",
}

# Pydantic v1 methods -> v2 replacements.
METHOD_MAP: dict[str, str] = {
    "dict": "model_dump",
    "json": "model_dump_json",
    "parse_obj": "model_validate",
    "parse_raw": "model_validate_json",
    "schema": "model_json_schema",
    "schema_json": None,  # `model_json_schema()` then `json.dumps`
    "copy": "model_copy",
    "construct": "model_construct",
    "update_forward_refs": "model_rebuild",
    "parse_file": None,  # `model_validate_json(path.read_text())`
    "parse_raw_as": None,
}

V1_REMOVED_IMPORTS: dict[str, str | None] = {
    "BaseSettings": "pydantic_settings.BaseSettings",
    "Extra": "`model_config = ConfigDict(extra=...)`",
    "ModelField": "removed without replacement",
    "Undefined": "removed; use `PydanticUndefined`",
    "PYDCONFIG": "removed; use `ConfigDict`",
    "validator": "field_validator",
    "root_validator": "model_validator",
    "validate_arguments": "validate_call",
    "GenericModel": "a `BaseModel` with `Generic[...]` (`class Page(BaseModel, Generic[T])`)",
    "Color": "`pydantic_extra_types.Color`",
    "PaymentCardBrand": "`pydantic_extra_types.PaymentCardBrand`",
    "PaymentCardNumber": "`pydantic_extra_types.PaymentCardNumber`",
    "PydanticTypeError": "`pydantic_core.PydanticCustomError`",
    "PydanticValueError": "`pydantic_core.PydanticCustomError`",
    "ByteSize": "`pydantic_core.ByteSize`",
}

# Pydantic v1 submodules: v2 keeps them only as deprecated shims (`pydantic.deprecated.*`,
# removed in Pydantic 3).  Import the public names from `pydantic` / `pydantic_settings` instead.
V1_SUBMODULES: frozenset[str] = frozenset(
    {
        "utils",
        "typing",
        "main",
        "class_validators",
        "fields",
        "json",
        "env_settings",
        "error_wrappers",
        "generics",
        "tools",
        "datetime_parse",
        "schema",
        "networks",
        "color",
        "types",
        "dataclasses",
        "version",
        "parse",
    }
)


def param_call(ctx: FileContext, node: ast.AST, *names: str) -> str | None:
    """The FastAPI parameter marker a ``Call`` node constructs (``Query``, ``Depends``, ...) or ``None``."""
    if not isinstance(node, ast.Call):
        return None
    targets: list[str] = []
    for name in names:
        targets.extend((f"fastapi.{name}", f"fastapi.params.{name}"))
    if ctx.resolves_to(node.func, *targets) is not Tri.YES:
        return None
    dotted = dotted_name(node.func)
    return dotted.rsplit(".", 1)[-1] if dotted else None


def has_star(call: ast.Call) -> bool:
    return any(isinstance(a, ast.Starred) for a in call.args) or any(
        kw.arg is None for kw in call.keywords
    )


def call_args_text(
    ctx: FileContext, call: ast.Call, *, drop: set[str] | None = None, drop_first: bool = False
) -> str:
    parts: list[str] = []
    for index, arg in enumerate(call.args):
        if drop_first and index == 0:
            continue
        parts.append(
            f"*{ctx.segment(arg.value)}" if isinstance(arg, ast.Starred) else ctx.segment(arg)
        )
    for kw in call.keywords:
        if drop and kw.arg in drop:
            continue
        parts.append(f"**{ctx.segment(kw.value)}" if kw.arg is None else ctx.segment(kw))
    return ", ".join(parts)


def default_for(func: ast.FunctionDef | ast.AsyncFunctionDef, arg: ast.arg) -> ast.AST | None:
    """The default expression bound to ``arg`` (positional or keyword-only), if any."""
    a = func.args
    pos = [*a.posonlyargs, *a.args]
    if arg in pos:
        index = pos.index(arg)
        offset = len(pos) - len(a.defaults)
        return a.defaults[index - offset] if index >= offset else None
    if arg in a.kwonlyargs:
        return a.kw_defaults[a.kwonlyargs.index(arg)]
    return None


def is_route_handler(ctx: FileContext, func: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for dec in func.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        if isinstance(target, ast.Attribute) and target.attr in ROUTE_METHODS:
            return True
        dotted = dotted_name(target)
        if dotted in ("app.websocket", "router.websocket") or (
            dotted and dotted.endswith(".api_route")
        ):
            return True
    return False


def referenced_as_dependency(
    ctx: FileContext, func: ast.FunctionDef | ast.AsyncFunctionDef
) -> bool:
    """True when some ``Depends(name)`` / ``Security(name)`` call in the file names this function."""
    for node in ast.walk(ctx.tree.tree):
        if not isinstance(node, ast.Call) or param_call(ctx, node, "Depends", "Security") is None:
            continue
        if node.args and isinstance(node.args[0], ast.Name) and node.args[0].id == func.name:
            return True
    return False


def ensure_typing_import(ctx: FileContext, name: str, at: ast.AST) -> tuple[str, list[Edit]]:
    """Spelling for ``typing.<name>`` plus the edit that imports it when missing."""
    existing = ctx.resolver.lookup(at, name)
    if existing is not None and existing.kind == "from-import" and existing.attr == name:
        return name, []
    if existing is not None and existing.kind == "import" and existing.module == "typing":
        return f"{existing.name}.{name}", []
    if (
        existing is not None
        and existing.kind == "import"
        and existing.module == "typing_extensions"
    ):
        return f"{existing.name}.{name}", []
    # Extend the first `from typing import ...` statement, else add a new import.
    for stmt in ctx.tree.tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.level == 0 and stmt.module == "typing":
            if all(alias.name != name for alias in stmt.names):
                last = stmt.names[-1]
                span = ctx.span(last)
                return name, [Edit(span.end.offset, span.end.offset, f", {name}")]
            return name, []
    plan = sugg.plan_new_symbol(ctx, f"typing.{name}", at=at)
    if plan is None:
        return f"typing.{name}", []
    # plan_new_symbol's import fix is materialized by the engine through Suggestion.import_fixes;
    # callers that need a plain edit use the qualified spelling instead.
    return f"typing.{name}", []


def ensure_pydantic_import(ctx: FileContext, name: str) -> tuple[str, Edit | None]:
    """Spelling for ``pydantic.<name>`` plus an edit extending an existing ``from pydantic import``."""
    for stmt in ctx.tree.tree.body:
        if isinstance(stmt, ast.ImportFrom) and stmt.level == 0 and stmt.module == "pydantic":
            if all(alias.name != name for alias in stmt.names):
                last = stmt.names[-1]
                span = ctx.span(last)
                return name, Edit(span.end.offset, span.end.offset, f", {name}")
            return name, None
    return f"pydantic.{name}", None


def class_bases_pydantic(ctx: FileContext, cls: ast.ClassDef) -> bool:
    for base in cls.bases:
        target = base.func if isinstance(base, ast.Call) else base
        dotted = dotted_name(target)
        if dotted and ctx.resolves_to(target, *PYDANTIC_BASES) is Tri.YES:
            return True
        if dotted and dotted.rsplit(".", 1)[-1].startswith("BaseModel"):
            return True
    return False


def pydantic_classes(ctx: FileContext) -> dict[str, ast.ClassDef]:
    """Classes in this file that derive (directly) from a Pydantic base."""
    out: dict[str, ast.ClassDef] = {}
    for node in ast.walk(ctx.tree.tree):
        if isinstance(node, ast.ClassDef) and class_bases_pydantic(ctx, node):
            out.setdefault(node.name, node)
    return out


def receiver_is_model(ctx: FileContext, call: ast.Call, models: dict[str, ast.ClassDef]) -> bool:
    """True when the receiver of ``call`` is provably a Pydantic model (self / cls / model class)."""
    recv = call.func.value  # type: ignore[attr-defined]
    if isinstance(recv, ast.Name):
        if recv.id == "self":
            cls = ctx.enclosing_class(call)
            return cls is not None and (cls.name in models or class_bases_pydantic(ctx, cls))
        if recv.id == "cls":
            cls = ctx.enclosing_class(call)
            return cls is not None and (cls.name in models or class_bases_pydantic(ctx, cls))
        if recv.id in models:
            return True
    return False


def binding_kind(ctx: FileContext, node: ast.AST) -> Binding | None:
    resolution = ctx.resolve(node)
    return resolution.binding if resolution else None


def keyword_name_edit(ctx: FileContext, kw: ast.keyword, new_name: str) -> Edit:
    span = ctx.span(kw)
    return Edit(span.start.offset, span.start.offset + len(kw.arg or ""), new_name)
