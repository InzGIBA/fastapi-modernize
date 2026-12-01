"""Pydantic v1 -> v2 migration rules for FastAPI projects (required by FastAPI 0.100+, mandatory since 0.126)."""

import ast
from typing import ClassVar

from python_modernize.engine.context import Tri
from python_modernize.engine.rule import Edit, Rule, Suggestion, rule

from fastapi_modernize.rules._util import (
    CONFIG_KEY_MAP,
    V1_REMOVED_IMPORTS,
    V1_SUBMODULES,
    class_bases_pydantic,
    ensure_pydantic_import,
    pydantic_classes,
    receiver_is_model,
)


def _fix(message: str, edits: tuple[Edit, ...], display: str | None = None) -> Suggestion:
    return Suggestion(message, edits, "expr", (), (), display)


def _is_pydantic_call(ctx, node: ast.AST, *names: str) -> str | None:
    if not isinstance(node, ast.Call):
        return None
    targets = [
        t
        for n in names
        for t in (f"pydantic.{n}", f"pydantic.class_validators.{n}", f"pydantic.fields.{n}")
    ]
    if ctx.resolves_to(node.func, *targets) is not Tri.YES:
        return None
    dotted = ctx.resolve(node.func)
    return dotted.path.rsplit(".", 1)[-1] if dotted else None


@rule
class PydanticV1Validators(Rule):
    """``@validator("f")`` -> ``@field_validator("f")``; ``@root_validator`` -> ``@model_validator``."""

    id = "pydantic-v1-validators"
    roots = (ast.Call, ast.Attribute, ast.Name)
    needles = ("validator",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if isinstance(node, ast.Call):
            target = node.func
        else:
            target = node
            parent = ctx.tree.parent(node)
            if isinstance(parent, ast.Call) and parent.func is node:
                return  # reported (with its arguments) by the Call visit
        dotted = ctx.resolve(target)
        dotted_path = dotted.path if dotted else None
        if dotted_path is None:
            return
        if dotted_path.rsplit(".", 1)[-1] not in (
            "validator",
            "root_validator",
        ) or not dotted_path.startswith("pydantic"):
            return
        is_root = dotted_path.endswith("root_validator")
        new_name = "model_validator" if is_root else "field_validator"
        if not isinstance(node, ast.Call):
            # bare reference (`@root_validator` without parentheses, aliasing): rename the symbol only
            span = ctx.span(target)
            ctx.emit(
                self,
                node,
                suggestion=Suggestion(
                    f"use `{new_name}`",
                    (
                        Edit(span.start.offset, span.end.offset, new_name),
                        *_classmethod_edit(ctx, node),
                    ),
                    "expr",
                    (),
                    _rename_import(ctx, dotted.binding, new_name),
                ),
            )
            return
        args_text: list[str] = []
        notes: list[str] = []
        positional: list[str] = []
        for arg in node.args:
            positional.append(ctx.segment(arg))
        for kw in node.keywords:
            if kw.arg == "pre":
                positional.append(f'mode="{"before" if _is_true(kw.value) else "after"}"')
            elif kw.arg == "allow_reuse":
                continue  # no longer needed in v2
            elif kw.arg == "each_item":
                notes.append(
                    "`each_item=True` has no v2 equivalent: annotate the container element type (`list[Annotated[int, Field(ge=0)]]`) or use `Annotated` on the field"
                )
            elif kw.arg == "always":
                notes.append(
                    "`always=True` becomes `Field(validate_default=True)` on the field (plus the validator still running)"
                )
            else:
                positional.append(ctx.segment(kw))
        if is_root and not any(p.startswith("mode=") for p in positional):
            positional.append('mode="after"')
        args_text = positional
        span = ctx.span(node.func)
        spelling = new_name
        edits: list[Edit] = [Edit(span.start.offset, span.end.offset, spelling)]
        new_args = ", ".join(positional)
        call_end = ctx.span(node).end.offset
        open_paren = ctx.source.index("(", span.end.offset, call_end)
        if ctx.source[open_paren + 1 : call_end - 1] != new_args:
            edits.append(Edit(open_paren + 1, call_end - 1, new_args))
        classmethod_edit = _classmethod_edit(ctx, node)
        edits.extend(classmethod_edit)
        if not classmethod_edit:
            notes.insert(0, "add `@classmethod` under the validator (v1 `@validator` implied it)")
        import_fixes = _rename_import(ctx, dotted.binding, new_name)
        builder = ctx.emit(
            self,
            node,
            suggestion=Suggestion(
                f"use `{new_name}`",
                tuple(edits),
                "expr",
                (),
                import_fixes,
                display=f"{spelling}({', '.join(args_text)})",
            ),
        )
        if notes:
            builder.check("; ".join(notes), verified_by="build")


def _is_true(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and node.value is True


def _classmethod_edit(ctx, decorator: ast.AST) -> list[Edit]:
    """Insert ``@classmethod`` under ``decorator`` when its function lacks one (v1 implied it)."""
    func = ctx.tree.parent(decorator)
    if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return []
    for dec in func.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        name = target.attr if isinstance(target, ast.Attribute) else getattr(target, "id", None)
        if name == "classmethod":
            return []
    at = ctx.span(decorator).start.offset
    while at > 0 and ctx.source[at - 1] in " \t":
        at -= 1
    if at == 0 or ctx.source[at - 1] != "@":
        return []
    indent = ctx.source[ctx.smap.line_span(ctx.span(decorator).start.line)[0] : at - 1]
    line_end = ctx.smap.line_span(ctx.span(decorator).end.line)[1]
    return [Edit(line_end, line_end, f"{indent}@classmethod\n")]


def _rename_import(ctx, binding, new_attr: str) -> tuple:
    if binding.kind == "from-import":
        from python_modernize.engine.rule import ImportFix

        return (ImportFix(binding, binding.name, "rename", new_attr=new_attr),)
    return ()


@rule
class PydanticV1Config(Rule):
    """``class Config: orm_mode = True`` -> ``model_config = ConfigDict(from_attributes=True)``."""

    id = "pydantic-v1-config"
    roots = (ast.ClassDef,)
    needles = ("Config",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        cls = node
        if not isinstance(cls, ast.ClassDef) or cls.name != "Config" or cls.bases or cls.keywords:
            return
        parent = ctx.tree.parent(cls)
        if not (isinstance(parent, ast.ClassDef) and class_bases_pydantic(ctx, parent)):
            return
        entries: list[str] = []
        notes: list[str] = []
        simple = True
        for stmt in cls.body:
            if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
                continue  # docstring
            if not (
                isinstance(stmt, ast.Assign)
                and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)
            ):
                simple = False
                continue
            key = stmt.targets[0].id  # type: ignore[attr-defined]
            value = ctx.segment(stmt.value)
            mapped = CONFIG_KEY_MAP.get(key, key)
            if mapped is None:
                notes.append(f"`{key}` has no v2 equivalent (handle per field / method)")
                continue
            if key == "allow_mutation":
                entries.append(f"frozen={invert_bool(value)}")  # inverted: `False` -> `frozen=True`
                continue
            entries.append(f"{mapped}={value}")
        if not simple or notes:
            ctx.emit(self, cls).check(
                "convert `class Config` to `model_config = ConfigDict(...)`"
                + (
                    f"; {'; '.join(notes)}"
                    if notes
                    else " (non-assignment statements need a manual port)"
                )
                + f"; suggested: model_config = ConfigDict({', '.join(entries)})",
                verified_by="build",
            )
            return
        spelling, import_edit = ensure_pydantic_import(ctx, "ConfigDict")
        span = ctx.span(cls)
        indent = " " * (span.start.col - 1)
        replacement = f"{indent}model_config = {spelling}({', '.join(entries)})"
        line_start = ctx.smap.line_span(span.start.line)[0]
        edits = [Edit(line_start, span.end.offset, replacement)]
        if import_edit is not None:
            edits.append(import_edit)
        ctx.emit(
            self,
            cls,
            suggestion=_fix(
                "replace `class Config` with `model_config = ConfigDict(...)`",
                tuple(edits),
                display=f"model_config = ConfigDict({', '.join(entries)})",
            ),
        )


def invert_bool(value: str) -> str:
    return "False" if value in ("True", "1") else "True"


@rule
class PydanticV1Methods(Rule):
    """``model.dict()`` -> ``model_dump()``; ``Model.parse_obj(x)`` -> ``Model.model_validate(x)``; ..."""

    id = "pydantic-v1-methods"
    roots = (ast.Call,)
    needles = ()

    _RENAME: ClassVar[dict[str, str]] = {
        "dict": "model_dump",
        "json": "model_dump_json",
        "parse_obj": "model_validate",
        "parse_raw": "model_validate_json",
        "schema": "model_json_schema",
        "copy": "model_copy",
        "construct": "model_construct",
        "update_forward_refs": "model_rebuild",
        "from_orm": "model_validate",
    }
    _NO_REPLACEMENT: ClassVar[dict[str, str]] = {
        "schema_json": "`schema_json` -> `model_json_schema()` + `json.dumps`",
        "parse_file": "`parse_file` -> `model_validate_json(path.read_text())`",
        "parse_raw_as": "`parse_raw_as` -> `TypeAdapter(T).validate_json(...)`",
    }
    _INSTANCE_LEVEL = ("dict", "json", "copy")
    _CLASS_LEVEL = (
        "parse_obj",
        "parse_raw",
        "schema",
        "construct",
        "update_forward_refs",
        "from_orm",
    )
    _ATTR_RENAME: ClassVar[dict[str, str]] = {"__fields__": "model_fields"}

    def check(self, ctx) -> None:  # type: ignore[override]
        models = pydantic_classes(ctx)
        typed = model_typed_names(ctx, models)
        for node in ast.walk(ctx.tree.tree):
            if isinstance(node, ast.Attribute) and node.attr in self._ATTR_RENAME:
                recv = node.value
                if isinstance(recv, ast.Name) and (recv.id in models or recv.id == "cls"):
                    new = self._ATTR_RENAME[node.attr]
                    span = ctx.span(node)
                    ctx.emit(
                        self,
                        node,
                        span=span,
                        suggestion=_fix(
                            f"use `{new}` (values are `FieldInfo`, not `ModelField`)",
                            (Edit(span.end.offset - len(node.attr), span.end.offset, new),),
                            display=f"{ctx.segment(recv)}.{new}",
                        ),
                    )
                continue
            if not isinstance(node, ast.Call):
                continue
            if isinstance(node.func, ast.Attribute):
                name = node.func.attr
            elif isinstance(node.func, ast.Name):
                name = node.func.id  # module-level helpers: `parse_obj_as(...)`
            else:
                continue
            if name == "parse_obj_as" and len(node.args) == 2:
                self._parse_obj_as(ctx, node)
                continue
            if not isinstance(node.func, ast.Attribute):
                continue
            if name not in self._RENAME and name not in self._NO_REPLACEMENT:
                continue
            # `user = User(...)` / `User.parse_obj(...)` assignments type the receiver as a model.
            recv = node.func.value
            proven = receiver_is_model(ctx, node, models) or (
                isinstance(recv, ast.Name) and (id(ctx.tree.scope_root(recv)), recv.id) in typed
            )
            if name in self._INSTANCE_LEVEL and not proven:
                continue  # too ambiguous without a proven model receiver
            span = ctx.span(node.func)
            new = self._RENAME.get(name)
            if new is None:
                ctx.emit(self, node, span=span).check(
                    f"`{name}()` has no direct v2 replacement: {self._NO_REPLACEMENT[name]}",
                    verified_by="reading",
                )
                continue
            kw_note = None
            if name in ("dict", "json") and any(
                kw.arg in ("exclude_none", "exclude_defaults", "by_alias", "include", "exclude")
                for kw in node.keywords
            ):
                kw_note = (
                    "`exclude_none`/`exclude_defaults`/`exclude_unset`/`by_alias` keep their names;"
                    " nested `include`/`exclude` are keyed by field name (v1 used aliases)"
                )
            if name == "copy":
                kw_note = "`Model.copy()` -> `model_copy(update=..., deep=...)` (v1 `copy()` was deep by default, v2 `model_copy()` is shallow)"
            if name == "from_orm":
                kw_note = "`from_orm()` -> `model_validate()`; the model needs `model_config = ConfigDict(from_attributes=True)`"
            fspan = ctx.span(node.func)
            edit = Edit(fspan.end.offset - len(name), fspan.end.offset, new)
            builder = ctx.emit(
                self,
                node,
                suggestion=_fix(
                    f"use `{new}()`", (edit,), display=f"{ctx.segment(recv)}.{new}(...)"
                ),
            )
            if kw_note:
                builder.check(kw_note, verified_by="build")
            if name in self._CLASS_LEVEL and not receiver_is_model(ctx, node, models):
                builder.check(
                    "verify the receiver is a Pydantic v1 `BaseModel` subclass", verified_by="build"
                )

    def _parse_obj_as(self, ctx, node: ast.Call) -> None:
        """``pydantic.parse_obj_as(T, obj)`` -> ``TypeAdapter(T).validate_python(obj)``."""
        if ctx.resolves_to(node.func, "pydantic.parse_obj_as") is not Tri.YES:
            return
        spelling, import_edit = ensure_pydantic_import(ctx, "TypeAdapter")
        span = ctx.span(node)
        replacement = (
            f"{spelling}({ctx.segment(node.args[0])}).validate_python({ctx.segment(node.args[1])})"
        )
        edits: list[Edit] = [Edit(span.start.offset, span.end.offset, replacement)]
        if import_edit is not None:
            edits.append(import_edit)
        resolution = ctx.resolve(node.func)
        import_fixes: tuple = ()
        if resolution is not None and resolution.binding.kind == "from-import":
            from python_modernize.engine.rule import ImportFix

            import_fixes = (ImportFix(resolution.binding, resolution.binding.name, "remove"),)
        ctx.emit(
            self,
            node,
            suggestion=Suggestion(
                "use `TypeAdapter(T).validate_python(obj)`",
                tuple(edits),
                "expr",
                (),
                import_fixes,
                display=replacement,
            ),
        )


@rule
class PydanticV1Imports(Rule):
    """``from pydantic import BaseSettings`` -> ``from pydantic_settings import BaseSettings``; removed names."""

    id = "pydantic-v1-imports"
    roots = (ast.ImportFrom,)
    needles = ("pydantic",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if not isinstance(node, ast.ImportFrom) or node.level != 0:
            return
        if node.module != "pydantic":
            # `from pydantic.utils import lenient_issubclass` and friends: deprecated shims in v2.
            submodule = (node.module or "").split(".", 1)[1] if "." in (node.module or "") else ""
            if (
                node.module is not None
                and node.module.startswith("pydantic.")
                and submodule in V1_SUBMODULES
            ):
                ctx.emit(self, node).check(
                    f"`{node.module}` is a Pydantic v1 submodule kept only as a deprecated shim in v2"
                    " (removed in Pydantic 3): import the public name from `pydantic` / `pydantic_settings` / `pydantic_core`",
                    verified_by="build",
                )
            return
        for alias in node.names:
            if alias.name not in V1_REMOVED_IMPORTS or alias.name in (
                "validator",
                "root_validator",
            ):
                continue
            target = V1_REMOVED_IMPORTS[alias.name]
            span = ctx.span(alias)
            if alias.name == "BaseSettings":
                local = alias.asname or alias.name
                ctx.emit(
                    self,
                    node,
                    span=span,
                    suggestion=_fix(
                        "import `BaseSettings` from `pydantic_settings`",
                        _split_import_edits(ctx, node, alias, "pydantic_settings", local),
                        display=f"from pydantic_settings import {local}",
                    ),
                )
                continue
            ctx.emit(
                self,
                node,
                span=span,
                message=f"`pydantic.{alias.name}` was removed in Pydantic v2: use {target or 'the v2 equivalent'}",
            )


@rule
class PydanticV1Namespace(Rule):
    """``from pydantic.v1 import ...`` was removed in FastAPI 0.128 (Pydantic v1 dropped in 0.126)."""

    id = "pydantic-v1-namespace"
    roots = (ast.ImportFrom, ast.Import)
    needles = ("pydantic.v1",)

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if (
            isinstance(node, ast.ImportFrom)
            and node.level == 0
            and (node.module or "").startswith("pydantic.v1")
        ):
            ctx.emit(
                self,
                node,
                message="`pydantic.v1` is unsupported by FastAPI >= 0.128 (`PydanticV1NotSupportedError`): migrate the model to Pydantic v2",
            )
        elif isinstance(node, ast.Import) and any(
            a.name.startswith("pydantic.v1") for a in node.names
        ):
            ctx.emit(
                self,
                node,
                message="`pydantic.v1` is unsupported by FastAPI >= 0.128: migrate the model to Pydantic v2",
            )


@rule
class PydanticV1FieldArgs(Rule):
    """``Field(min_items=1, regex=..., const=True)`` -> ``Field(min_length=1, pattern=..., Literal[...])``."""

    id = "pydantic-v1-field-args"
    roots = (ast.Call,)
    needles = ("Field",)

    _RENAME: ClassVar[dict[str, str]] = {
        "min_items": "min_length",
        "max_items": "max_length",
        "regex": "pattern",
        "min_anystr_length": "min_length",
        "max_anystr_length": "max_length",
    }

    def match(self, ctx, node: ast.AST) -> None:  # type: ignore[override]
        if _is_pydantic_call(ctx, node, "Field") is None:
            return
        edits: list[Edit] = []
        display: list[str] = []
        for kw in node.keywords:
            if kw.arg in self._RENAME:
                new = self._RENAME[kw.arg]
                edits.append(
                    Edit(ctx.span(kw).start.offset, ctx.span(kw).start.offset + len(kw.arg), new)
                )
                display.append(f"{new}={ctx.segment(kw.value)}")
            elif kw.arg == "const":
                builder = ctx.emit(self, node, span=ctx.span(kw))
                builder.check(
                    '`const=True` -> type the field as `Literal[value]` (e.g. `kind: Literal["fixed"] = "fixed"`)',
                    verified_by="build",
                )
        if edits:
            ctx.emit(
                self,
                node,
                suggestion=_fix(
                    "rename the Pydantic v1 field arguments",
                    tuple(edits),
                    display=", ".join(display),
                ),
            )


def _split_import_edits(
    ctx, stmt: ast.ImportFrom, alias: ast.alias, module: str, local: str
) -> tuple[Edit, ...]:
    """Move one alias to its own ``from <module> import`` statement below ``stmt``."""
    names = [a for a in stmt.names if a is not alias]
    line_start = ctx.smap.line_span(stmt.lineno)[0]
    line_end = ctx.smap.line_span(stmt.end_lineno)[1]
    indent = " " * (ctx.span(stmt).start.col - 1)
    if not names:
        return (Edit(line_start, line_end, f"{indent}from {module} import {local}\n"),)
    rendered = ", ".join((a.name if a.asname is None else f"{a.name} as {a.asname}") for a in names)
    return (
        Edit(
            line_start,
            line_end,
            f"{indent}from {stmt.module} import {rendered}\n{indent}from {module} import {local}\n",
        ),
    )


def model_typed_names(ctx, models: dict[str, ast.ClassDef]) -> set[tuple[int, str]]:
    """``(scope-root id, name)`` pairs bound to a model instance (``user = User(...)``).

    Only names bound *exactly once* in their function (and never a parameter there) qualify,
    so a later rebinding (``user = load()``) or a loop variable cannot widen the match.
    """
    constructor_methods = {
        "parse_obj",
        "parse_raw",
        "construct",
        "model_validate",
        "model_validate_json",
        "model_construct",
    }

    def is_model_constructor(call: ast.Call) -> bool:
        func = call.func
        if isinstance(func, ast.Name):
            return func.id in models
        return (
            isinstance(func, ast.Attribute)
            and func.attr in constructor_methods
            and isinstance(func.value, ast.Name)
            and func.value.id in models
        )

    binds: dict[tuple[int, str], int] = {}
    candidates: set[tuple[int, str]] = set()
    for node in ast.walk(ctx.tree.tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            args = node.args
            names = [a.arg for a in (*args.posonlyargs, *args.args, *args.kwonlyargs)]
            if args.vararg:
                names.append(args.vararg.arg)
            if args.kwarg:
                names.append(args.kwarg.arg)
            for name in names:
                key = (id(node), name)
                binds[key] = binds.get(key, 0) + 1
            continue
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            key = (id(ctx.tree.scope_root(node)), node.id)
            binds[key] = binds.get(key, 0) + 1
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            target, value = node.target, node.value
        else:
            continue
        if (
            isinstance(target, ast.Name)
            and isinstance(value, ast.Call)
            and is_model_constructor(value)
        ):
            candidates.add((id(ctx.tree.scope_root(target)), target.id))
    return {key for key in candidates if binds.get(key) == 1}
